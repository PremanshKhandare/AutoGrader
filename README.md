# AutoGrader: a rule-driven, reproducible grader for C programs

Give it a student's `.c` file and the instructor-written rules for that problem (a **profile**, e.g.
`profile/multiply.json`). It generates test cases from a trusted reference for the problem, compiles and runs the program
in a sandbox, checks it with nine analyzers, and writes one weighted grade plus feedback
(`reports/<name>.json` for machines, `reports/<name>.txt` for the student).
A local LLM (Ollama) reviews readability, proposes extra edge cases, writes reference solutions for the
copy check and drafts a tutor summary. **Same submission + same rules = same grade.**

**New PC? Every command in order: [QUICKSTART.md](QUICKSTART.md).**

```
AutoGrader/
├── QUICKSTART.md           every command, in order, for a new PC
├── main.py                 Streamlit web UI (grade one, test cases, batch, rules editor)
├── coordinator.py          the main agent: profile -> rules check -> first pass -> dispatch -> collation -> reports
├── testgen.py              problem profiles + test-case generator; run any single case by hand
├── check_rules.py          validates a rules/profile file (weights sum to 1, known analyzers, parameter types)
├── rules.json              default rules (the add problem), used when no profile matches the file name
├── profile/                one rules file per problem (14): arithmetic, arrays, sorting, DP, backtracking, graphs
├── analyzers/              one file per metric (auto-discovered)
│   ├── correctness.py        hidden I/O tests
│   ├── compiler_warnings.py  gcc -Wall -Wextra -Werror diagnostics
│   ├── static_analysis.py    cyclomatic complexity / function length (lizard) + cppcheck
│   ├── modularity.py         helper functions present and used
│   ├── edge_cases.py         corner cases + seeded fuzz + LLM-proposed inputs, judged by a reference solution
│   ├── complexity.py         valgrind instruction counts at growing sizes, fitted to O(1)..O(n^3)
│   ├── memory_safety.py      ASan + UBSan + valgrind leak check
│   ├── readability.py        Ollama rubric review blended with a heuristic
│   └── originality.py        token-winnowing similarity vs other students and LLM-written solutions
├── sandbox.py llm.py cparse.py context.py report.py    shared helpers
├── problems/               trusted reference per problem: how the program reads, what it must print
│   ├── add subtract multiply divide factorial array_sum      (arithmetic, arrays)
│   ├── sort_array  coin_change knapsack rod_cutting          (sorting, dynamic programming)
│   ├── n_queens permutations  bfs_shortest_path dijkstra     (backtracking, graphs)   .py each
│   └── _template.py          starting point for a new problem (python testgen.py new <name>)
├── submissions/<problem>/  comparison corpus for the originality check, one folder per problem
├── samples/                sample submissions: add_*.c (good, overflow, loop, crash, leak, copy, ...)
│   └── <problem>/            a correct solution + typical buggy ones for every other profile
├── tests/<problem>/        test cases NN.in / NN.out; cases.json labels the generated ones
│                             (tests/add/ holds the original 10 hand-written hidden tests)
├── reports/                output of the agent on the samples
├── docs/usefulness_limitations.json   text embedded in every report
├── test_*.py               standalone analyzer tests + end-to-end coordinator test
├── requirements.txt        Python packages (each one explained in comments)
└── setup_ubuntu.sh         one-shot installer for Ubuntu
```

## 1. Install

**Lab PC (Ubuntu):** open a terminal in this folder and run
```bash
./setup_ubuntu.sh                 # apt packages, .venv, pip install -r requirements.txt, Ollama, model pull
./setup_ubuntu.sh --no-ollama     # same without the local LLM
```
No sudo on the lab PC? Ask for `build-essential valgrind` (cppcheck optional). Then
`python3 -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt`. Without Ollama everything
still runs; the readability metric falls back to a heuristic and the report says so.

**Windows 11 laptop:** the sandbox needs Linux, so work inside WSL2.
1. PowerShell **as Administrator**: `wsl --install -d Ubuntu-24.04`, reboot, create your Linux user.
2. Copy this folder into the Linux home (not `/mnt/c`, it is slow): `cp -r /mnt/c/Users/<you>/Downloads/AutoGrader ~/`
3. In Ubuntu: `cd ~/AutoGrader && ./setup_ubuntu.sh`
4. Edit with VS Code + the "WSL" extension (`code .` inside Ubuntu). The web UI started in WSL opens in your
   normal Windows browser at `http://localhost:8501`.

