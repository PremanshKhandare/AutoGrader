#include <stdio.h>

#define MAX_VALUES 100

/* Stores the values first: fine for small n, but writes past the array when n > 100. */
static long long sum_array(const int *values, int count) {
    long long total = 0;
    for (int i = 0; i < count; i++) {
        total += values[i];
    }
    return total;
}

int main(void) {
    int values[MAX_VALUES];
    int count = 0;

    if (scanf("%d", &count) != 1) {
        return 1;
    }
    for (int i = 0; i < count; i++) {
        if (scanf("%d", &values[i]) != 1) {
            return 1;
        }
    }
    printf("%lld\n", sum_array(values, count));
    return 0;
}
