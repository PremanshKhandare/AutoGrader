#include <stdio.h>
#include <stdbool.h>

#define MAX_N 12

/* Which columns and diagonals are already attacked. */
static bool column_used[MAX_N];
static bool diag_used[2 * MAX_N];       /* row + col */
static bool anti_diag_used[2 * MAX_N];  /* row - col + n - 1 */

static void mark(int row, int col, int n, bool used) {
    column_used[col] = used;
    diag_used[row + col] = used;
    anti_diag_used[row - col + n - 1] = used;
}

/* Places one queen per row; prunes as soon as a square is attacked. */
static long long count_solutions(int row, int n) {
    if (row == n) {
        return 1;
    }
    long long total = 0;
    for (int col = 0; col < n; col++) {
        if (column_used[col] || diag_used[row + col] || anti_diag_used[row - col + n - 1]) {
            continue;
        }
        mark(row, col, n, true);
        total += count_solutions(row + 1, n);
        mark(row, col, n, false);     /* undo the choice: backtrack */
    }
    return total;
}

int main(void) {
    int n = 0;

    if (scanf("%d", &n) != 1 || n < 1 || n > MAX_N) {
        return 1;
    }
    printf("%lld\n", count_solutions(0, n));
    return 0;
}
