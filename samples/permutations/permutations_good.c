#include <stdio.h>
#include <stdbool.h>

#define MAX_N 6

static int current[MAX_N];        /* the permutation being built */
static bool used[MAX_N + 1];      /* used[value]: value is already placed */

/* Prints one permutation: numbers separated by single spaces. */
static void print_permutation(int length) {
    for (int pos = 0; pos < length; pos++) {
        printf(pos ? " %d" : "%d", current[pos]);
    }
    printf("\n");
}

/* Fills position `pos` with each unused number, smallest first: lexicographic order. */
static void permute(int pos, int length) {
    if (pos == length) {            /* every position filled */
        print_permutation(length);
        return;
    }
    for (int value = 1; value <= length; value++) {
        if (!used[value]) {
            used[value] = true;
            current[pos] = value;
            permute(pos + 1, length);
            used[value] = false;      /* backtrack */
        }
    }
}

int main(void) {
    int length = 0;

    /* Read n and print every permutation of 1 .. n. */
    if (scanf("%d", &length) != 1 || length < 1 || length > MAX_N) {
        return 1;
    }
    permute(0, length);
    return 0;
}
