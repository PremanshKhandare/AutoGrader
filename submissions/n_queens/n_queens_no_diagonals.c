#include <stdio.h>
#include <stdbool.h>

/* Bug: only checks columns, never the diagonals, so it counts n! placements. */
static bool column_used[12];

static long long count_solutions(int row, int n) {
    if (row == n) {
        return 1;
    }
    long long total = 0;
    for (int col = 0; col < n; col++) {
        if (!column_used[col]) {
            column_used[col] = true;
            total += count_solutions(row + 1, n);
            column_used[col] = false;
        }
    }
    return total;
}

int main(void) {
    int n = 0;

    if (scanf("%d", &n) != 1 || n < 1 || n > 12) {
        return 1;
    }
    printf("%lld\n", count_solutions(0, n));
    return 0;
}