Install Ollama **inside WSL** (the script does this); a Windows-side Ollama is usually not reachable from WSL.
Choose the model to match your RAM and write the same name into `rules.json` -> `llm.model`:
8 GB `llama3.2:3b` (default), 16 GB+ `llama3.1:8b`.

## 2. Run

```bash
source .venv/bin/activate
streamlit run main.py                                   # web UI: grade one, batch, rules editor
python coordinator.py submissions/add/add.c            # command line, one file (profile from the file name)
python coordinator.py prog.c --profile multiply         # force a profile (= --rules profile/multiply.json)
python coordinator.py samples/*.c -v                    # many files, show the agent's steps
python coordinator.py submissions/add/add.c --no-llm    # without Ollama
python check_rules.py --all                             # validate rules.json and every profile
python check_rules.py --ollama                          # also check the model is pulled
python testgen.py profiles                              # problems and their test cases (see section 6)
```
Reports land in `reports/`. Exit codes: 2 invalid rules, 3 not running on Linux.

## 3. Tests
```bash
python test_coordinator.py     # end to end (about 35 s); also: pytest -q   (runs every test_*.py)
python test_testgen.py         # profiles, test-case generation, manual checks, wrong-profile flag
python test_problem_profiles.py   # sorting / DP / backtracking / graph samples pass or fail as expected
python test_originality.py     # any single analyzer on its own
```
The LLM code paths are tested against a fake Ollama server (`testkit.py`), so they run on any machine.
Tests named `test_known_limitation_*` reproduce the limitations quoted in the report.

## 4. The agent, step by step
0. **Profile**: `--profile`/`--rules`, or the profile whose name matches the file name
   (`multiply.c`, `multiply_v2.c`, `submissions/multiply/x.c` -> `profile/multiply.json`), else `rules.json`.
   If the profile's `tests_dir` is empty, its test cases are generated from the reference first (section 6).
1. **Rules check** (`check_rules.py`): errors stop the run, warnings (unknown parameter names) do not.
2. **First pass** (sanity check): `gcc -O2 -Wall -Wextra -std=c11`, a smoke run on the sample input under the time
   and memory limits, and a static check for `main`, a reader, a writer and a `return`.
   If the program does not compile or the smoke run times out (`suspected_infinite_loop`), execution-based
   analyzers are skipped and the report is marked PARTIAL; source-only analyzers still run.
3. **Dispatch**: execution analyzers run one after another (parallel load would make wall-clock limits flaky),
   source-only analyzers run in parallel. Each returns `score`, `evidence`, `feedback`, `suggestions`, `flags`.
4. **Collation**: weighted sum. If correctness is below 50% and the program solves the sample inputs of
   *another* profile, the report is flagged `possible_wrong_profile` with a re-grade hint (the problem the
   old single-`rules.json` setup had: a correct multiply program got 0 on correctness but full marks elsewhere). A metric that could not run (tool missing, analyzer crash) is excluded and
   its weight is redistributed; this is visible in the report. Counter-examples from all analyzers are merged,
   deduplicated and sorted smallest-input-first.
5. **Reports**: JSON + text, both free of timestamps, PIDs and absolute paths.

### Complexity estimate for mixed growth
Instruction counts are fitted to single-term models O(1) .. O(n^3). A correct O(n^2) DP also reads its input in O(n),
so no single term fits; in that case the estimator uses the growth exponent between the two largest sizes,
log(y2 / y1) / log(n2 / n1), mapped to the nearest model (`analyzers/complexity.py`, `_local_order`).

### Where the local LLM is used (and where it is not)
| Use | Safeguard |
|---|---|
| Readability review against the rubric in `rules.json` | blended 70/30 with a heuristic; code is passed as data; verdict discarded and flagged if the code tries to instruct the reviewer |
| Extra tricky test inputs | the input must pass the reference's `valid_input()`; expected output always comes from the reference solution, never the LLM; same cached inputs for every student; not in the score unless `llm_cases_count_in_score` is true |
| Reference solutions for the copy check (seeds 1..N) | cached; a match only raises a flag, it does not cost points by default |
| Tutor summary | written from the report's own facts, does not affect the grade |

The grade itself never depends on an LLM *deciding correctness*. Every LLM answer is requested at temperature 0
with a fixed seed and cached under `.cache/llm/` (key = hash of model + prompts + options). Delete `.cache/` to force new calls.

