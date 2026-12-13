"""Trusted reference for the problem 'sort an array' (sorting algorithms).

How the program is used
    stdin : n (1 <= n <= 100000), then n integers that each fit a signed 32-bit int
    stdout: the n integers in ascending (non-decreasing) order, separated by spaces, then a newline
    sample: "5\\n5 2 9 1 5"  ->  "1 2 5 5 9"

Spec decisions (printed in the report):
  * Duplicates are kept. Output is compared token by token ("tokens" mode in the profile), so one value
    per line is accepted as well.
  * n can be 100000, so an O(n^2) sort (bubble / selection / insertion) is too slow in principle; the
    complexity metric measures the growth (tests themselves stay small: output is capped at 64 KB).
  * A qsort comparator written as `return a - b;` overflows for values like INT_MIN and INT_MAX and
    sorts them wrongly: the "boundaries" category catches that.
"""
INT_MIN, INT_MAX = -2**31, 2**31 - 1
MAX_N = 100000
SAMPLE_INPUT = "5\n5 2 9 1 5\n"

CATEGORY_NOTES = {
    "single": "n = 1",
    "sorted": "already sorted input",
    "reversed": "reverse-sorted input (worst case for naive quicksort / insertion sort)",
    "duplicates": "repeated values must all be kept",
    "boundaries": "INT_MIN and INT_MAX together: a `return a - b;` comparator overflows",
    "large_n": "n = 5000 (bigger than typical fixed-size arrays)",
    "whitespace": "one value per line, extra spaces, no trailing newline",
}


def _parse(inp):
    toks = inp.split()
    n = int(toks[0])
    return n, [int(t) for t in toks[1:1 + n]]


def _case(values):
    values = list(values)
    return f"{len(values)}\n{' '.join(map(str, values))}\n"


def solve(inp):
    _, vals = _parse(inp)
    return " ".join(map(str, sorted(vals))) + "\n"


def valid_input(inp):
    if len(inp) > 2_000_000:
        return False
    toks = inp.split()
    try:
        n, vals = int(toks[0]), [int(t) for t in toks[1:]]
    except (ValueError, IndexError):
        return False
    return 1 <= n <= MAX_N and len(vals) == n and all(INT_MIN <= v <= INT_MAX for v in vals)


def general_cases():
    return [("6\n3 1 2 6 5 4\n", "shuffled values"), ("4\n-3 10 0 -7\n", "negatives and zero"),
            ("8\n40 10 30 20 80 60 70 50\n", "even count")]


def corner_cases():
    return {
        "single": ["1\n42\n"],
        "sorted": ["6\n1 2 3 4 5 6\n"],
        "reversed": ["6\n6 5 4 3 2 1\n", _case(range(2000, 0, -1))],
        "duplicates": ["7\n3 1 3 1 3 1 2\n", "5\n7 7 7 7 7\n"],
        "boundaries": ["4\n2147483647 -2147483648 0 -1\n", "3\n-2147483648 2147483647 -2147483648\n"],
        "large_n": [_case((i * 7919) % 1000 for i in range(5000))],
        "whitespace": ["3\n3\n1\n2\n", "3 3 1 2\n", "3\n  3 1   2", "3\r\n3 1 2\r\n"],
    }


def fuzz_input(rng):
    edges = [0, 1, -1, INT_MAX, INT_MIN]
    n = rng.randint(1, 40)
    return _case(rng.choice(edges) if rng.random() < 0.15 else rng.randint(-1000, 1000) for _ in range(n))


def gen_input(n, rng):
    """n random values for the complexity metric (sizes in the profile: 500, 2000, 8000)."""
    return _case(rng.randint(0, 999999) for _ in range(max(1, n)))


def explain_abnormal(inp, got, note=""):
    try:
        n, _ = _parse(inp)
    except Exception:
        return None
    if got.startswith("(timeout"):
        return (f"Too slow for n = {n}. An O(n^2) sort cannot handle the limit n = 100000: use qsort() "
                "from <stdlib.h> or write merge sort / heap sort (O(n log n)).")
    if got.startswith("(crashed") and n > 100:
        return (f"Crashed for n = {n}: the array is probably a fixed size smaller than n (or a large local "
                "array overflows the stack). Allocate n elements with malloc.")
    return None


def explain(inp, expected, got, note=""):
    try:
        n, vals = _parse(inp)
        out = [int(t) for t in got.split()]
    except Exception:
        out = None
    if out is not None:
        want = sorted(vals)
        if len(out) != n:
            return f"The program printed {len(out)} value(s); it must print all n = {n} values."
        if sorted(out) == want:
            if out == want[::-1] and want != want[::-1]:
                return "The values are in descending order; the problem asks for ascending order."
            if min(vals) < 0 < max(vals) and max(vals) - min(vals) > INT_MAX:
                return ("Every value is there but the order is wrong around the very large / very small values. "
                        "A comparator `return a - b;` overflows for INT_MIN and INT_MAX: return "
                        "`(a > b) - (a < b)` instead.")
            return "Every value is there but not fully sorted: check the loop bounds of the sort."
        return ("Some values were lost or duplicated while sorting (an element overwritten during a swap, "
                "or the array read past its end).")
    if got.strip() == "":
        return "The program printed nothing for this input (did it reach printf?)."
    return "Output differs from the sorted values."
