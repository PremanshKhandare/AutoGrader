#include <stdio.h>

/* Right recurrence, but int sums overflow once the revenue passes 2^31 - 1. */
static int price[1001];
static int best[1001];

static int max_revenue(int length) {
    for (int len = 1; len <= length; len++) {
        best[len] = 0;
        for (int cut = 1; cut <= len; cut++) {
            if (price[cut] + best[len - cut] > best[len]) {
                best[len] = price[cut] + best[len - cut];
            }
        }
    }
    return best[length];
}

int main(void) {
    int length = 0;

    if (scanf("%d", &length) != 1 || length < 1 || length > 1000) {
        return 1;
    }
    for (int i = 1; i <= length; i++) {
        if (scanf("%d", &price[i]) != 1) {
            return 1;
        }
    }
    printf("%d\n", max_revenue(length));
    return 0;
}
