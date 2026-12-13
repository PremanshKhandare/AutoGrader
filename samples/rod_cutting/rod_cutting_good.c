#include <stdio.h>

#define MAX_LENGTH 1000

static long long price[MAX_LENGTH + 1];   /* price[len]: selling price of a piece of length len */
static long long best[MAX_LENGTH + 1];    /* best[len]: maximum revenue for a rod of length len */

/* best[len] = max over the first cut c of price[c] + best[len - c]. O(n^2), 64-bit sums. */
static long long max_revenue(int length) {
    best[0] = 0;
    for (int len = 1; len <= length; len++) {
        best[len] = 0;
        for (int cut = 1; cut <= len; cut++) {
            long long candidate = price[cut] + best[len - cut];
            if (candidate > best[len]) {
                best[len] = candidate;
            }
        }
    }
    return best[length];
}

int main(void) {
    int length = 0;

    if (scanf("%d", &length) != 1 || length < 1 || length > MAX_LENGTH) {
        return 1;
    }
    /* Read the price of every piece length 1 .. n. */
    for (int piece = 1; piece <= length; piece++) {
        if (scanf("%lld", &price[piece]) != 1) {
            return 1;
        }
    }
    printf("%lld\n", max_revenue(length));
    return 0;
}
