"""Tests for testgen.py (problem profiles, test-case generation, manual checks) and its use by the agent.

Generation tests write into a temporary folder, never into the shipped tests/ folders."""
import json
import random
import shutil
import tempfile
from pathlib import Path

import testkit
import coordinator
import testgen
from check_rules import validate_rules

PROFILES = ["add", "array_sum", "factorial", "multiply"]


def tmp_profile(name, tmp_path):
    """The shipped profile, with tests_dir redirected into tmp_path."""
    p = testgen.load_profile(name)
    p.rules["problem"]["tests_dir"] = str(tmp_path / f"tests_{name}")
    return p


# ----------------------------------------------------------------------------- profiles
def test_every_shipped_profile_is_valid_and_its_reference_complete():
    assert set(PROFILES) <= set(testgen.list_profiles())
    for name in testgen.list_profiles():
        p = testgen.load_profile(name)
        ref = p.ref
        assert testgen.missing_interface(ref) == [], name
        inputs = [ref.SAMPLE_INPUT] + [i for i, _ in ref.general_cases()]
        inputs += [i for lst in ref.corner_cases().values() for i in lst]
        rng = random.Random(5)
        inputs += [ref.fuzz_input(rng) for _ in range(50)]
        for inp in inputs:
            assert ref.valid_input(inp), (name, inp[:40])
            assert ref.solve(inp).endswith("\n"), (name, inp[:40])


def test_reference_answers_follow_the_spec_decisions():
    m, f, s = (testgen.load_profile(n).ref for n in ("multiply", "factorial", "array_sum"))
    assert m.solve("65536 65536\n") == "4294967296\n"                   # never the wrapped 0
    assert m.solve("-2147483648 -2147483648\n") == "4611686018427387904\n"
    assert f.solve("0\n") == "1\n" and f.solve("20\n") == "2432902008176640000\n"
    assert s.solve("2\n2147483647 1\n") == "2147483648\n"
    assert not m.valid_input("2147483648 1\n") and not f.valid_input("21\n") and not s.valid_input("3\n1 2\n")


def test_profile_is_detected_from_the_file_name():
    d = testgen.detect_profile
    assert d("multiply.c") == "multiply"
    assert d("samples/multiply_good.c") == "multiply"
    assert d("array_sum-v2.c") == "array_sum"                           # longest name wins over a shorter one
    assert d("submissions/factorial/student42.c") == "factorial"        # folder name
    assert d("address_book.c") is None and d("main.c") is None          # 'add' needs a separator
    path, how = testgen.resolve_rules("main.c")
    assert path.name == "rules.json" and "default" in how


# ----------------------------------------------------------------------------- generation
def test_generated_cases_cover_sample_general_and_every_category(tmp_path):
    p = tmp_profile("multiply", tmp_path)
    cases, info = testgen.generate(p)
    cats = [c["category"] for c in cases]
    assert len(cases) == p.settings["count"] == 12
    assert cats[0] == "sample" and cases[0]["input"] == p.ref.SAMPLE_INPUT
    assert set(p.ref.corner_cases()) <= set(cats) and "general" in cats and "random" in cats
    assert info["skipped_invalid"] == [] and info["unknown_categories"] == []
    assert len({c["input"] for c in cases}) == len(cases)              # no duplicates


def test_expected_outputs_are_written_by_the_reference(tmp_path):
    for name in PROFILES:
        p = tmp_profile(name, tmp_path)
        testgen.generate(p)
        for f in sorted(p.tests_dir.glob("*.in")):
            assert f.with_suffix(".out").read_bytes().decode() == p.ref.solve(f.read_bytes().decode())
        meta = json.loads((p.tests_dir / "cases.json").read_text())
        assert [c["id"] for c in meta["cases"]] == [f.stem for f in sorted(p.tests_dir.glob("*.in"))]


def test_generation_is_reproducible_and_seeded(tmp_path):
    a, b = tmp_profile("array_sum", tmp_path / "a"), tmp_profile("array_sum", tmp_path / "b")
    testgen.generate(a)
    testgen.generate(b)
    files = sorted(f.name for f in a.tests_dir.iterdir())
    assert files == sorted(f.name for f in b.tests_dir.iterdir())
    assert all((a.tests_dir / f).read_bytes() == (b.tests_dir / f).read_bytes() for f in files)
    c = tmp_profile("array_sum", tmp_path / "c")
    c.rules["testgen"]["seed"] = 99
    testgen.generate(c)
    assert (c.tests_dir / "12.in").read_bytes() != (a.tests_dir / "12.in").read_bytes()


