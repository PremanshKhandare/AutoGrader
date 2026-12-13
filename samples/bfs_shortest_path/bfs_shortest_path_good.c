#include <stdio.h>
#include <stdlib.h>

/* Adjacency lists: the edges leaving a node are head[node], next_edge[head[node]], ... (-1 ends a list). */
static int *head;
static int *next_edge;
static int *target;
static int edge_total;

static void add_edge(int from, int to) {
    target[edge_total] = to;
    next_edge[edge_total] = head[from];
    head[from] = edge_total++;
}

/* Allocates the lists and reads the undirected edges (each stored in both directions). */
static int read_graph(int node_count, int edge_count) {
    head = malloc((size_t)(node_count + 1) * sizeof *head);
    next_edge = malloc((size_t)(2 * edge_count + 1) * sizeof *next_edge);
    target = malloc((size_t)(2 * edge_count + 1) * sizeof *target);
    if (head == NULL || next_edge == NULL || target == NULL) {
        return 0;
    }
    for (int node = 0; node <= node_count; node++) {
        head[node] = -1;
    }
    for (int index = 0; index < edge_count; index++) {
        int first = 0, second = 0;
        if (scanf("%d %d", &first, &second) != 2) {
            return 0;
        }
        add_edge(first, second);
        add_edge(second, first);
    }
    return 1;
}

/* Breadth-first search: a node is first reached along a shortest path. O(n + m). */
static int shortest_path(int node_count, int source, int goal) {
    int *dist = malloc((size_t)(node_count + 1) * sizeof *dist);
    int *queue = malloc((size_t)(node_count + 1) * sizeof *queue);
    if (dist == NULL || queue == NULL) {
        exit(1);
    }
    for (int node = 0; node <= node_count; node++) {
        dist[node] = -1;
    }
    int front = 0, back = 0;
    dist[source] = 0;
    queue[back++] = source;
    while (front < back) {
        int current = queue[front++];
        for (int edge = head[current]; edge != -1; edge = next_edge[edge]) {
            int neighbor = target[edge];
            if (dist[neighbor] < 0) {            /* mark visited when it enters the queue */
                dist[neighbor] = dist[current] + 1;
                queue[back++] = neighbor;
            }
        }
    }
    int answer = dist[goal];
    free(dist);
    free(queue);
    return answer;
}

int main(void) {
    int node_count = 0, edge_count = 0, source = 0, goal = 0;

    /* Input: n m, then m edges, then the two endpoints s t. */
    if (scanf("%d %d", &node_count, &edge_count) != 2 || node_count < 1 || edge_count < 0) {
        return 1;
    }
    if (!read_graph(node_count, edge_count) || scanf("%d %d", &source, &goal) != 2) {
        return 1;
    }
    printf("%d\n", shortest_path(node_count, source, goal));
    free(head);
    free(next_edge);
    free(target);
    return 0;
}
