#include <stdio.h>

/* Bug (for this spec): swap-based backtracking prints every permutation, but not in lexicographic order. */
static int values[6];

static void swap(int i, int j) {
    int tmp = values[i];
    values[i] = values[j];
    values[j] = tmp;
}

static void permute(int pos, int n) {
    if (pos == n) {
        for (int i = 0; i < n; i++) {
            printf(i ? " %d" : "%d", values[i]);
        }
        printf("\n");
        return;
    }
    for (int i = pos; i < n; i++) {
        swap(pos, i);
        permute(pos + 1, n);
        swap(pos, i);
    }
}

int main(void) {
    int n = 0;

    if (scanf("%d", &n) != 1 || n < 1 || n > 6) {
        return 1;
    }
    for (int i = 0; i < n; i++) {
        values[i] = i + 1;
    }
    permute(0, n);
    return 0;
}
