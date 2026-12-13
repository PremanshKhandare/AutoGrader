"""Trusted reference for the problem 'multiply two integers'.

How the program is used
    stdin : two integers a and b on one line, separated by whitespace; each fits a signed 32-bit int
    stdout: the product a * b followed by a newline
    sample: "6 7"  ->  "42"

Spec decision (printed in the report): the expected output is the MATHEMATICAL product.
|a * b| <= 2^62, so it always fits a signed 64-bit `long long`, but often not an `int`.
Signed overflow is undefined behaviour in C, so for "65536 65536" the expected output is
4294967296 and never the wrapped value 0. A correct program multiplies in 64 bits:
`(long long)a * b`. Writing `long long p = a * b;` is NOT enough: the multiplication is still
done in `int` and overflows before the result is widened.

Interface (same as problems/add.py): SAMPLE_INPUT, solve, valid_input, corner_cases, fuzz_input,
gen_input, explain. Optional, used by testgen.py to label generated tests: general_cases,
CATEGORY_NOTES.
"""
INT_MIN, INT_MAX = -2**31, 2**31 - 1
SAMPLE_INPUT = "6 7\n"

CATEGORY_NOTES = {
    "zero": "a factor is 0, so the product is 0",
    "identity": "multiplying by 1 or -1 at the 32-bit limits",
    "negatives": "sign rules: negative x positive, negative x negative",
    "boundaries": "largest products that still fit in a 32-bit int",
    "int_overflow": "product does not fit in a 32-bit int (needs long long arithmetic)",
    "whitespace": "unusual spacing, tabs, CRLF, no trailing newline",
}


def _parse(inp):
    a, b = (int(x) for x in inp.split())
    return a, b


def solve(inp):
    a, b = _parse(inp)
    return f"{a * b}\n"


def valid_input(inp):
    """True if `inp` is a legal input for the problem (used to vet LLM-proposed and manual tests)."""
    parts = inp.split()
    if len(parts) != 2 or len(inp) > 200:
        return False
    try:
        return all(INT_MIN <= int(p) <= INT_MAX for p in parts)
    except ValueError:
        return False


def general_cases():
    """(input, why) pairs: ordinary inputs a first test file should contain."""
    return [
        ("3 4\n", "two small positive numbers"),
        ("-5 6\n", "negative times positive"),
        ("-8 -9\n", "two negatives give a positive product"),
        ("123 1000\n", "larger values that still fit in int"),
    ]


def corner_cases():
    """category -> inputs, in a fixed order (reproducibility)."""
    return {
        "zero": ["0 0\n", "0 12345\n", "-99 0\n"],
        "identity": ["1 2147483647\n", "-1 5\n", "1 -2147483648\n"],
        "negatives": ["-1 -1\n", "-7 3\n", "3 -7\n"],
        "boundaries": ["46340 46340\n", "-46340 46341\n", "2147483647 1\n"],
        "int_overflow": ["65536 65536\n", "46341 46341\n", "2147483647 2\n", "-2147483648 -1\n",
                         "-2147483648 -2147483648\n", "2147483647 2147483647\n"],
        "whitespace": ["3   4\n", "\t3 \t 4\n", "3 4", "  3 4  \n", "3 4\r\n", "3\n4\n"],
    }


def fuzz_input(rng):
    edges = [0, 1, -1, INT_MAX, INT_MIN, 46340, 46341, -46341, 65536, -65536]

    def pick():
        r = rng.random()
        if r < 0.3:
            return rng.choice(edges)
        if r < 0.6:
            return rng.randint(-1000, 1000)
        return rng.randint(INT_MIN, INT_MAX)
    return f"{pick()} {pick()}\n"


def gen_input(n, rng):
    """Input of 'size' n for the complexity estimator. Like add, this problem has no size
    parameter, so every n yields the same shape of input (only O(1) can be shown)."""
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
        p = a * b
        if not INT_MIN <= p <= INT_MAX:
            fix = ("Multiply in 64 bits: `(long long)a * b`, or read both numbers into `long long`. "
                   "Note that `long long p = a * b;` still multiplies in `int` and overflows first.")
            if g == str(_wrap32(p)):
                return (f"{a} * {b} = {p} does not fit in a 32-bit int, and the program printed the "
                        f"wrapped value {g}: the multiplication overflowed (undefined behaviour in C). " + fix)
            return f"{a} * {b} = {p} does not fit in a 32-bit int. " + fix
        if g == str(a + b) and a + b != p:
            return (f"The program printed {g}, which is {a} + {b}: it adds instead of multiplying "
                    "(wrong operator, or the file was graded with the wrong problem profile).")
        if p != 0 and g == str(-p):
            return "The magnitude is right but the sign is wrong: check how negative numbers are read."
    if g == "":
        return "The program printed nothing for this input (did it reach printf?)."
    if got.split() == expected.split():
        return "The value is right but the output format differs (check spaces / the trailing newline)."
    if not inp.endswith("\n"):
        return "Input has no trailing newline; make sure the program does not depend on one."
    return "Output differs from the correct product. Re-check the arithmetic and the input parsing."
