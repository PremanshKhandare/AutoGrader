"""Trusted reference for the problem 'single-source shortest paths, non-negative weights' (graphs, Dijkstra).

How the program is used
    stdin : first line n m (1 <= n <= 2000 nodes, 0 <= m <= 20000 edges); then m lines "u v w", a
            DIRECTED edge u -> v with weight w (1 <= u, v <= n, 0 <= w <= 10000000)
    stdout: n numbers separated by spaces: the shortest distance from node 1 to node 1, 2, ..., n,
            or -1 for a node that cannot be reached
    sample: "4 5\\n1 2 4\\n1 3 1\\n3 2 2\\n2 4 1\\n3 4 5"  ->  "0 3 1 4"

Spec decisions (printed in the report):
  * Distances can reach about 2 * 10^10 (1999 edges of weight 10^7), more than an int holds: use
    `long long` ("int_overflow" category).
  * Edges are one-way ("directed" category); unreachable nodes print -1, not an 'infinity' value.
  * The output is compared value by value ("tokens" mode), so one distance per line is also accepted.
  * The O(n^2) array version and the O((n + m) log n) heap version are both accepted
    (complexity required: O(n^2)); Floyd-Warshall (O(n^3)) is too slow for n = 2000.
"""
import heapq

INT_MAX = 2**31 - 1
MAX_N, MAX_M, MAX_W = 2000, 20000, 10**7
SAMPLE_INPUT = "4 5\n1 2 4\n1 3 1\n3 2 2\n2 4 1\n3 4 5\n"

CATEGORY_NOTES = {
    "single_node": "n = 1: just '0'",
    "unreachable": "nodes that cannot be reached print -1",
    "directed": "an edge u -> v cannot be used from v to u",
    "zero_weights": "weight-0 edges",
    "multi_edges": "several edges between the same pair: the lightest counts",
    "relaxation": "a path with more edges can be shorter (counting edges is wrong)",
    "int_overflow": "distances above 2^31 - 1 (need long long)",
    "large": "n = 2000, m = 20000",
    "whitespace": "everything on one line, extra spaces, CRLF",
}


def _parse(inp):
    t = [int(x) for x in inp.split()]
    n, m = t[0], t[1]
    return n, [(t[2 + 3 * i], t[3 + 3 * i], t[4 + 3 * i]) for i in range(m)]


def _dist(n, edges, directed=True, weighted=True):
    adj = [[] for _ in range(n + 1)]
    for u, v, w in edges:
        w = w if weighted else 1
        adj[u].append((v, w))
        if not directed:
            adj[v].append((u, w))
    dist = [-1] * (n + 1)
    dist[1] = 0
    heap = [(0, 1)]
    while heap:
        d, u = heapq.heappop(heap)
        if d != dist[u]:
            continue  # stale heap entry
        for v, w in adj[u]:
            nd = d + w
            if dist[v] < 0 or nd < dist[v]:
                dist[v] = nd
                heapq.heappush(heap, (nd, v))
    return dist[1:]


def solve(inp):
    n, edges = _parse(inp)
    return " ".join(map(str, _dist(n, edges))) + "\n"


def valid_input(inp):
    if len(inp) > 1_000_000:
        return False
    try:
        t = [int(x) for x in inp.split()]
    except ValueError:
        return False
    if len(t) < 2:
        return False
    n, m = t[0], t[1]
    if not (1 <= n <= MAX_N and 0 <= m <= MAX_M and len(t) == 2 + 3 * m):
        return False
    return all(1 <= t[2 + 3 * i] <= n and 1 <= t[3 + 3 * i] <= n and 0 <= t[4 + 3 * i] <= MAX_W
               for i in range(m))


def _case(n, edges):
    return f"{n} {len(edges)}\n" + "".join(f"{u} {v} {w}\n" for u, v, w in edges)


def general_cases():
    return [("3 3\n1 2 5\n2 3 5\n1 3 20\n", "two short edges beat one long edge"),
            ("3 1\n1 2 7\n", "node 3 is unreachable"),
            ("5 7\n1 2 2\n1 3 6\n2 3 3\n2 4 8\n3 4 1\n4 5 2\n3 5 9\n", "several competing paths")]


