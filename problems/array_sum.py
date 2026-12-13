"""Trusted reference for the problem 'sum of n integers'.

How the program is used
    stdin : first an integer n (1 <= n <= 100000), then n integers, each fitting a signed 32-bit int,
            separated by any whitespace (usually all on the second line)
    stdout: the sum of the n integers followed by a newline
    sample: "5\\n1 2 3 4 5"  ->  "15"

Spec decisions (printed in the report):
  * The expected output is the MATHEMATICAL sum. It always fits a signed 64-bit `long long`
    (|sum| <= 100000 * 2^31) but often not an `int`, so the accumulator must be `long long`.
  * n can be far larger than a typical fixed-size array (`int a[100]`); reading values on the fly
    or allocating n elements is required.
  * Unlike add/multiply this problem HAS a size parameter, so the complexity metric can tell
    O(n) from O(n^2).

Interface (same as problems/add.py): SAMPLE_INPUT, solve, valid_input, corner_cases, fuzz_input,
gen_input, explain. Optional, used by testgen.py: general_cases, CATEGORY_NOTES.
"""
INT_MIN, INT_MAX = -2**31, 2**31 - 1
MAX_N = 100000
SAMPLE_INPUT = "5\n1 2 3 4 5\n"

CATEGORY_NOTES = {
    "single": "n = 1, including the 32-bit limits",
    "zeros": "every value is 0",
    "negatives": "negative values and mixed signs at the limits",
    "int_overflow": "the sum does not fit in a 32-bit int (needs a long long accumulator)",
    "large_n": "n larger than a typical fixed-size array",
    "whitespace": "one value per line, extra spaces, CRLF, no trailing newline",
}


def _parse(inp):
    toks = inp.split()
    n = int(toks[0])
    return n, [int(t) for t in toks[1:1 + n]]


def _case(values):
    return f"{len(values)}\n{' '.join(str(v) for v in values)}\n"


def solve(inp):
    _, vals = _parse(inp)
    return f"{sum(vals)}\n"


def valid_input(inp):
    if len(inp) > 2_000_000:
        return False
    toks = inp.split()
    try:
        n = int(toks[0])
        vals = [int(t) for t in toks[1:]]
    except (ValueError, IndexError):
        return False
    return 1 <= n <= MAX_N and len(vals) == n and all(INT_MIN <= v <= INT_MAX for v in vals)


def general_cases():
    return [
        ("3\n10 20 30\n", "small positive values"),
        ("4\n-1 2 -3 4\n", "mixed signs"),
        ("1\n42\n", "a single value"),
    ]


def corner_cases():
    return {
        "single": ["1\n0\n", "1\n-2147483648\n", "1\n2147483647\n"],
        "zeros": ["4\n0 0 0 0\n"],
        "negatives": ["3\n-5 -10 -15\n", "2\n-2147483648 2147483647\n"],
        "int_overflow": ["2\n2147483647 1\n", "3\n2147483647 2147483647 2147483647\n",
                         "2\n-2147483648 -1\n"],
        "large_n": [_case(range(1, 1001)), _case([7] * 10000)],
        "whitespace": ["3\n1\n2\n3\n", "3\n  1   2\t3  \n", "3\n1 2 3", "3 1 2 3\n", "3\r\n1 2 3\r\n"],
    }


def fuzz_input(rng):
    edges = [0, 1, -1, INT_MAX, INT_MIN]
    n = rng.randint(1, 30)
    vals = [rng.choice(edges) if rng.random() < 0.25 else rng.randint(-10**6, 10**6) for _ in range(n)]
    return _case(vals)


def gen_input(n, rng):
    """n random values: the complexity estimator profiles growing n."""
    return _case([rng.randint(-1000, 1000) for _ in range(max(1, n))])


def _wrap32(x):
    return (x + 2**31) % 2**32 - 2**31


def explain(inp, expected, got, note=""):
    try:
        n, vals = _parse(inp)
    except Exception:
        n, vals = None, []
    g = got.strip()
    if n is not None and vals:
        s = sum(vals)
        if not INT_MIN <= s <= INT_MAX and g == str(_wrap32(s)):
            return (f"The sum {s} does not fit in a 32-bit int, and the program printed the wrapped value "
                    f"{g}: the running total overflowed. Use a `long long` accumulator and print it with %lld.")
        if not INT_MIN <= s <= INT_MAX:
            return f"The sum {s} does not fit in a 32-bit int; use a `long long` accumulator."
        prefix = 0
        for k, v in enumerate(vals[:-1], 1):
            prefix += v
            if g == str(prefix) and prefix != s:
                return (f"The program printed the sum of only the first {k} of {n} values: check the loop "
                        "bound, and do not store the values in a fixed-size array smaller than n.")
        if n > 1 and g == str(s - vals[0]) and vals[0] != 0:
            return "The program skipped the first value (loop starts at 1 instead of 0?)."
    if g == "":
        return "The program printed nothing for this input (did it reach printf?)."
    if got.split() == expected.split():
        return "The value is right but the output format differs (check spaces / the trailing newline)."
    if not inp.endswith("\n"):
        return "Input has no trailing newline; make sure the program does not depend on one."
    return "Output differs from the correct sum. Re-check how n and the values are read."
