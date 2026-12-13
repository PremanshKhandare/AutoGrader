#include <stdio.h>

/* Right answers, but recursion without memoisation is exponential: hopeless for n = 1000. */
static long long price[1001];

static long long revenue(int length) {
    long long best = 0;
    for (int cut = 1; cut <= length; cut++) {
        long long candidate = price[cut] + revenue(length - cut);
        if (candidate > best) {
            best = candidate;
        }
    }
    return best;
}

int main(void) {
    int length = 0;

    if (scanf("%d", &length) != 1 || length < 1 || length > 1000) {
        return 1;
    }
    for (int i = 1; i <= length; i++) {
        if (scanf("%lld", &price[i]) != 1) {
            return 1;
        }
    }
    printf("%lld\n", revenue(length));
    return 0;
}