def test_existing_tests_need_force_and_manual_cases_survive_regeneration(tmp_path):
    p = tmp_profile("factorial", tmp_path)
    testgen.generate(p)
    added = testgen.add_case(p, "18\n", note="instructor's own case")
    assert added["id"] == "13" and added["expected"] == "6402373705728000\n"
    try:
        testgen.generate(p)
        raise AssertionError("expected ProfileError without --force")
    except testgen.ProfileError as e:
        assert "--force" in str(e)
    p.rules["testgen"]["count"] = 5
    cases, _ = testgen.generate(p, force=True)
    assert len(cases) == 6 and cases[-1]["input"] == "18\n" and cases[-1]["source"] == "manual"


def test_hand_written_tests_are_listed_and_kept(tmp_path):
    p = tmp_profile("add", tmp_path)
    shutil.copytree(testkit.ROOT / "tests" / "add", p.tests_dir)        # 10 hand-written, no cases.json
    cases = testgen.load_cases(p)
    assert len(cases) == 10 and {c["source"] for c in cases} == {"manual"}
    regenerated, _ = testgen.generate(p, force=True)
    inputs = [c["input"] for c in regenerated]
    assert all(c["input"] in inputs for c in cases)                     # every hand-written test is still there


def test_add_rejects_illegal_input_and_refresh_recomputes_edited_cases(tmp_path):
    p = tmp_profile("multiply", tmp_path)
    testgen.generate(p)
    for bad in ("hello world\n", "1 2 3\n", "99999999999 1\n"):
        try:
            testgen.add_case(p, bad)
            raise AssertionError(f"accepted {bad!r}")
        except testgen.ProfileError:
            pass
    (p.tests_dir / "02.in").write_text("-4 25\n")                       # edit an input by hand
    changed, invalid = testgen.refresh(p)
    assert changed == ["02"] and invalid == [] and (p.tests_dir / "02.out").read_text() == "-100\n"
    testgen.remove_case(p, "02")
    assert "02" not in {c["id"] for c in testgen.load_cases(p)}


# ----------------------------------------------------------------------------- manual checks
def test_a_single_case_can_be_run_and_is_explained(tmp_path):
    p = testgen.load_profile("multiply")
    binary, _ = testgen.compile_program(p, testkit.SAMPLES / "multiply" / "multiply.c", tmp_path)
    ok = testgen.check_case(p, binary, "6 7\n")
    assert ok["passed"] and ok["expected"] == "42\n"
    bad = testgen.check_case(p, binary, "65536 65536\n")
    assert not bad["passed"] and bad["got"] == "0\n" and "wrapped value 0" in bad["why"]
    odd = testgen.check_case(p, binary, "not numbers\n")              # illegal input: runs, no verdict
    assert odd["expected"] is None and not odd["valid"] and not odd["passed"]


def test_cli_run_reports_pass_fail_per_case():
    import contextlib
    import io
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc_good = testgen.main(["run", "factorial", str(testkit.SAMPLES / "factorial" / "factorial_good.c")])
        rc_bad = testgen.main(["run", "factorial", str(testkit.SAMPLES / "factorial" / "factorial.c"),
                               "--input", "13"])
    out = buf.getvalue()
    assert rc_good == 0 and "12/12 cases pass" in out
    assert rc_bad == 1 and "1932053504" in out and "does not fit in a 32-bit int" in out


def test_scaffold_creates_a_profile_that_asks_for_a_reference(tmp_path):
    root = tmp_path / "proj"
    (root / "problems").mkdir(parents=True)
    (root / "profile").mkdir()
    shutil.copy(testkit.ROOT / "problems" / "_template.py", root / "problems")
    shutil.copy(testkit.ROOT / "profile" / "add.json", root / "profile")
    shutil.copy(testkit.ROOT / "problems" / "add.py", root / "problems")
    (root / "docs").mkdir()
    shutil.copy(testkit.ROOT / "docs" / "usefulness_limitations.json", root / "docs")
    py, js = testgen.scaffold("divide", root)
    assert py.exists() and js.exists() and "divide" in py.read_text()
    errors, warnings = validate_rules(json.loads(js.read_text()), root)
    assert errors == [] and any("generated" in w for w in warnings)
    p = testgen.load_profile("divide", root)
    try:
        testgen.generate(p)
        raise AssertionError("template reference should not produce tests")
    except NotImplementedError as e:
        assert "problems/divide.py" in str(e)
    try:
        testgen.scaffold("divide", root)
        raise AssertionError("expected ProfileError for an existing profile")
    except testgen.ProfileError:
        pass


