"""Trusted reference for the problem 'subtract two integers'.

How the program is used
    stdin : two integers a and b on one line; each fits a signed 32-bit int
    stdout: a - b followed by a newline
    sample: "10 3"  ->  "7"

Spec decision: the expected output is the MATHEMATICAL difference. 0 - (-2147483648) = 2147483648
does not fit an int, so a correct program subtracts in `long long`. The order matters: a - b, not b - a.
"""
INT_MIN, INT_MAX = -2**31, 2**31 - 1
SAMPLE_INPUT = "10 3\n"

CATEGORY_NOTES = {
    "zero": "subtracting 0 / subtracting from 0",
    "order": "a - b is not b - a",
    "negatives": "negative operands that still fit in int",
    "int_overflow": "the difference does not fit in a 32-bit int (needs long long)",
    "whitespace": "unusual spacing, tabs, CRLF, no trailing newline",
}


def _parse(inp):
    a, b = (int(x) for x in inp.split())
    return a, b


def solve(inp):
    a, b = _parse(inp)
    return f"{a - b}\n"


def valid_input(inp):
    parts = inp.split()
    if len(parts) != 2 or len(inp) > 200:
        return False
    try:
        return all(INT_MIN <= int(p) <= INT_MAX for p in parts)
    except ValueError:
        return False


def general_cases():
    return [("20 8\n", "positive result"), ("3 10\n", "negative result"),
            ("-4 -9\n", "subtracting a negative number")]


def corner_cases():
    return {
        "zero": ["0 0\n", "5 0\n", "0 5\n"],
        "order": ["1 100\n", "100 1\n"],
        "negatives": ["-5 -5\n", "-1 2147483647\n", "-2147483647 1\n"],
        "int_overflow": ["0 -2147483648\n", "-2147483648 1\n", "2147483647 -1\n", "-2147483648 2147483647\n"],
        "whitespace": ["9   4\n", "\t9 \t 4\n", "9 4", "  9 4  \n", "9 4\r\n", "9\n4\n"],
    }


def fuzz_input(rng):
    edges = [0, 1, -1, INT_MAX, INT_MIN]

    def pick():
        return rng.choice(edges) if rng.random() < 0.3 else rng.randint(INT_MIN, INT_MAX)
    return f"{pick()} {pick()}\n"


def gen_input(n, rng):
    return SAMPLE_INPUT


def _wrap32(x):
    return (x + 2**31) % 2**32 - 2**31


def explain(inp, expected, got, note=""):
    try:
        a, b = _parse(inp)
    except Exception:
        a = b = None
    g = got.strip()
    if a is not None:
        d = a - b
        if not INT_MIN <= d <= INT_MAX:
            return (f"{a} - {b} = {d} does not fit in a 32-bit int" +
                    (f"; the program printed the wrapped value {g}" if g == str(_wrap32(d)) else "") +
                    ". Subtract in `long long`: read both numbers into long long variables.")
        if g == str(b - a) and a != b:
            return f"The program printed {g} = {b} - {a}: the operands are swapped (the problem asks for a - b)."
        if g == str(a + b) and b != 0:
            return f"The program printed {g} = {a} + {b}: it adds instead of subtracting."
    if g == "":
        return "The program printed nothing for this input (did it reach printf?)."
    if got.split() == expected.split():
        return "The value is right but the output format differs (check spaces / the trailing newline)."
    return "Output differs from a - b. Re-check the operator and the input parsing."
