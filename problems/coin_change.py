"""Trusted reference for the problem 'coin change: fewest coins' (dynamic programming).

How the program is used
    stdin : first line k amount (1 <= k <= 20, 0 <= amount <= 100000);
            second line k DISTINCT coin values (1 <= coin <= 10000), unlimited supply of each
    stdout: the minimum number of coins whose values add up to exactly `amount`, or -1 if impossible
    sample: "3 11\\n1 2 5"  ->  "3"      (5 + 5 + 1)

Spec decisions (printed in the report):
  * amount 0 needs 0 coins.
  * Greedy (always take the largest coin) is NOT correct for arbitrary coins: for 1 3 4 and amount 6
    greedy gives 3 coins (4+1+1) but the answer is 2 (3+3). The "greedy_fails" category checks this.
  * Plain recursion tries every combination (exponential) and times out on "large_amount";
    bottom-up DP is O(k * amount).
"""
from functools import lru_cache

MAX_K, MAX_AMOUNT, MAX_COIN = 20, 100000, 10000
SAMPLE_INPUT = "3 11\n1 2 5\n"

CATEGORY_NOTES = {
    "zero_amount": "amount 0 needs 0 coins",
    "impossible": "no combination works: print -1",
    "greedy_fails": "taking the largest coin first is not optimal",
    "single_coin": "only one coin value",
    "unsorted_coins": "coins are not given in sorted order",
    "large_amount": "amount up to 100000: exponential recursion times out, DP does not",
    "whitespace": "coins on separate lines, everything on one line, extra spaces",
}


def _parse(inp):
    t = [int(x) for x in inp.split()]
    k, amount = t[0], t[1]
    return amount, t[2:2 + k]


@lru_cache(maxsize=512)
def _min_coins(amount, coins):
    inf = amount + 1
    best = [0] + [inf] * amount
    for c in coins:
        for x in range(c, amount + 1):
            if best[x - c] + 1 < best[x]:
                best[x] = best[x - c] + 1
    return best[amount] if best[amount] <= amount else -1


def _greedy(amount, coins):
    count = 0
    for c in sorted(coins, reverse=True):
        count += amount // c
        amount %= c
    return count if amount == 0 else -1


def solve(inp):
    amount, coins = _parse(inp)
    return f"{_min_coins(amount, tuple(coins))}\n"


def valid_input(inp):
    if len(inp) > 10000:
        return False
    try:
        t = [int(x) for x in inp.split()]
    except ValueError:
        return False
    if len(t) < 3:
        return False
    k, amount, coins = t[0], t[1], t[2:]
    return (1 <= k <= MAX_K and 0 <= amount <= MAX_AMOUNT and len(coins) == k
            and len(set(coins)) == k and all(1 <= c <= MAX_COIN for c in coins))


def general_cases():
    return [("4 63\n1 5 10 25\n", "everyday coins: 25+25+10+1+1+1"),
            ("2 3\n2 4\n", "odd amount with even coins: impossible"),
            ("3 6\n1 3 4\n", "3+3 beats the greedy 4+1+1")]


def corner_cases():
    return {
        "zero_amount": ["2 0\n3 5\n"],
        "impossible": ["2 7\n2 4\n", "1 1\n2\n"],
        "greedy_fails": ["3 30\n1 15 25\n", "4 12\n1 6 9 10\n"],
        "single_coin": ["1 99\n3\n", "1 100\n1\n"],
        "unsorted_coins": ["3 11\n5 1 2\n"],
        "large_amount": ["4 100000\n1 7 23 9973\n", "3 99999\n2 4 6\n"],
        "whitespace": ["3 11\n1\n2\n5\n", "3 11 1 2 5", "  3   11\n 1 2 5  \n"],
    }


def fuzz_input(rng):
    k = rng.randint(1, 5)
    coins = rng.sample(range(1, 31), k)
    return f"{k} {rng.randint(0, 120)}\n{' '.join(map(str, coins))}\n"


def gen_input(n, rng):
    """Complexity input: fixed coins, amount = n (profile sizes 1000, 4000, 16000)."""
    return f"4 {n}\n1 7 23 97\n"


def explain_abnormal(inp, got, note=""):
    if got.startswith("(timeout"):
        return ("Too slow: plain recursion over 'use this coin or not' is exponential. Use bottom-up DP: "
                "dp[0] = 0, dp[x] = min over coins c <= x of dp[x - c] + 1 (O(k * amount)).")
    if got.startswith("(crashed"):
        return ("Crashed: a dp array sized for a smaller amount (it needs amount + 1 entries), or deep "
                "recursion overflowing the stack.")
    return None


def explain(inp, expected, got, note=""):
    try:
        amount, coins = _parse(inp)
        g = int(got.split()[0])
    except Exception:
        return "The program must print one integer: the fewest coins, or -1."
    best = _min_coins(amount, tuple(coins))
    if amount == 0 and g != 0:
        return "amount 0 needs 0 coins (dp[0] = 0)."
    if best == -1:
        return f"No combination of these coins makes {amount}; the program must print -1 (it printed {g})."
    if g == -1:
        return (f"{amount} CAN be made with {best} coins, but the program printed -1: check how 'infinity' is "
                "initialised and that dp[0] = 0.")
    greedy = _greedy(amount, coins)
    if g == greedy and greedy != best:
        return (f"The program printed {g}, which is what greedy (largest coin first) gives, but the minimum is "
                f"{best}. Greedy is not optimal for arbitrary coins; use dynamic programming over amounts.")
    if g < best:
        return f"{g} coins cannot make {amount} exactly; the minimum is {best}. Check that every coin used is counted."
    return f"The program printed {g}, but {amount} can be made with {best} coins. Check the DP transition."