# ----------------------------------------------------------------------------- the agent with profiles
def test_grading_picks_the_profile_from_the_file_name_and_labels_failures(tmp_path):
    rep = coordinator.grade(testkit.SAMPLES / "multiply" / "multiply.c", None, tmp_path, use_llm=False)
    assert rep["profile"] == "profile/multiply.json"
    corr = next(m for m in rep["metrics"] if m["name"] == "correctness")
    assert corr["evidence"]["tests_total"] == 12 and corr["score"] < 1
    assert any(f["category"] == "test 10 (int_overflow)" for f in corr["evidence"]["failing"])
    assert "Graded with:   profile/multiply.json" in (tmp_path / "multiply.txt").read_text()


def test_good_solutions_score_full_marks_with_their_own_profile(tmp_path):
    for prob in ("multiply", "factorial", "array_sum"):
        rep = coordinator.grade(testkit.SAMPLES / prob / f"{prob}_good.c", None, tmp_path, use_llm=False)
        assert rep["grade"] > 99, (prob, rep["grade"])
        assert rep["flags"] == ["readability_used_heuristic_fallback"]


def test_program_graded_with_the_wrong_profile_is_flagged(tmp_path):
    rep = coordinator.grade(testkit.SAMPLES / "multiply" / "multiply_good.c", testkit.RULES_PATH, tmp_path,
                            use_llm=False)
    assert any(f.startswith("possible_wrong_profile: output matches profile 'multiply'") for f in rep["flags"])
    assert rep["suggestions"][0].startswith("This program solves the 'multiply' problem")
    right = coordinator.grade(testkit.SAMPLES / "multiply" / "multiply_good.c", None, tmp_path, use_llm=False)
    assert not any("wrong_profile" in f for f in right["flags"])


def test_quadratic_sum_is_caught_by_complexity_only_with_a_size_parameter(tmp_path):
    rep = coordinator.grade(testkit.SAMPLES / "array_sum" / "array_sum_quadratic.c", None, tmp_path, use_llm=False)
    m = {x["name"]: x for x in rep["metrics"]}
    assert m["correctness"]["score"] == 1.0 and m["complexity"]["score"] == 0.0


def test_missing_tests_are_generated_on_the_first_grading_run(tmp_path):
    rules = json.loads((testkit.ROOT / "profile" / "factorial.json").read_text())
    rules["problem"]["tests_dir"] = str(tmp_path / "fresh_tests")
    rp = tmp_path / "factorial.json"
    rp.write_text(json.dumps(rules))
    rep = coordinator.grade(testkit.SAMPLES / "factorial" / "factorial.c", rp, tmp_path / "out", use_llm=False)
    assert any(line.startswith("[testgen] no tests in") for line in rep["agent_log"])
    assert len(list((tmp_path / "fresh_tests").glob("*.in"))) == 12
    corr = next(m for m in rep["metrics"] if m["name"] == "correctness")
    assert corr["evidence"]["tests_total"] == 12


def test_reference_without_the_interface_is_a_rules_error(tmp_path):
    (tmp_path / "broken.py").write_text("SAMPLE_INPUT = '1\\n'\ndef solve(inp):\n    return inp\n")
    rules = json.loads(testkit.RULES_PATH.read_text())
    rules["problem"]["reference"] = str(tmp_path / "broken.py")
    rp = tmp_path / "r.json"
    rp.write_text(json.dumps(rules))
    try:
        coordinator.grade(testkit.SAMPLES / "add_good.c", rp, tmp_path, use_llm=False)
        raise AssertionError("expected RulesError")
    except coordinator.RulesError as e:
        assert "corner_cases" in str(e)


if __name__ == "__main__":
    testkit.main(globals())
