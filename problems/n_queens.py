"""Trusted reference for the problem 'N-Queens: count the solutions' (backtracking).

How the program is used
    stdin : one integer N (1 <= N <= 12)
    stdout: the number of ways to place N queens on an N x N chessboard so that no two queens share
            a row, a column or a diagonal, followed by a newline
    sample: "4"  ->  "2"

Spec decisions (printed in the report):
  * Mirror images and rotations count as different solutions (the standard count, OEIS A000170):
    1 0 0 2 10 4 40 92 352 724 2680 14200 for N = 1 .. 12. N = 2 and N = 3 have no solution (0).
  * Backtracking with pruning (one queen per row, skip attacked columns and diagonals) is expected.
    Trying every permutation without pruning is correct but runs out of time for N = 11 and 12.
  * The complexity metric is switched off in profile/n_queens.json: the work grows exponentially
    with N, and the estimator only fits O(1) .. O(n^3).

Interface (same as problems/add.py): SAMPLE_INPUT, solve, valid_input, corner_cases, fuzz_input,
gen_input, explain. Optional, used by testgen.py: general_cases, CATEGORY_NOTES.
"""
MAX_N = 12
COUNTS = {1: 1, 2: 0, 3: 0, 4: 2, 5: 10, 6: 4, 7: 40, 8: 92, 9: 352, 10: 724, 11: 2680, 12: 14200}
SAMPLE_INPUT = "4\n"

CATEGORY_NOTES = {
    "trivial": "N = 1: one queen on a 1 x 1 board is one solution",
    "no_solution": "N = 2 and N = 3 have no solution",
    "classic": "the classic 8 x 8 board: 92 solutions",
    "largest": "N = 12 and 11: without pruning the search runs out of time",
    "whitespace": "leading spaces, CRLF, no trailing newline",
}


def count_by_backtracking(n):
    """Independent check of COUNTS (used by the tests for small N)."""
    cols, d1, d2 = set(), set(), set()

    def place(row):
        if row == n:
            return 1
        total = 0
        for c in range(n):
            if c in cols or row + c in d1 or row - c in d2:
                continue
            cols.add(c), d1.add(row + c), d2.add(row - c)
            total += place(row + 1)
            cols.discard(c), d1.discard(row + c), d2.discard(row - c)
        return total
    return place(0)


def _parse(inp):
    return int(inp.split()[0])


def solve(inp):
    return f"{COUNTS[_parse(inp)]}\n"


def valid_input(inp):
    parts = inp.split()
    if len(parts) != 1 or len(inp) > 100:
        return False
    try:
        return 1 <= int(parts[0]) <= MAX_N
    except ValueError:
        return False


def general_cases():
    return [
        ("5\n", "N = 5: 10 solutions"),
        ("6\n", "N = 6 has fewer solutions (4) than N = 5"),
    ]


def corner_cases():
    return {
        "trivial": ["1\n"],
        "no_solution": ["2\n", "3\n"],
        "classic": ["8\n"],
        "largest": ["12\n", "11\n"],
        "whitespace": ["  8\n", "8", "8\r\n"],
    }


def fuzz_input(rng):
    n = rng.randint(1, MAX_N)
    return rng.choice([f"{n}\n", f" {n}\n", f"{n}"])


def gen_input(n, rng):
    return f"{min(max(n, 1), MAX_N)}\n"


def _factorial(n):
    out = 1
    for i in range(2, n + 1):
        out *= i
    return out


def explain_abnormal(inp, got, note=""):
    if got.startswith("(timeout"):
        try:
            n = _parse(inp)
        except Exception:
            n = "this N"
        return (f"Too slow for N = {n}: the search tries placements that are already attacked. Place one queen "
                "per row and skip a column as soon as its column or one of its two diagonals is taken "
                "(keep three boolean arrays: col[c], diag1[row + c], diag2[row - c + N - 1]).")
    return None


def explain(inp, expected, got, note=""):
    try:
        n = _parse(inp)
        want = int(expected)
        g = int(got.strip())
    except Exception:
        n = None
    if n is not None:
        if n in (2, 3) and g != 0:
            return f"No placement of {n} queens on a {n} x {n} board exists, so the answer is 0 (printed {g})."
        if n == 1 and g != 1:
            return "A single queen on a 1 x 1 board is one solution: the answer for N = 1 is 1."
        if n >= 4 and g == _factorial(n):
            return (f"{g} = {n}! is the number of ways to put one queen in every row and column: the program "
                    "never checks the diagonals (row + col and row - col).")
        if g > want:
            return (f"{g} is more than the {want} solutions that exist for N = {n}: the program probably checks "
                    "only one of the two diagonals (row + col and row - col), or counts a placement twice.")
        if 0 <= g < want:
            return (f"Only {g} of the {want} solutions for N = {n} were found: when backtracking, undo the last "
                    "placement (clear the column and both diagonal markers) before trying the next column.")
    if got.strip() == "":
        return "The program printed nothing for this input (did it reach printf?)."
    if got.split() == expected.split():
        return "The value is right but the output format differs (check spaces / the trailing newline)."
    return "Output differs from the number of N-Queens solutions."