## 5. Editing the rules
Every profile (`profile/<name>.json`) and the default `rules.json` have the same format and hold everything an
instructor changes for that problem: problem statement, `tests_dir`, time and memory limits, LLM
model, and the metric list with `weight` (must sum to 1.00) and `params`. Each analyzer declares its parameters
(type, range, default) in its `PARAMS` dict; `check_rules.py` enforces them. Set `"enabled": false` on a metric to
switch it off (then re-balance the weights). The Rules editor tab in the web UI validates before saving.

**Add a metric:** create `analyzers/my_metric.py` with `NEEDS_EXECUTION`, `PARAMS` and `analyze(ctx, params)`
(see `analyzers/__init__.py`), then add `{"analyzer": "my_metric", "weight": ..., "params": {...}}` to the profiles that should use it.
**Add a problem:** see section 6 (`python testgen.py new <name>`).

## 6. Problem profiles and test cases
A **profile** is one problem, in two files:

| File | What it holds | Who trusts it |
|---|---|---|
| `profile/<name>.json` | the rules: statement, `tests_dir`, limits, metrics, weights, and a `testgen` section | instructor |
| `problems/<name>.py` | the reference: how the program reads its input and what it must print (`solve`), which inputs are legal, corner cases, a fuzzer, failure explanations | instructor |

`testgen.py` turns the reference into concrete, reviewable test files in `tests/<name>/`: the sample input,
the reference's `general_cases()`, `per_category` input(s) from every corner-case category, optional
LLM-proposed inputs (only if `valid_input()` accepts them), then seeded random inputs up to `count`.
**Expected outputs always come from `solve()`**, never from the LLM or a student, and the same settings give
byte-identical files. `cases.json` labels each case (category, note, generated/manual), so a failure reads
`test 10 (int_overflow)` in the report.

```bash
python testgen.py profiles                                # every problem and its tests
python testgen.py generate multiply                       # tests/multiply/01.in .. 12.out + cases.json
python testgen.py generate multiply --force --count 20    # regenerate; hand-written / manual cases are kept
python testgen.py show multiply                           # review every case: category, input, expected
python testgen.py run multiply student.c                  # run each case: PASS/FAIL table + first failure
python testgen.py run multiply student.c --case 10        # one case in full, with the explanation
python testgen.py run multiply student.c --input "65536 65536"   # any input; expected comes from solve()
python testgen.py add multiply --input "-7 0" --note "zero on the right"   # keep it as a test case
python testgen.py remove multiply 12
python testgen.py refresh multiply                        # after editing an NN.in by hand: recompute NN.out
```
The same is in the web UI, **Test cases** tab: pick a profile, generate, pick or upload a program, then
**Run all cases** or open any case and **Run this case**; type your own input and **Save as a test case**.
The `testgen` section of a profile: `count` (12), `per_category` (1), `categories` ([] = all), `seed` (2026),
`llm_cases` (0), `auto` (true = generate on the first grading run if `tests_dir` is empty).

**Add a problem** (e.g. *divide*):
1. `python testgen.py new divide` creates `problems/divide.py` (from `problems/_template.py`) and
   `profile/divide.json` (limits and metrics copied from `profile/add.json`).
2. Write the statement in the profile and fill in the reference: `SAMPLE_INPUT, solve, valid_input,
   corner_cases, fuzz_input, gen_input, explain` (optional: `general_cases, CATEGORY_NOTES`).
   `problems/multiply.py` is a complete example; `array_sum.py` shows a problem with a size parameter.
3. `python testgen.py generate divide`, then `show` / `run` to check the cases by hand.
4. Put other students' solutions in `submissions/divide/` for the copy check, and grade:
   `python coordinator.py divide.c` (or any name, with `--profile divide`).

