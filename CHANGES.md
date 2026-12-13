# Changes: per-problem profiles and generated test cases

The architecture is unchanged: same agent flow, same analyzers, same report format (plus a `profile` field).
What is new is that a problem is no longer hard-wired to `rules.json` + `problems/add.py`.

## New
| Path | Purpose |
|---|---|
| `profile/*.json` | one rules file per problem (`add`, `multiply`, `factorial`, `array_sum`), same format as `rules.json` plus a `testgen` section |
| `problems/multiply.py`, `factorial.py`, `array_sum.py` | trusted references: how each program reads input and what it must print, corner cases, fuzzers, explanations |
| `problems/_template.py` | starting point used by `python testgen.py new <name>` |
| `testgen.py` | generates `tests/<name>/NN.in/.out` + `cases.json` from a reference; `show`, `run` (all / one case / own input), `add`, `remove`, `refresh`, `new`, `profiles` |
| `tests/multiply/`, `tests/factorial/`, `tests/array_sum/` | 12 generated cases each (reproducible: seed 2026) |
| `samples/<problem>/`, `submissions/<problem>/` | good and typical buggy solutions; per-problem originality corpus |
| `test_testgen.py` | 18 tests for the above (+3 in `test_check_rules.py`) |
| Web UI **Test cases** tab | generate, list, run every case or one case, try any input, save it as a case, delete, recompute |

## Changed
| File | Change |
|---|---|
| `coordinator.py` | `--profile NAME`; with no `--rules`/`--profile` the profile is matched from the file name (else `rules.json`); missing tests are generated on the first run; `possible_wrong_profile` flag when correctness < 50% and the program solves another profile's samples; `explain_failure` moved to `analyzers/_common.py` (still importable from here) |
| `check_rules.py` | validates the optional `testgen` section; a missing `tests_dir` is a warning when tests can be generated; `--all` checks every profile |
| `analyzers/correctness.py` | failures labelled with the generated category (`test 10 (int_overflow)`); test files read byte-exact (CRLF inputs survive) |
| `report.py` | text report shows `Graded with: profile/<name>.json` |
| `main.py` | sidebar profile picker (Auto / each profile / rules.json / other), detected profile shown before grading, Test cases tab, file lists include sub-folders |
| `problems/add.py` | optional `general_cases()` and `CATEGORY_NOTES` (grading unchanged) |
| `submissions/add.c`, `other_add.c` -> `submissions/add/` | each problem has its own copy-check corpus (the check scans folders recursively, so mixing problems would flag every multiply solution as a copy of an add one); `rules.json`, `test_originality.py` and a `testkit.py` comment updated for the new path |
| `reports/` | regenerated with `--no-llm`; the add grades are identical to what the original code produces today |

Note: the shipped add reports and the README table were older than `analyzers/originality.py` (which now flags
copies without deducting points), so `add_copy`, `add_minimal`, `add_noisy_comments` and `add_injection` show 10 points
more than before. That comes from the original code, not from this change. `docs/usefulness_limitations.json`
(limitation 3) still says the flagged file "loses all originality points".

## Update 2: sorting, dynamic programming, backtracking, graphs (+ subtract, divide)

| Path | Purpose |
|---|---|
| `problems/` + `profile/` | 10 new problems: `subtract`, `divide`, `sort_array`, `coin_change`, `knapsack`, `rod_cutting`, `n_queens`, `permutations`, `bfs_shortest_path`, `dijkstra` (14 in total) |
| `tests/<problem>/` | generated, reviewable test cases for each (12, or 10 for permutations) |
| `samples/<problem>/` | a correct solution + 1-2 typical buggy ones per problem; `submissions/<problem>/` copy-check corpus |
| `test_problem_profiles.py` | 6 tests: every correct sample passes, every buggy one fails with the explanation naming its bug |
| `analyzers/_common.py` | `tokens` compare mode (values only; for sorted lists and distance lists); references may define `explain_abnormal(inp, got, note)` to explain timeouts/crashes for their problem ("exponential recursion: use DP") |
| `analyzers/edge_cases.py`, `correctness.py` | `compare` accepts `tokens` (edge cases: new optional `compare` param, default unchanged) |
| `analyzers/complexity.py` | fallback when no single-term model fits (O(n^2) DP + O(n) input reading): growth exponent between the two largest sizes. Single-term fits, and so every earlier result, are unchanged |

All references were cross-checked against brute force (Bellman-Ford, Floyd-Warshall, subset enumeration, exhaustive
recursion, independent N-Queens backtracking). Every expected output stays below the sandbox's 64 KB capture.
