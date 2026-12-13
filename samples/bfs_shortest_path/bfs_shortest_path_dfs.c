#include <stdio.h>
#include <stdlib.h>

/* Bug: depth-first search reports the length of the FIRST path it finds, not the shortest. */
static int *head, *next_edge, *target, *visited;
static int edge_total;
static int found = -1;

static void add_edge(int from, int to) {
    target[edge_total] = to;
    next_edge[edge_total] = head[from];
    head[from] = edge_total++;
}

static void dfs(int u, int goal, int depth) {
    if (found >= 0) {
        return;
    }
    if (u == goal) {
        found = depth;
        return;
    }
    visited[u] = 1;
    for (int e = head[u]; e != -1; e = next_edge[e]) {
        if (!visited[target[e]]) {
            dfs(target[e], goal, depth + 1);
        }
    }
}

int main(void) {
    int n = 0, m = 0, source = 0, goal = 0;

    if (scanf("%d %d", &n, &m) != 2) {
        return 1;
    }
    head = malloc((size_t)(n + 1) * sizeof *head);
    visited = calloc((size_t)n + 1, sizeof *visited);
    next_edge = malloc((size_t)(2 * m + 1) * sizeof *next_edge);
    target = malloc((size_t)(2 * m + 1) * sizeof *target);
    if (!head || !visited || !next_edge || !target) {
        return 1;
    }
    for (int u = 0; u <= n; u++) {
        head[u] = -1;
    }
    for (int i = 0; i < m; i++) {
        int u = 0, v = 0;
        if (scanf("%d %d", &u, &v) != 2) {
            return 1;
        }
        add_edge(u, v);
        add_edge(v, u);
    }
    if (scanf("%d %d", &source, &goal) != 2) {
        return 1;
    }
    dfs(source, goal, 0);
    printf("%d\n", found);
    return 0;
}
