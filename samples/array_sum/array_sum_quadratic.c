#include <stdio.h>
#include <stdlib.h>

/* Correct answer, but recomputes the running total from scratch for every element: O(n^2). */
static long long prefix_sum(const int *values, int upto) {
    long long total = 0;
    for (int j = 0; j <= upto; j++) {
        total += values[j];
    }
    return total;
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
    long long total = 0;
    for (int i = 0; i < count; i++) {
        if (scanf("%d", &values[i]) != 1) {
            break;
        }
        total = prefix_sum(values, i);
    }
    printf("%lld\n", total);
    free(values);
    return 0;
}
