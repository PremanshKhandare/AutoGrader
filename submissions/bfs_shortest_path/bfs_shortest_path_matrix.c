#include <stdio.h>
#include <string.h>

/* Bug: an adjacency matrix sized for 1000 nodes. Wrong (and far too big) for n up to 100000. */
#define MAX_NODES 1000
static char adjacent[MAX_NODES + 1][MAX_NODES + 1];
static int dist[MAX_NODES + 1];
static int queue[MAX_NODES + 1];

static int bfs(int n, int source, int goal) {
    memset(dist, -1, sizeof dist);
    int front = 0, back = 0;
    dist[source] = 0;
    queue[back++] = source;
    while (front < back) {
        int u = queue[front++];
        for (int v = 1; v <= n; v++) {          /* O(n) per node: O(n^2) overall */
            if (adjacent[u][v] && dist[v] < 0) {
                dist[v] = dist[u] + 1;
                queue[back++] = v;
            }
        }
    }
    return dist[goal];
}

int main(void) {
    int n = 0, m = 0, source = 0, goal = 0;

    if (scanf("%d %d", &n, &m) != 2) {
        return 1;
    }
    for (int i = 0; i < m; i++) {
        int u = 0, v = 0;
        if (scanf("%d %d", &u, &v) != 2) {
            return 1;
        }
        adjacent[u][v] = adjacent[v][u] = 1;
    }
    if (scanf("%d %d", &source, &goal) != 2) {
        return 1;
    }
    printf("%d\n", bfs(n, source, goal));
    return 0;
}
