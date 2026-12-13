"""Trusted reference for the problem 'rod cutting: maximum revenue' (dynamic programming).

How the program is used
    stdin : the rod length n (1 <= n <= 1000), then n prices p1 .. pn, where pi (0 <= pi <= 10^9) is
            the price of a piece of length i. Separated by any whitespace (usually two lines).
    stdout: the maximum revenue obtainable by cutting the rod into pieces of integer length (or not
            cutting it at all), followed by a newline.
    sample: "8\\n1 5 8 9 10 17 17 20"  ->  "22"     (2 + 6: 5 + 17)

Spec decisions (printed in the report):
  * Prices can be up to 10^9, so the revenue can exceed 2^31 - 1 (e.g. 1000 pieces of length 1);
    the expected output is the exact value, which needs a 64-bit `long long`.
  * Greedy by best price per unit of length is NOT optimal (n = 4, prices 1 20 33 36: greedy takes
    3 + 1 = 34, the best is 2 + 2 = 40). Dynamic programming is expected:
    best[len] = max over the first cut c (1..len) of p[c] + best[len - c].
  * Plain recursion without memoisation is exponential and runs out of time for n around 35.

Interface (same as problems/add.py): SAMPLE_INPUT, solve, valid_input, corner_cases, fuzz_input,
gen_input, explain. Optional, used by testgen.py: general_cases, CATEGORY_NOTES.
"""
INT_MAX = 2**31 - 1
MAX_N, MAX_PRICE = 1000, 10**9
SAMPLE_INPUT = "8\n1 5 8 9 10 17 17 20\n"

CATEGORY_NOTES = {
    "no_cut_best": "selling the rod uncut is the best choice",
    "all_ones_best": "cutting into pieces of length 1 is the best choice",
    "greedy_fails": "the best price per unit of length is not the best plan",
    "zero_prices": "every price is 0",
    "int_overflow": "the revenue does not fit in a 32-bit int (needs long long)",
    "large_n": "n = 1000: recursion without memoisation runs out of time",
    "whitespace": "one price per line, all on one line, CRLF, no trailing newline",
}


def _parse(inp):
    toks = inp.split()
    n = int(toks[0])
    return n, [int(t) for t in toks[1:1 + n]]


def _case(prices):
    prices = list(prices)
    return f"{len(prices)}\n{' '.join(str(p) for p in prices)}\n"


def _table(n, prices):
    """best[len] = maximum revenue; first[len] = the first piece of an optimal plan."""
    best, first = [0] * (n + 1), [0] * (n + 1)
    for length in range(1, n + 1):
        b, f = -1, 0
        for cut in range(1, length + 1):
            v = prices[cut - 1] + best[length - cut]
            if v > b:
                b, f = v, cut
        best[length], first[length] = b, f
    return best, first


def _pieces(n, prices):
    _, first = _table(n, prices)
    out = []
    while n:
        out.append(first[n])
        n -= first[n]
    return sorted(out, reverse=True)


def _greedy(n, prices):
    """Repeatedly cut the piece (fitting the remaining length) with the best price per unit length.
    Ties go to the shorter piece (strict >, exact comparison with cross-multiplication)."""
    total, left = 0, n
    while left:
        pick = 1
        for length in range(2, left + 1):
            if prices[length - 1] * pick > prices[pick - 1] * length:
                pick = length
        total += prices[pick - 1]
        left -= pick
    return total


def solve(inp):
    n, prices = _parse(inp)
    return f"{_table(n, prices)[0][n]}\n"


def valid_input(inp):
    if len(inp) > 20_000:
        return False
    toks = inp.split()
    try:
        n = int(toks[0])
        prices = [int(t) for t in toks[1:]]
    except (ValueError, IndexError):
        return False
    return 1 <= n <= MAX_N and len(prices) == n and all(0 <= p <= MAX_PRICE for p in prices)


def general_cases():
    return [
        ("4\n1 5 8 9\n", "cut 4 into 2 + 2 for 10"),
        ("1\n7\n", "a rod of length 1 cannot be cut"),
        ("3\n3 5 8\n", "three pieces of length 1 (9) beat the whole rod (8)"),
    ]


def corner_cases():
    return {
        "no_cut_best": ["5\n1 2 3 4 20\n"],
        "all_ones_best": ["4\n10 1 1 1\n"],
        "greedy_fails": ["4\n1 20 33 36\n", "7\n1 9 14 20 23 30 1\n"],
        "zero_prices": ["3\n0 0 0\n"],
        "int_overflow": ["3\n1000000000 1000000000 1000000000\n", _case([MAX_PRICE] * MAX_N)],
        "large_n": [_case(3 * i + (i % 7) for i in range(1, MAX_N + 1))],
        "whitespace": ["4\n1\n5\n8\n9\n", "4 1 5 8 9", "4\r\n1 5 8 9\r\n"],
    }


def fuzz_input(rng):
    n = rng.randint(1, 25)
    if rng.random() < 0.15:
        return _case(rng.randint(MAX_PRICE // 2, MAX_PRICE) for _ in range(n))
    return _case(rng.randint(0, 10 * i) for i in range(1, n + 1))


def gen_input(n, rng):
    """A rod of length n with random prices: the DP does about n^2 / 2 steps."""
    n = min(max(n, 1), MAX_N)
    return _case(rng.randint(1, 3 * i) for i in range(1, n + 1))


def explain_abnormal(inp, got, note=""):
    if got.startswith("(timeout"):
        return ("Too slow: recursion that tries every first cut without remembering results is exponential "
                "(about 2^n calls). Store best[len] once computed (memoisation) or fill it bottom-up: O(n^2).")
    return None


def _wrap32(x):
    return (x + 2**31) % 2**32 - 2**31


def explain(inp, expected, got, note=""):
    try:
        n, prices = _parse(inp)
        want = int(expected)
        g = int(got.strip())
    except Exception:
        n = None
    if n is not None:
        if want > INT_MAX and g == _wrap32(want):
            return (f"The best revenue {want} does not fit in a 32-bit int, and the program printed the wrapped "
                    f"value {g}. Keep the DP table and the sums in `long long` and print with %lld.")
        if want > INT_MAX and g < want:
            return f"The best revenue {want} does not fit in a 32-bit int; use `long long` for the DP table."
        pieces = _pieces(n, prices)
        shown = " + ".join(str(p) for p in pieces) if len(pieces) <= 12 else f"{len(pieces)} pieces"
        if g == _greedy(n, prices) and g != want:
            return (f"That is the greedy answer (always cut the piece with the best price per unit of length). "
                    f"Greedy is not optimal here: cutting {n} into {shown} earns {want}. Use dynamic "
                    "programming: best[len] = max over the first cut c of price[c] + best[len - c].")
        if g == prices[n - 1] and g < want:
            return (f"{g} is the price of the uncut rod, but cutting earns more: {shown} gives {want}. "
                    "Try every first cut for every length.")
        if g < want:
            return (f"A better set of cuts exists: {shown} earns {want} (the program found {g}). "
                    "Make sure best[len] tries every first cut c = 1 .. len.")
        if g > want:
            return (f"{g} is more than any set of cuts can earn (the maximum is {want}); check that the pieces "
                    "add up to exactly n and that price[c] is the price of length c (off-by-one index?).")
    if got.strip() == "":
        return "The program printed nothing for this input (did it reach printf?)."
    if got.split() == expected.split():
        return "The value is right but the output format differs (check spaces / the trailing newline)."
    return "Output differs from the maximum revenue. Re-check how n and the prices are read."
