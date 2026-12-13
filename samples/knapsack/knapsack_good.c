#include <stdio.h>

#define MAX_CAPACITY 10000

/* best[c] = best value with total weight <= c, using the items seen so far. */
static int best[MAX_CAPACITY + 1];

/* Adds one item; the capacity loop runs DOWNWARDS so the item is used at most once. */
static void add_item(int weight, int value, int capacity) {
    for (int c = capacity; c >= weight; c--) {
        if (best[c - weight] + value > best[c]) {
            best[c] = best[c - weight] + value;
        }
    }
}

int main(void) {
    int item_count = 0;
    int capacity = 0;

    if (scanf("%d %d", &item_count, &capacity) != 2 || capacity < 0 || capacity > MAX_CAPACITY) {
        return 1;
    }
    for (int i = 0; i < item_count; i++) {
        int weight = 0;
        int value = 0;
        if (scanf("%d %d", &weight, &value) != 2) {
            return 1;
        }
        add_item(weight, value, capacity);
    }
    printf("%d\n", best[capacity]);
    return 0;
}
