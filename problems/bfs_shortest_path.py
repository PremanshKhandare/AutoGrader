"""Trusted reference for the problem 'shortest path in an unweighted graph' (graphs, BFS).

How the program is used
    stdin : first line n m (1 <= n <= 100000 nodes, 0 <= m <= 200000 edges); then m lines "u v",
            an UNDIRECTED edge between nodes u and v (1 <= u, v <= n, u != v; an edge may repeat);
            last line "s t"
    stdout: the smallest number of edges on a path from s to t, or -1 if t cannot be reached from s
            (0 when s = t)
    sample: "4 4\\n1 2\\n2 3\\n3 4\\n1 3\\n1 4"  ->  "2"     (1 - 3 - 4)

Spec decisions (printed in the report):
  * Breadth-first search gives shortest paths in unweighted graphs; depth-first search finds *a* path,
    not necessarily the shortest ("dfs_trap" checks this).
  * Edges are undirected: add both u -> v and v -> u.
  * n can be 100000, so an n x n adjacency matrix does not fit in memory: use adjacency lists
    ("large" has 20000 / 50000 nodes).
"""
from collections import deque

MAX_N, MAX_M = 100000, 200000
SAMPLE_INPUT = "4 4\n1 2\n2 3\n3 4\n1 3\n1 4\n"

CATEGORY_NOTES = {
    "same_node": "s = t: distance 0",
    "unreachable": "t is in another component: print -1",
    "dfs_trap": "depth-first search finds a longer path first",
    "cycle": "the graph has a cycle; nodes must be marked visited",
    "multi_edges": "the same edge appears twice",
    "large": "20000 / 50000 nodes: needs adjacency lists, not a matrix",
    "whitespace": "everything on one line, extra spaces, CRLF",
}


def _parse(inp):
    t = [int(x) for x in inp.split()]
    n, m = t[0], t[1]
    edges = [(t[2 + 2 * i], t[3 + 2 * i]) for i in range(m)]
    s, tt = t[2 + 2 * m], t[3 + 2 * m]
    return n, edges, s, tt


def _bfs(n, edges, s, t, directed=False):
    adj = [[] for _ in range(n + 1)]
    for u, v in edges:
        adj[u].append(v)
        if not directed:
            adj[v].append(u)
    dist = [-1] * (n + 1)
    dist[s] = 0
    q = deque([s])
    while q:
        u = q.popleft()
        for v in adj[u]:
            if dist[v] < 0:
                dist[v] = dist[u] + 1
                q.append(v)
    return dist[t]


def solve(inp):
    n, edges, s, t = _parse(inp)
    return f"{_bfs(n, edges, s, t)}\n"


def valid_input(inp):
    if len(inp) > 4_000_000:
        return False
    try:
        t = [int(x) for x in inp.split()]
    except ValueError:
        return False
    if len(t) < 4:
        return False
    n, m = t[0], t[1]
    if not (1 <= n <= MAX_N and 0 <= m <= MAX_M and len(t) == 4 + 2 * m):
        return False
    nodes = t[2:]
    if not all(1 <= x <= n for x in nodes):
        return False
    return all(t[2 + 2 * i] != t[3 + 2 * i] for i in range(m))


def _case(n, edges, s, t):
    return f"{n} {len(edges)}\n" + "".join(f"{u} {v}\n" for u, v in edges) + f"{s} {t}\n"


def general_cases():
    return [("3 2\n1 2\n2 3\n1 3\n", "a simple chain"),
            ("4 2\n1 2\n3 4\n1 4\n", "two separate components"),
            ("6 7\n1 2\n1 3\n2 4\n3 4\n4 5\n5 6\n2 6\n1 6\n", "a shortcut edge 2 - 6")]


def corner_cases():
    path = [(i, i + 1) for i in range(1, 20000)]
    star = [(1, i) for i in range(2, 50001)]
    return {
        "same_node": ["3 2\n1 2\n2 3\n2 2\n", "1 0\n1 1\n"],
        "unreachable": ["4 2\n1 2\n3 4\n1 4\n", "3 0\n1 3\n"],
        "dfs_trap": ["5 5\n1 2\n2 3\n3 4\n4 5\n1 5\n1 4\n"],
        "cycle": ["6 7\n1 2\n2 3\n3 4\n4 5\n5 6\n6 1\n1 4\n1 4\n"],
        "multi_edges": ["3 4\n1 2\n1 2\n2 3\n2 3\n1 3\n"],
        "large": [_case(20000, path, 1, 20000), _case(50000, star, 2, 50000)],
        "whitespace": ["3 2 1 2 2 3 1 3", "  3   2\n1 2\n 2 3 \n1  3  \n", "3 2\r\n1 2\r\n2 3\r\n1 3\r\n"],
    }


def fuzz_input(rng):
    n = rng.randint(2, 12)
    edges = []
    for _ in range(rng.randint(0, 15)):
        u, v = rng.sample(range(1, n + 1), 2)
        edges.append((u, v))
    return _case(n, edges, rng.randint(1, n), rng.randint(1, n))


def gen_input(n, rng):
    """Complexity input: a path 1..n plus n random extra edges (profile sizes 1000, 4000, 16000)."""
    n = max(2, n)
    edges = [(i, i + 1) for i in range(1, n)]
    for _ in range(n):
        u, v = rng.sample(range(1, n + 1), 2)
        edges.append((u, v))
    return _case(n, edges, 1, n)


def explain_abnormal(inp, got, note=""):
    try:
        n = _parse(inp)[0]
    except Exception:
        return None
    if got.startswith("(crashed") and n > 1000:
        return (f"Crashed on a graph with {n} nodes: an n x n adjacency matrix (or fixed-size arrays) does not "
                "fit. Store adjacency lists sized from n and m (malloc), e.g. head/next/to arrays.")
    if got.startswith("(timeout"):
        return (f"Too slow for {n} nodes: BFS must visit every node and edge once (O(n + m)). Scanning a whole "
                "adjacency-matrix row for every node is O(n^2).")
    return None


def explain(inp, expected, got, note=""):
    try:
        n, edges, s, t = _parse(inp)
        g = int(got.split()[0])
    except Exception:
        return "The program must print one integer: the number of edges on the shortest path, or -1."
    best = _bfs(n, edges, s, t)
    if s == t and g != 0:
        return "s equals t, so the distance is 0."
    if best == -1:
        return f"Node {t} cannot be reached from node {s}; the program must print -1 (it printed {g})."
    if g == -1 or (g != best and g == _bfs(n, edges, s, t, directed=True)):
        return ("The program treats the edges as one-way. The graph is undirected: for every edge u v add both "
                "u -> v and v -> u.")
    if g > best:
        return (f"The program found a path with {g} edges, but the shortest has {best}. Depth-first search does "
                "not give shortest paths: use breadth-first search (a queue) and mark a node visited when it is "
                "put in the queue.")
    return f"No path from {s} to {t} has only {g} edges (shortest: {best}). Check how distances are updated."
