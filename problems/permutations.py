"""Trusted reference for the problem 'print all permutations' (backtracking).

How the program is used
    stdin : one integer n (1 <= n <= 6)
    stdout: every permutation of 1 .. n, one per line, numbers separated by single spaces, in
            LEXICOGRAPHIC order (1 2 3, 1 3 2, 2 1 3, ...): n! lines in total
    sample: "3"  ->  "1 2 3\\n1 3 2\\n2 1 3\\n2 3 1\\n3 1 2\\n3 2 1"

Spec decisions (printed in the report):
  * The order is part of the answer. Backtracking that picks the smallest unused number first
    (a used[] array) produces lexicographic order; the swap-based method does NOT (for n = 3 it prints
    3 2 1 before 3 1 2), and is reported with that explanation.
  * n <= 6 keeps the output small (720 lines); the complexity metric is switched off in the profile
    because the output itself grows like n!.
"""
from itertools import permutations as _perms

MAX_N = 6
SAMPLE_INPUT = "3\n"

CATEGORY_NOTES = {
    "one": "n = 1: a single line '1'",
    "small": "n = 2",
    "largest": "n = 6: 720 lines",
    "whitespace": "leading spaces, CRLF, no trailing newline",
}


def _parse(inp):
    return int(inp.split()[0])


def _lines(n):
    return [" ".join(map(str, p)) for p in _perms(range(1, n + 1))]


def solve(inp):
    return "\n".join(_lines(_parse(inp))) + "\n"


def valid_input(inp):
    parts = inp.split()
    if len(parts) != 1 or len(inp) > 50:
        return False
    try:
        return 1 <= int(parts[0]) <= MAX_N
    except ValueError:
        return False


def general_cases():
    return [("4\n", "n = 4: 24 lines"), ("5\n", "n = 5: 120 lines")]


def corner_cases():
    return {
        "one": ["1\n"],
        "small": ["2\n"],
        "largest": ["6\n"],
        "whitespace": [" 3\n", "4", "3\r\n"],
    }


def fuzz_input(rng):
    n = rng.randint(1, MAX_N)
    return rng.choice([f"{n}\n", f"  {n}\n", f"{n}"])


def gen_input(n, rng):
    return f"{min(max(n, 1), MAX_N)}\n"


def explain(inp, expected, got, note=""):
    try:
        n = _parse(inp)
    except Exception:
        n = None
    want = expected.strip().split("\n") if expected.strip() else []
    lines = [" ".join(ln.split()) for ln in got.strip().split("\n")] if got.strip() else []
    if n is not None and lines:
        if lines == want:
            return ("The permutations and their order are right, but the layout differs: one permutation per line, "
                    "numbers separated by single spaces.")
        if got.split() == expected.split():
            return "The numbers are right but not one permutation per line (check where the newline is printed)."
        if len(set(lines)) < len(lines):
            return "Some permutations are printed more than once: mark a number as used, and un-mark it when backtracking."
        if set(lines) == set(want):
            return ("All n! permutations are printed but not in lexicographic order. The swap-based method changes "
                    "the order; instead, at each position try the unused numbers from smallest to largest "
                    "(used[] array) and undo the choice after the recursive call.")
        if set(lines) < set(want):
            return (f"Only {len(lines)} of the {len(want)} permutations were printed: after the recursive call, "
                    "reset used[x] so the number can appear again in a later position.")
        return "Some lines are not permutations of 1 .. n: each line must contain every number 1 .. n exactly once."
    if not lines:
        return "The program printed nothing for this input (did it reach printf?)."
    return "Output differs from the list of permutations."
