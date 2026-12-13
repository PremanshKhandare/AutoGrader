"""Trusted reference for the problem 'integer division'.

How the program is used
    stdin : two integers a and b on one line; each fits a signed 32-bit int and b != 0
    stdout: the integer quotient a / b followed by a newline
    sample: "17 5"  ->  "3"

Spec decisions (printed in the report):
  * C semantics: the quotient is truncated TOWARD ZERO, so -7 / 2 = -3 (not -4, which is floor division).
  * -2147483648 / -1 = 2147483648 does not fit an int. In C that division is undefined behaviour and on
    x86 it crashes the program (SIGFPE), so a correct program divides in `long long`.
  * b = 0 is never given (valid_input rejects it).
"""
INT_MIN, INT_MAX = -2**31, 2**31 - 1
SAMPLE_INPUT = "17 5\n"

CATEGORY_NOTES = {
    "exact": "the division has no remainder",
    "truncation": "negative operands: C truncates toward zero (-7 / 2 = -3)",
    "smaller_dividend": "|a| < |b|, so the quotient is 0",
    "one": "dividing by 1 or -1 at the 32-bit limits",
    "int_overflow": "INT_MIN / -1 does not fit in an int (crashes with SIGFPE on x86)",
    "whitespace": "unusual spacing, tabs, CRLF, no trailing newline",
}


def _parse(inp):
    a, b = (int(x) for x in inp.split())
    return a, b


def quotient(a, b):
    """C division: truncate toward zero."""
    q = abs(a) // abs(b)
    return q if (a >= 0) == (b > 0) else -q


def solve(inp):
    a, b = _parse(inp)
    return f"{quotient(a, b)}\n"


def valid_input(inp):
    parts = inp.split()
    if len(parts) != 2 or len(inp) > 200:
        return False
    try:
        a, b = int(parts[0]), int(parts[1])
    except ValueError:
        return False
    return INT_MIN <= a <= INT_MAX and INT_MIN <= b <= INT_MAX and b != 0


def general_cases():
    return [("100 10\n", "exact division"), ("7 2\n", "remainder is dropped"),
            ("-9 3\n", "negative dividend"), ("1000000 -7\n", "negative divisor")]


def corner_cases():
    return {
        "exact": ["20 5\n", "-20 5\n", "0 7\n"],
        "truncation": ["-7 2\n", "7 -2\n", "-7 -2\n", "-1 2\n"],
        "smaller_dividend": ["3 7\n", "-3 7\n"],
        "one": ["2147483647 1\n", "-2147483648 1\n", "2147483647 -1\n"],
        "int_overflow": ["-2147483648 -1\n"],
        "whitespace": ["17   5\n", "\t17 \t 5\n", "17 5", "  17 5  \n", "17 5\r\n", "17\n5\n"],
    }


def fuzz_input(rng):
    edges = [1, -1, 2, -2, INT_MAX, INT_MIN, 7]
    a = rng.choice(edges + [0]) if rng.random() < 0.3 else rng.randint(INT_MIN, INT_MAX)
    b = 0
    while b == 0:
        b = rng.choice(edges) if rng.random() < 0.4 else rng.randint(-1000, 1000)
    return f"{a} {b}\n"


def gen_input(n, rng):
    return SAMPLE_INPUT


def explain_abnormal(inp, got, note=""):
    try:
        a, b = _parse(inp)
    except Exception:
        return None
    if a == INT_MIN and b == -1 and got.startswith("(crashed"):
        return ("-2147483648 / -1 = 2147483648 does not fit in an int: in C this division is undefined and "
                "the CPU raises SIGFPE, which killed the program. Divide in `long long`.")
    return None


def explain(inp, expected, got, note=""):
    try:
        a, b = _parse(inp)
    except Exception:
        a = b = None
    g = got.strip()
    if a is not None and b:
        q = quotient(a, b)
        if not INT_MIN <= q <= INT_MAX:
            return f"{a} / {b} = {q} does not fit in a 32-bit int; divide in `long long`."
        if "." in g:
            return ("The program printed a floating-point value. Print the integer quotient "
                    "(integer division of the two integers, format %d / %lld).")
        if g == str(a // b) and a // b != q:
            return (f"The program printed {g}, which is floor division. C truncates toward zero: "
                    f"{a} / {b} = {q}.")
        if a != 0 and g == str(quotient(b, a)) and quotient(b, a) != q:
            return f"The program printed {g} = {b} / {a}: dividend and divisor are swapped."
        rem = a - q * b  # C remainder: same sign as a
        if g == str(rem) and rem != q:
            return "The program printed the remainder (%) instead of the quotient (/)."
    if g == "":
        return "The program printed nothing for this input (did it reach printf?)."
    if got.split() == expected.split():
        return "The value is right but the output format differs (check spaces / the trailing newline)."
    return "Output differs from the integer quotient a / b. Re-check the operator and the input parsing."
