#include <stdio.h>

/* Bug: computes b - a instead of a - b. */
static long long difference(long long first, long long second) {
    return second - first;
}

int main(void) {
    long long first = 0;
    long long second = 0;

    if (scanf("%lld %lld", &first, &second) != 2) {
        return 1;
    }
    printf("%lld\n", difference(first, second));
    return 0;
}