| Profile | Input -> output | What its corner cases catch |
|---|---|---|
| `add` | `7 5` -> `12` | int overflow of the sum, whitespace (10 hand-written hidden tests) |
| `multiply` | `6 7` -> `42` | overflow of the product, `long long p = a * b;` (cast too late), sign rules, wrong operator |
| `factorial` | `5` -> `120` | `0! = 1`, `13!` overflows int, off-by-one loops |
| `array_sum` | `5` / `1 2 3 4 5` -> `15` | int accumulator, fixed-size arrays (n = 1000, 10000), O(n^2) code (complexity metric) |
| `subtract` | `10 3` -> `7` | `0 - INT_MIN` overflow, swapped operands |
| `divide` | `17 5` -> `3` | truncation toward zero (`-7 / 2 = -3`), `INT_MIN / -1` (SIGFPE crash), float output |
| `sort_array` (sorting) | `5` / `5 2 9 1 5` -> `1 2 5 5 9` | duplicates, reversed input, `return a - b;` comparator overflow, O(n^2) sorts (complexity) |
| `coin_change` (DP) | `3 11` / `1 2 5` -> `3` | greedy fails (`1 3 4`, amount 6), impossible -> -1, amount 0, exponential recursion (timeout) |
| `knapsack` (DP) | `4 7` + 4 items -> `9` | 0/1 vs unbounded (item reused), greedy by ratio, n = 100 (subset brute force times out) |
| `rod_cutting` (DP) | `8` / `1 5 8 9 10 17 17 20` -> `22` | greedy by price per length, revenue > 2^31 (long long), recursion without memoisation |
| `n_queens` (backtracking) | `4` -> `2` | N = 2, 3 have no solution, missing diagonal checks (counts n!), no pruning (N = 12 times out) |
| `permutations` (backtracking) | `3` -> 6 lines | lexicographic order (swap-based method is wrong order), duplicates, missing permutations |
| `bfs_shortest_path` (graphs) | 4 nodes, 4 edges -> `2` | DFS instead of BFS, one-way edges, unreachable -> -1, 50000 nodes (no adjacency matrix) |
| `dijkstra` (graphs) | 4 nodes, 5 edges -> `0 3 1 4` | distances > 2^31 (long long), directed edges, unreachable -> -1, ignoring weights (BFS) |

Output of `sort_array` and `dijkstra` is compared value by value (`"compare": "tokens"`), so one value per line is
also accepted. `n_queens` and `permutations` switch the complexity metric off (`"enabled": false`; their work grows
exponentially / like n!) and give its weight to correctness and edge cases.

## 7. Design decisions worth defending
- **Expected output for `INT_MAX + 1` is `2147483648`.** Signed overflow is undefined behaviour in C, so
  `-2147483648` can never be "expected"; a correct program must use a wider type.
- **Instruction counts, not seconds,** for the complexity estimate (deterministic).
- **Sandbox:** `prlimit` (CPU, address space, file size, no core), wall-clock timeout, own process group killed on
  timeout, private temp dir, output captured to files and capped. It does **not** isolate the network or the
  filesystem: grade untrusted code inside a container or VM in production.
- **Sanitizer runs:** ASan/UBSan binaries are run without the address-space limit (ASan needs a huge
  virtual range) but with the CPU and wall-clock limits.

## 8. Sample submissions and what the agent says (generated with `--no-llm`; with Ollama the readability numbers differ)
The copy check only flags (`suspected_copy`, human review required); it no longer deducts points by default.

