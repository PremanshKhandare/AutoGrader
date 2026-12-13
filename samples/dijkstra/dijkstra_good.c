#include <stdio.h>
#include <stdbool.h>

#define MAX_NODES 2000
#define MAX_EDGES 20000

/* Directed edges as adjacency lists; distances in 64 bits (they can exceed 2^31 - 1). */
static int head[MAX_NODES + 1];
static int next_edge[MAX_EDGES];
static int target[MAX_EDGES];
static long long weight[MAX_EDGES];
static long long dist[MAX_NODES + 1];      /* -1 = not reached yet */
static bool settled[MAX_NODES + 1];

/* Reads the m directed edges "from to weight" into the adjacency lists. */
static int read_edges(int node_count, int edge_count) {
    for (int node = 0; node <= node_count; node++) {
        head[node] = -1;
    }
    for (int edge = 0; edge < edge_count; edge++) {
        int from = 0;
        if (scanf("%d %d %lld", &from, &target[edge], &weight[edge]) != 3) {
            return 0;
        }
        next_edge[edge] = head[from];
        head[from] = edge;
    }
    return 1;
}

/* The unsettled node with the smallest known distance, or -1 if no reachable node is left. */
static int closest_unsettled(int node_count) {
    int best = -1;
    for (int node = 1; node <= node_count; node++) {
        if (!settled[node] && dist[node] >= 0 && (best < 0 || dist[node] < dist[best])) {
            best = node;
        }
    }
    return best;
}

/* Dijkstra with an array: O(n^2 + m), fine for n = 2000. */
static void shortest_paths(int node_count) {
    for (int node = 1; node <= node_count; node++) {
        dist[node] = -1;
    }
    dist[1] = 0;
    for (int current = closest_unsettled(node_count); current != -1; current = closest_unsettled(node_count)) {
        settled[current] = true;
        for (int edge = head[current]; edge != -1; edge = next_edge[edge]) {
            long long candidate = dist[current] + weight[edge];
            if (dist[target[edge]] < 0 || candidate < dist[target[edge]]) {
                dist[target[edge]] = candidate;    /* relax the edge */
            }
        }
    }
}

int main(void) {
    int node_count = 0, edge_count = 0;

    /* Input: n m, then m lines "from to weight". */
    if (scanf("%d %d", &node_count, &edge_count) != 2 || node_count < 1 || node_count > MAX_NODES) {
        return 1;
    }
    if (edge_count < 0 || edge_count > MAX_EDGES || !read_edges(node_count, edge_count)) {
        return 1;
    }
    shortest_paths(node_count);
    for (int node = 1; node <= node_count; node++) {
        printf(node > 1 ? " %lld" : "%lld", dist[node]);
    }
    printf("\n");
    return 0;
}
