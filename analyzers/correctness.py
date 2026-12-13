"""Correctness: runs the instructor's hidden I/O tests (tests_dir/NN.in + NN.out).

The tests are hand-written or generated from the reference by testgen.py; if tests_dir has a
cases.json (written by testgen.py) its categories label the failures, e.g. "test 10 (int_overflow)"."""
import json

from . import _common as C

NEEDS_EXECUTION = True
PARAMS = {
    "compare": {"type": str, "default": "ignore_trailing_whitespace", "choices": C.COMPARE_MODES},
}


def _read(path):
    return path.read_bytes().decode("utf-8", "replace")  # byte-exact: a "\r\n" test stays "\r\n"


def load_labels(d):
    """test id -> category from cases.json, if testgen.py wrote one."""
    try:
        cases = json.loads((d / "cases.json").read_text(encoding="utf-8"))["cases"]
        return {c["id"]: c["category"] for c in cases}
    except (OSError, ValueError, KeyError, TypeError):
        return {}


def load_tests(d):
    out = []
    labels = load_labels(d)
    for inp in sorted(d.glob("*.in")):
        exp = inp.with_suffix(".out")
        if exp.exists():
            name = f"{inp.stem} ({labels[inp.stem]})" if inp.stem in labels else inp.stem
            out.append((name, _read(inp), _read(exp)))
    return out


def analyze(ctx, params):
    tests = load_tests(ctx.tests_dir)
    if not tests:
        return {"score": None, "evidence": {"error": f"no tests in {ctx.tests_dir}"},
                "feedback": "No hidden tests found; metric skipped."}
    passed, failing = 0, []
    for name, inp, exp in tests:
        res = C.run_case(ctx, inp)
        if res["status"] == "ok" and C.norm(res["stdout"], params["compare"]) == C.norm(exp, params["compare"]):
            passed += 1
        else:
            failing.append({"category": f"test {name}", "input": inp, "expected": exp,
                            "got": C.describe(res) if res["status"] != "ok" else res["stdout"],
                            "note": C.first_line(res["stderr"])})
    total = len(tests)
    fb = f"{passed}/{total} tests pass."
    if failing:
        fb += f" First failure: input {failing[0]['input'].strip()!r}."
    return {"score": passed / total,
            "evidence": {"tests_passed": passed, "tests_total": total, "failing": failing},
            "feedback": fb}