def corner_cases():
    chain = [(i, i + 1, MAX_W) for i in range(1, 300)]
    big = [(i, i + 1, (i * 7) % 1000 + 1) for i in range(1, 2000)]
    big += [((i * 37) % 2000 + 1, (i * 91) % 2000 + 1, (i * 13) % 100000) for i in range(18001)]
    return {
        "single_node": ["1 0\n"],
        "unreachable": ["4 2\n1 2 3\n3 4 1\n"],
        "directed": ["3 2\n2 1 5\n1 3 2\n"],
        "zero_weights": ["3 3\n1 2 0\n2 3 0\n1 3 1\n"],
        "multi_edges": ["2 3\n1 2 9\n1 2 4\n1 2 6\n"],
        "relaxation": ["4 4\n1 2 1\n1 3 10\n2 3 1\n3 4 1\n"],
        "int_overflow": [_case(300, chain)],
        "large": [_case(2000, big)],
        "whitespace": ["2 1 1 2 5", "  3 2\n1 2  4\n 2 3 4 \n", "2 1\r\n1 2 5\r\n"],
    }


def fuzz_input(rng):
    n = rng.randint(1, 10)
    edges = [(rng.randint(1, n), rng.randint(1, n), rng.choice([0, rng.randint(1, 50), rng.randint(1, MAX_W)]))
             for _ in range(rng.randint(0, 20))]
    return _case(n, edges)


def gen_input(n, rng):
    """Complexity input: n nodes, a path 1..n plus 3n random edges (profile sizes 250 .. 2000)."""
    n = max(2, min(n, MAX_N))
    edges = [(i, i + 1, rng.randint(1, 1000)) for i in range(1, n)]
    edges += [(rng.randint(1, n), rng.randint(1, n), rng.randint(1, 1000)) for _ in range(3 * n)]
    return _case(n, edges)


def _wrap32(x):
    return (x + 2**31) % 2**32 - 2**31


def explain_abnormal(inp, got, note=""):
    if got.startswith("(timeout"):
        return ("Too slow: Dijkstra with an array is O(n^2) and with a heap O((n + m) log n), both fine for "
                "n = 2000. Floyd-Warshall (O(n^3)) or re-running relaxation until nothing changes is not.")
    if got.startswith("(crashed"):
        return ("Crashed: arrays sized below the limits (n = 2000, m = 20000), or a large local 2-D array "
                "(an adjacency matrix inside main) overflowing the stack: make it static or global.")
    return None


def explain(inp, expected, got, note=""):
    try:
        n, edges = _parse(inp)
        out = [int(x) for x in got.split()]
    except Exception:
        return "The program must print n integers: the distance to every node, -1 when unreachable."
    want = _dist(n, edges)
    if len(out) != n:
        return f"The program printed {len(out)} number(s); it must print one distance for each of the n = {n} nodes."
    i = next((k for k in range(n) if out[k] != want[k]), None)
    if i is None:
        return "The distances are right but the format differs."
    node, g, w = i + 1, out[i], want[i]
    if w == -1:
        return (f"Node {node} cannot be reached from node 1, so print -1 (the program printed {g}, probably its "
                "'infinity' value).")
    if w > INT_MAX and g == _wrap32(w):
        return (f"The distance to node {node} is {w}, more than an int holds; the program printed the wrapped value "
                f"{g}. Store distances in `long long` and print with %lld.")
    if out == _dist(n, edges, directed=False):
        return "The program treats edges as two-way. They are directed: an edge u v w only goes from u to v."
    if out == _dist(n, edges, weighted=False):
        return ("The program counts edges instead of adding weights (that is BFS). Use Dijkstra: always settle the "
                "unvisited node with the smallest tentative distance, then relax its edges.")
    if g == -1:
        return f"Node {node} is reachable (distance {w}), but the program printed -1."
    return (f"The distance to node {node} is {w}, the program printed {g}. Relax every edge: if dist[u] + w < dist[v] "
            "then dist[v] = dist[u] + w, and pick the unsettled node with the smallest distance each step.")
