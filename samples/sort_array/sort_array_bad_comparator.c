#include <stdio.h>
#include <stdlib.h>

/* Bug: a - b overflows when a and b are far apart (INT_MAX - INT_MIN), so the order is wrong. */
static int compare_ints(const void *left, const void *right) {
    return *(const int *)left - *(const int *)right;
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
    qsort(values, (size_t)count, sizeof *values, compare_ints);
    for (int i = 0; i < count; i++) {
        printf(i ? " %d" : "%d", values[i]);
    }
    printf("\n");
    free(values);
    return 0;
}
