"""Trusted reference for the problem '0/1 knapsack' (dynamic programming).

How the program is used
    stdin : first line n W (1 <= n <= 100, 0 <= W <= 10000); then n lines "w v": the weight
            (1 <= w <= 10000) and value (0 <= v <= 1000000) of each item
    stdout: the largest total value of a set of items whose total weight is at most W; each item at most once
    sample: "4 7\\n1 1\\n3 4\\n4 5\\n5 7"  ->  "9"     (items 3+4 weigh 7, value 4+5)

Spec decisions (printed in the report):
  * 0/1: every item is used at most once (iterating the capacity upwards in a 1-D table silently turns
    it into the unbounded knapsack; the "reuse_trap" category catches that).
  * Greedy by value/weight ratio is not optimal ("greedy_fails").
  * Trying every subset is O(2^n) and n can be 100 ("large_n" times out); DP is O(n * W).
"""
from functools import lru_cache

MAX_N, MAX_W, MAX_V = 100, 10000, 1000000
SAMPLE_INPUT = "4 7\n1 1\n3 4\n4 5\n5 7\n"

CATEGORY_NOTES = {
    "zero_capacity": "W = 0: nothing fits",
    "too_heavy": "every item is heavier than W",
    "greedy_fails": "best value/weight ratio first is not optimal",
    "take_all": "everything fits",
    "single_item": "one item that fits / does not fit",
    "reuse_trap": "an item may be taken only once",
    "large_n": "n = 100: trying every subset (2^100) times out",
    "whitespace": "items on one line, extra spaces, no trailing newline",
}


def _parse(inp):
    t = [int(x) for x in inp.split()]
    n, cap = t[0], t[1]
    items = tuple((t[2 + 2 * i], t[3 + 2 * i]) for i in range(n))
    return cap, items


@lru_cache(maxsize=512)
def _best(cap, items):
    best = [0] * (cap + 1)
    for w, v in items:
        for c in range(cap, w - 1, -1):
            if best[c - w] + v > best[c]:
                best[c] = best[c - w] + v
    return best[cap]


def _unbounded(cap, items):
    best = [0] * (cap + 1)
    for c in range(1, cap + 1):
        for w, v in items:
            if w <= c and best[c - w] + v > best[c]:
                best[c] = best[c - w] + v
    return best[cap]


def _greedy_ratio(cap, items):
    total = 0
    for w, v in sorted(items, key=lambda it: -it[1] / it[0]):
        if w <= cap:
            cap -= w
            total += v
    return total


def solve(inp):
    cap, items = _parse(inp)
    return f"{_best(cap, items)}\n"


def valid_input(inp):
    if len(inp) > 10000:
        return False
    try:
        t = [int(x) for x in inp.split()]
    except ValueError:
        return False
    if len(t) < 2:
        return False
    n, cap = t[0], t[1]
    rest = t[2:]
    if not (1 <= n <= MAX_N and 0 <= cap <= MAX_W and len(rest) == 2 * n):
        return False
    return all(1 <= rest[2 * i] <= MAX_W and 0 <= rest[2 * i + 1] <= MAX_V for i in range(n))


def _case(cap, items):
    return f"{len(items)} {cap}\n" + "".join(f"{w} {v}\n" for w, v in items)


def general_cases():
    return [("3 50\n10 60\n20 100\n30 120\n", "classic example: 20 + 30 -> 220"),
            ("3 10\n5 10\n4 40\n6 30\n", "two items fit, three do not"),
            ("5 15\n12 4\n2 2\n1 1\n1 2\n4 10\n", "pick the light, valuable items")]


def corner_cases():
    big = [((i * 37) % 97 + 1, (i * 53) % 1000 + 1) for i in range(100)]
    return {
        "zero_capacity": ["2 0\n1 5\n2 3\n"],
        "too_heavy": ["2 5\n6 10\n7 20\n"],
        "greedy_fails": ["3 50\n10 60\n20 100\n30 120\n", "3 10\n6 30\n5 20\n5 20\n"],
        "take_all": ["3 100\n10 1\n20 2\n30 3\n"],
        "single_item": ["1 10\n10 7\n", "1 9\n10 7\n"],
        "reuse_trap": ["1 10\n3 5\n", "2 9\n3 10\n4 11\n"],
        "large_n": [_case(2000, big), _case(10000, big)],
        "whitespace": ["2 5 2 3 3 4", "  2  5\n2   3\n3 4  \n", "2 5\r\n2 3\r\n3 4\r\n"],
    }


def fuzz_input(rng):
    n = rng.randint(1, 12)
    return _case(rng.randint(0, 50), [(rng.randint(1, 20), rng.randint(0, 100)) for _ in range(n)])


def gen_input(n, rng):
    """Complexity input: n items, W = 1000 (profile sizes 25, 50, 100)."""
    return _case(1000, [(rng.randint(1, 100), rng.randint(1, 1000)) for _ in range(max(1, n))])


def explain_abnormal(inp, got, note=""):
    if got.startswith("(timeout"):
        return ("Too slow: trying every subset of items is O(2^n) and n can be 100. Use DP over the capacity: "
                "for each item, for c = W down to w: dp[c] = max(dp[c], dp[c - w] + v).")
    if got.startswith("(crashed"):
        return ("Crashed: a DP table sized for fewer items / a smaller W than the limits, or a large local "
                "2-D array overflowing the stack (make it static or use a 1-D table).")
    return None


def explain(inp, expected, got, note=""):
    try:
        cap, items = _parse(inp)
        g = int(got.split()[0])
    except Exception:
        return "The program must print one integer: the best total value."
    best = _best(cap, items)
    if g == _unbounded(cap, items) and g != best:
        return (f"The program printed {g}, which needs some item more than once (unbounded knapsack). In 0/1 "
                "knapsack each item is used at most once: loop the capacity DOWNWARDS in a 1-D table, or use a "
                "2-D table dp[i][c].")
    if g == _greedy_ratio(cap, items) and g != best:
        return (f"The program printed {g}, the result of taking items by best value/weight ratio. Greedy is not "
                f"optimal for 0/1 knapsack; the best value is {best}. Use dynamic programming.")
    if g == sum(v for _, v in items) and g > best:
        return "The program added every item's value: it ignores the capacity W."
    if g > best:
        return f"{g} is more than any set of items that fits in W = {cap} can give (best: {best})."
    return f"The best value is {best}, the program found {g}: check the DP recurrence and the table size."