| File | Grade | What the report shows |
|---|---|---|
| `add_good.c` | 99.9 | helper function, `long long`, clean under ASan/UBSan |
| `add_copy.c` | 93.6 | renamed copy of `other_add.c`: flagged `suspected_copy` |
| `add_leak.c` | 92.9 | correct output, but LeakSanitizer + valgrind report a leak |
| `add_slow_branch.c` | 90.3 | complexity O(1) 10/10 although 2 hidden tests time out (limitation 2) |
| `add_minimal.c` | 87.6 | independent trivial solution flagged as a copy (limitation 3) |
| `add_noisy_comments.c` | 78.5 | filler comments inflate readability (limitation 4); also flagged as a near-copy of `add.c` |
| `add_hardcoded.c` | 77.5 | memorised tests: 20/20 correctness, edge cases expose it (limitation 1) |
| `add_injection.c` | 76.5 | comment tries to instruct the reviewer: `possible_prompt_injection`; also flagged as a near-copy |
| `add.c` (the assignment's example) | 74.8 | `INT_MAX + 1` overflow: counter-example `2147483647 1`, expected `2147483648` |
| `add_crash.c` | 37.6 | NULL dereference: SIGSEGV on every input, ASan/UBSan findings |
| `add_infinite.c` | 37.6 | PARTIAL report, `suspected_infinite_loop`, execution analyzers skipped |
| `add_syntax_error.c` | 27.6 | PARTIAL report, `compile_failed` |

Other profiles (`samples/<problem>/`, profile picked from the file name):

| File | Grade | What the report shows |
|---|---|---|
| `multiply_good.c`, `factorial_good.c`, `array_sum_good.c` | 100 | correct with 64-bit arithmetic, helper function |
| `multiply_good.c` graded with `rules.json` (add) | 72.2 | 2/20 correctness, full marks elsewhere, flagged `possible_wrong_profile: ... 'multiply'` |
| `multiply_cast_late.c` | 87.3 | `long long result = first * second;` still overflows: `65536 65536` gives 0; UBSan finding |
| `array_sum_quadratic.c` | 87.2 | every test passes, complexity 0/10 (O(n^2) growth with n = 100, 1000, 10000) |
| `array_sum_fixed_array.c` | 81.7 | `int values[100]`: crash on the `large_n` case, ASan stack-buffer-overflow |
| `array_sum.c` | 79.1 | `int` accumulator: `2147483647 + 1` gives `-2147483648` |
| `multiply.c` | 75.7 | `int` product: wrapped value explained for every overflow case |
| `factorial.c` | 74.9 | `int` product: `13!` prints 1932053504 |
| `factorial_off_by_one.c` | 71.0 | `i < n`: prints 4! for 5, explained as "loop runs one time too few" |
| `multiply_adds.c` | 70.4 | prints the sum: flagged `possible_wrong_profile: ... 'add'` |

Sorting, dynamic programming, backtracking and graph profiles:

| File | Grade | What the report shows |
|---|---|---|
| `*_good.c` (every profile) | 96.8 - 100 | all tests and edge cases pass, expected complexity (the rest is the readability heuristic) |
| `sort_array_bubble.c` | 91.6 | every test passes; complexity estimated O(n^2), required O(n log n) |
| `sort_array_bad_comparator.c` | 84.2 | `return a - b;` sorts `INT_MIN`/`INT_MAX` wrongly, explained |
| `coin_change_greedy.c` | 91.0 | `1 3 4`, amount 6: prints 3 instead of 2, "greedy is not optimal" |
| `coin_change_recursive.c` | 80.4 | correct but exponential: timeouts explained as "use bottom-up DP" |
| `knapsack_greedy.c` / `knapsack_unbounded.c` | 87.6 / 79.6 | ratio greedy / upward capacity loop (item reused), each explained |
| `rod_cutting_int.c` / `rod_cutting_recursive.c` | 90.6 / 85.2 | int overflow of the revenue / no memoisation (timeouts) |
| `n_queens_no_diagonals.c` | 61.5 | prints n!; also flagged `possible_wrong_profile: ... 'factorial'` (it does compute n!) |
| `permutations_swap.c` | 70.8 | all permutations, wrong order: "use a used[] array, smallest first" |
| `bfs_shortest_path_dfs.c` / `_matrix.c` | 89.2 / 74.3 | DFS path longer than the shortest / crash on 20000 nodes ("use adjacency lists") |
| `dijkstra_int.c` | 81.4 | distance 2150000000 printed as a negative number: "use long long" |
| `divide.c` | 78.2 | `-2147483648 / -1` kills the program with SIGFPE, explained |

## 9. Known limitations (reproduced by the samples and tests)
1. `add_hardcoded.c` memorises the hidden tests: 20/20 on correctness, exposed only by the edge-case metric.
2. `add_slow_branch.c`: complexity says O(1) although two hidden tests time out (the problem has no size parameter).
3. `add_minimal.c`: an independent, obvious solution is flagged as a copy (similarity 1.00) on a very short problem.
4. `add_noisy_comments.c`: meaningless comments raise the heuristic readability score from 0.19 to 0.56.

Also: a small local model can be inconsistent between model versions (the cache hides this on one machine, not across machines);
reports produced with and without Ollama differ (the report flags which).

## 10. Troubleshooting
| Symptom | Fix |
|---|---|
| `environment error: The sandbox needs Linux` | run inside WSL2 / Ubuntu, not native Windows |
| `Ollama not reachable` | `ollama serve` (second terminal) or `ollama list`; the agent still works without it |
| `model 'x' is not pulled` | `ollama pull x`, or set `llm.model` in `rules.json` to a model from `ollama list` |
| `valgrind missing` in the report | `sudo apt install valgrind` (the complexity metric is skipped meanwhile) |
| Sanitizer build failed | `sudo apt install build-essential` (provides libasan/libubsan) |
| Port 8501 busy | `streamlit run main.py --server.port 8502` |
| `no profile named 'x'` | the profile is `profile/x.json`; list them with `python testgen.py profiles` |
| `tests/x/ already has N test case(s)` | `python testgen.py generate x --force` (hand-written and manual cases are kept) |
| `NotImplementedError: problems/x.py: write solve() first` | the new problem's reference is still the template; fill it in |
| A correct program gets ~0 on correctness | wrong profile: see the `possible_wrong_profile` flag, re-grade with `--profile` |
| Slow first LLM call | the model is loading into RAM; later calls and repeat runs (cache) are fast |
