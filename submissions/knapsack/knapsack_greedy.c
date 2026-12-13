#include <stdio.h>
#include <stdlib.h>

typedef struct { int weight; int value; } Item;

/* Bug: takes items by best value/weight ratio; greedy is not optimal for 0/1 knapsack. */
static int by_ratio(const void *a, const void *b) {
    const Item *x = a, *y = b;
    long long lhs = (long long)y->value * x->weight, rhs = (long long)x->value * y->weight;
    return (lhs > rhs) - (lhs < rhs);
}

int main(void) {
    int item_count = 0;
    int capacity = 0;
    Item items[100];

    if (scanf("%d %d", &item_count, &capacity) != 2 || item_count < 1 || item_count > 100) {
        return 1;
    }
    for (int i = 0; i < item_count; i++) {
        if (scanf("%d %d", &items[i].weight, &items[i].value) != 2) {
            return 1;
        }
    }
    qsort(items, (size_t)item_count, sizeof *items, by_ratio);
    int total = 0;
    for (int i = 0; i < item_count; i++) {
        if (items[i].weight <= capacity) {
            capacity -= items[i].weight;
            total += items[i].value;
        }
    }
    printf("%d\n", total);
    return 0;
}
