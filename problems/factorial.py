"""Trusted reference for the problem 'factorial of n'.

How the program is used
    stdin : one integer n with 0 <= n <= 20
    stdout: n! followed by a newline
    sample: "5"  ->  "120"

Spec decisions (printed in the report):
  * 0! = 1 by definition.
  * 12! = 479001600 is the largest factorial that fits a signed 32-bit int; 13! = 6227020800 does
    not. 20! = 2432902008176640000 still fits a signed 64-bit `long long`, which is why n <= 20.
    A correct program therefore keeps the running product in `long long` / `unsigned long long`;
    the expected output for 13 is 6227020800, never the wrapped `int` value.

Interface (same as problems/add.py): SAMPLE_INPUT, solve, valid_input, corner_cases, fuzz_input,
gen_input, explain. Optional, used by testgen.py: general_cases, CATEGORY_NOTES.
"""
import math

INT_MAX = 2**31 - 1
MAX_N = 20
SAMPLE_INPUT = "5\n"

CATEGORY_NOTES = {
    "zero": "0! is 1 by definition",
    "one": "1! is 1 (smallest loop)",
    "int_limit": "12! is the largest factorial that fits a 32-bit int",
    "int_overflow": "13! and above need a 64-bit type; 20! is the largest that fits long long",
    "whitespace": "leading/trailing spaces, blank lines, CRLF, no trailing newline",
}


def _parse(inp):
    return int(inp.split()[0])


def solve(inp):
    return f"{math.factorial(_parse(inp))}\n"


def valid_input(inp):
    parts = inp.split()
    if len(parts) != 1 or len(inp) > 100:
        return False
    try:
        return 0 <= int(parts[0]) <= MAX_N
    except ValueError:
        return False


def general_cases():
    return [
        ("3\n", "small n: 3! = 6"),
        ("7\n", "7! = 5040"),
        ("10\n", "10! = 3628800"),
    ]


def corner_cases():
    return {
        "zero": ["0\n"],
        "one": ["1\n"],
        "int_limit": ["12\n"],
        "int_overflow": ["13\n", "15\n", "20\n"],
        "whitespace": ["  5\n", "5", "5  \r\n", "\n\n5\n"],
    }


def fuzz_input(rng):
    n = rng.randint(0, MAX_N)
    return rng.choice([f"{n}\n", f" {n}\n", f"{n}"])


def gen_input(n, rng):
    """Complexity input of size n (capped at 20 by the problem, so growth is hard to see)."""
    return f"{min(n, MAX_N)}\n"


def _wrap32(x):
    return (x + 2**31) % 2**32 - 2**31


def explain(inp, expected, got, note=""):
    try:
        n = _parse(inp)
    except Exception:
        n = None
    g = got.strip()
    if n is not None and 0 <= n <= MAX_N:
        f = math.factorial(n)
        if n == 0 and g == "0":
            return ("0! is 1 by definition. Start the running product at 1 (not 0 or n) so the "
                    "loop can run zero times.")
        if f > INT_MAX and g in (str(_wrap32(f)), str(f % 2**32)):
            return (f"{n}! = {f} does not fit in a 32-bit int, and the program printed the wrapped "
                    f"value {g}: the product overflowed. Keep it in `long long` or "
                    "`unsigned long long` (20! = 2432902008176640000 still fits) and print with %lld / %llu.")
        if f > INT_MAX:
            return f"{n}! = {f} does not fit in a 32-bit int; use a 64-bit type for the running product."
        if n >= 1 and g == str(math.factorial(n - 1)):
            return f"The program printed {n - 1}! instead of {n}!: the loop runs one time too few (check `<` vs `<=`)."
        if g == str(math.factorial(n + 1)):
            return f"The program printed {n + 1}! instead of {n}!: the loop runs one time too many."
    if g == "":
        return "The program printed nothing for this input (did it reach printf?)."
    if got.split() == expected.split():
        return "The value is right but the output format differs (check spaces / the trailing newline)."
    if not inp.endswith("\n"):
        return "Input has no trailing newline; make sure the program does not depend on one."
    return "Output differs from n!. Re-check the loop bounds and the starting value of the product."
