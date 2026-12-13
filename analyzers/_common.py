"""Helpers shared by the execution-based analyzers (not an analyzer itself)."""
import re

from sandbox import run_binary


COMPARE_MODES = ["ignore_trailing_whitespace", "exact", "tokens"]


def norm(text, mode="ignore_trailing_whitespace"):
    """exact: byte for byte; ignore_trailing_whitespace: per line, trailing blank lines dropped;
    tokens: only the whitespace-separated values count (for lists printed one per line or per space)."""
    if mode == "exact":
        return text
    if mode == "tokens":
        return " ".join(text.split())
    lines = [ln.rstrip() for ln in text.replace("\r\n", "\n").split("\n")]
    while lines and lines[-1] == "":
        lines.pop()
    return "\n".join(lines)


def run_case(ctx, inp, binary=None, **kw):
    return run_binary(binary or ctx.binary, inp, ctx.time_limit, ctx.mem_mb, **kw)


def describe(res):
    if res["status"] == "timeout":
        return "(timeout)"
    if res["status"] == "crash":
        return f"(crashed: {res['signal']})"
    if res["status"] == "nonzero_exit":
        return f"(exit code {res['rc']})"
    if res["status"] == "error":
        return "(could not run)"
    return res["stdout"]


def clean(text, n=200):
    """Make diagnostics deterministic: no absolute paths, no PIDs."""
    text = re.sub(r"/[^\s:]*/([\w.\-]+\.c)", r"\1", text)
    text = re.sub(r"^==\d+==", "", text.strip())
    return text[:n]


def first_line(text):
    lines = [ln for ln in text.strip().splitlines() if ln.strip()]
    return clean(lines[0]) if lines else ""


def explain_failure(ref, inp, expected, got, note):
    """Why `got` is wrong: runtime failures are explained here, wrong answers by the reference.
    A reference may define explain_abnormal(inp, got, note) to explain a timeout or crash for its
    problem (e.g. "exponential recursion: use DP"); returning None falls back to the generic text."""
    hook = getattr(ref, "explain_abnormal", None)
    if hook and got.startswith(("(timeout", "(crashed", "(exit code")):
        try:
            msg = hook(inp, got, note)
        except Exception:
            msg = None
        if msg:
            return msg
    if got.startswith("(timeout"):
        return "The program did not finish within the time limit on this input (infinite loop or far too slow)."
    if got.startswith("(crashed") or got.startswith("(exit code"):
        extra = f" Diagnostic: {note[:160]}" if note else ""
        return f"The program terminated abnormally {got} on this input.{extra}"
    return ref.explain(inp, expected, got, note)


def evaluate_inputs(ctx, cases, compare="ignore_trailing_whitespace"):
    """cases: list of (category, input). Returns (passed, failing list)."""
    passed, failing = 0, []
    for cat, inp in cases:
        expected = ctx.ref.solve(inp)
        res = run_case(ctx, inp)
        if res["status"] == "ok" and norm(res["stdout"], compare) == norm(expected, compare):
            passed += 1
        else:
            failing.append({"category": cat, "input": inp, "expected": expected,
                            "got": describe(res) if res["status"] != "ok" else res["stdout"],
                            "note": first_line(res["stderr"])})
    return passed, failing
