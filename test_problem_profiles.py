"""Tests for the algorithm profiles: arithmetic (subtract, divide), sorting, dynamic programming,
backtracking and graphs. Each correct sample must pass every generated case; each buggy sample must fail
with the explanation that names its mistake. Uses testgen (fast); a few full grading runs at the end."""
import testkit
import coordinator
import testgen

# profile -> {sample file: (expect every case to pass, words the first failure's explanation must contain)}
EXPECT = {
    "subtract": {"subtract_good.c": (True, ""), "subtract.c": (False, "does not fit"),
                 "subtract_swapped.c": (False, "swapped")},
    "divide": {"divide_good.c": (True, ""), "divide.c": (False, "SIGFPE"),
               "divide_float.c": (False, "floating-point")},
    "sort_array": {"sort_array_good.c": (True, ""), "sort_array_bubble.c": (True, ""),
                   "sort_array_bad_comparator.c": (False, "comparator")},
    "coin_change": {"coin_change_good.c": (True, ""), "coin_change_greedy.c": (False, "greedy"),
                    "coin_change_recursive.c": (False, "exponential")},
    "knapsack": {"knapsack_good.c": (True, ""), "knapsack_greedy.c": (False, "ratio"),
                 "knapsack_unbounded.c": (False, "more than once")},
    "rod_cutting": {"rod_cutting_good.c": (True, ""), "rod_cutting_int.c": (False, "long long"),
                    "rod_cutting_recursive.c": (False, "exponential")},
    "n_queens": {"n_queens_good.c": (True, ""), "n_queens_no_diagonals.c": (False, "diagonals")},
    "permutations": {"permutations_good.c": (True, ""), "permutations_swap.c": (False, "lexicographic")},
    "bfs_shortest_path": {"bfs_shortest_path_good.c": (True, ""),
                          "bfs_shortest_path_dfs.c": (False, "breadth-first"),
                          "bfs_shortest_path_matrix.c": (False, "adjacency lists")},
    "dijkstra": {"dijkstra_good.c": (True, ""), "dijkstra_int.c": (False, "long long")},
}


def _results(profile, sample, tmp_path):
    p = testgen.load_profile(profile)
    binary, msg = testgen.compile_program(p, testkit.SAMPLES / profile / sample, tmp_path)
    assert binary is not None, msg
    return testgen.run_all(p, binary)


def test_every_algorithm_profile_has_generated_tests_and_samples():
    for profile, samples in EXPECT.items():
        p = testgen.load_profile(profile)
        cases = testgen.load_cases(p)
        assert len(cases) >= 10 and {c["source"] for c in cases} == {"generated"}, profile
        for c in cases:
            assert c["expected"] == p.ref.solve(c["input"]), (profile, c["id"])
            assert len(c["expected"]) < 64 * 1024, (profile, c["id"])   # fits the sandbox capture
        for sample in samples:
            assert (testkit.SAMPLES / profile / sample).exists(), sample


def test_correct_samples_pass_and_buggy_samples_are_explained(tmp_path):
    for profile, samples in EXPECT.items():
        for sample, (all_pass, words) in samples.items():
            results = _results(profile, sample, tmp_path)
            failed = [r for r in results if not r["passed"]]
            if all_pass:
                assert not failed, (sample, [(r["id"], r["got"][:40]) for r in failed])
            else:
                assert failed, f"{sample} should fail at least one case"
                assert words.lower() in failed[0]["why"].lower(), (sample, failed[0]["why"])


def test_exponential_and_quadratic_solutions_are_caught(tmp_path):
    # timeouts get the problem's own explanation, not the generic one
    slow = _results("coin_change", "coin_change_recursive.c", tmp_path)
    assert any(r["status"] == "timeout" and "exponential" in r["why"] for r in slow)
    # bubble sort passes every test; only the complexity metric exposes it
    rep = coordinator.grade(testkit.SAMPLES / "sort_array" / "sort_array_bubble.c", None, tmp_path, use_llm=False)
    m = {x["name"]: x for x in rep["metrics"]}
    assert m["correctness"]["score"] == 1.0 and m["complexity"]["score"] < 1.0
    assert m["complexity"]["evidence"]["estimated"] == "O(n^2)"         # required O(n log n)
    # a correct O(n^2) DP (plus linear input reading) is recognised as O(n^2), not 'unclassified'
    rod = coordinator.grade(testkit.SAMPLES / "rod_cutting" / "rod_cutting_good.c", None, tmp_path, use_llm=False)
    assert next(x for x in rod["metrics"] if x["name"] == "complexity")["score"] == 1.0


def test_token_compare_accepts_one_value_per_line(tmp_path):
    src = tmp_path / "sort_lines.c"
    src.write_text('#include <stdio.h>\n#include <stdlib.h>\n'
                   'static int cmp(const void *a, const void *b) { int x = *(const int *)a, y = *(const int *)b;'
                   ' return (x > y) - (x < y); }\n'
                   'int main(void) { int n; if (scanf("%d", &n) != 1) return 1; int *v = malloc(n * sizeof *v);'
                   ' for (int i = 0; i < n; i++) if (scanf("%d", &v[i]) != 1) return 1;'
                   ' qsort(v, n, sizeof *v, cmp); for (int i = 0; i < n; i++) printf("%d\\n", v[i]);'
                   ' free(v); return 0; }\n')
    p = testgen.load_profile("sort_array")
    binary, msg = testgen.compile_program(p, src, tmp_path)
    assert binary is not None, msg
    assert all(r["passed"] for r in testgen.run_all(p, binary))


def test_backtracking_profiles_do_not_score_complexity(tmp_path):
    for profile in ("n_queens", "permutations"):
        rep = coordinator.grade(testkit.SAMPLES / profile / f"{profile}_good.c", None, tmp_path, use_llm=False)
        assert "complexity" not in {m["name"] for m in rep["metrics"]}
        assert rep["grade"] > 95, (profile, rep["grade"])


def test_graph_samples_grade_with_their_profiles(tmp_path):
    rep = coordinator.grade(testkit.SAMPLES / "dijkstra" / "dijkstra_good.c", None, tmp_path, use_llm=False)
    assert rep["profile"] == "profile/dijkstra.json" and rep["grade"] > 95
    bad = coordinator.grade(testkit.SAMPLES / "bfs_shortest_path" / "bfs_shortest_path_matrix.c", None, tmp_path,
                            use_llm=False)
    assert any("adjacency lists" in c["why"] for c in bad["counterexamples"])


if __name__ == "__main__":
    testkit.main(globals())
