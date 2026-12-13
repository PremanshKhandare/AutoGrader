#include <stdio.h>
#include <limits.h>

/* Bug: distances stored in int overflow on long paths with heavy edges. */
static int head[2001], next_edge[20000], target[20000], weight[20000];
static int dist[2001], settled[2001];

int main(void) {
    int n = 0, m = 0;

    if (scanf("%d %d", &n, &m) != 2 || n < 1 || n > 2000 || m < 0 || m > 20000) {
        return 1;
    }
    for (int u = 0; u <= n; u++) {
        head[u] = -1;
        dist[u] = INT_MAX;
    }
    for (int e = 0; e < m; e++) {
        int from = 0;
        if (scanf("%d %d %d", &from, &target[e], &weight[e]) != 3) {
            return 1;
        }
        next_edge[e] = head[from];
        head[from] = e;
    }
    dist[1] = 0;
    for (int round = 0; round < n; round++) {
        int u = -1;
        for (int v = 1; v <= n; v++) {
            if (!settled[v] && dist[v] != INT_MAX && (u < 0 || dist[v] < dist[u])) {
                u = v;
            }
        }
        if (u < 0) {
            break;
        }
        settled[u] = 1;
        for (int e = head[u]; e != -1; e = next_edge[e]) {
            if (dist[u] + weight[e] < dist[target[e]]) {
                dist[target[e]] = dist[u] + weight[e];
            }
        }
    }
    for (int u = 1; u <= n; u++) {
        printf(u > 1 ? " %d" : "%d", dist[u] == INT_MAX ? -1 : dist[u]);
    }
    printf("\n");
    return 0;
}
