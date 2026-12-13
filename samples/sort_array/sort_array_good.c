#include <stdio.h>
#include <stdlib.h>

/* qsort comparator: (a > b) - (a < b) never overflows, unlike a - b. */
static int compare_ints(const void *left, const void *right) {
    int a = *(const int *)left;
    int b = *(const int *)right;
    return (a > b) - (a < b);
}

/* Prints the values separated by single spaces, then a newline. */
static void print_values(const int *values, int count) {
    for (int i = 0; i < count; i++) {
        printf(i ? " %d" : "%d", values[i]);
    }
    printf("\n");
}

int main(void) {
    int count = 0;

    if (scanf("%d", &count) != 1 || count < 1) {
        return 1;
    }
    int *values = malloc((size_t)count * sizeof *values);
    if (values == NULL) {
        return 1;
    }
    for (int i = 0; i < count; i++) {
        if (scanf("%d", &values[i]) != 1) {
            free(values);
            return 1;
        }
    }
    qsort(values, (size_t)count, sizeof *values, compare_ints);   /* O(n log n) */
    print_values(values, count);
    free(values);
    return 0;
}
