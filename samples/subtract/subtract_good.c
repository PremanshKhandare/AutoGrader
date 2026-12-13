#include <stdio.h>

/* Returns a - b in 64 bits: 0 - INT_MIN does not fit in an int. */
static long long subtract(long long minuend, long long subtrahend) {
    return minuend - subtrahend;
}

int main(void) {
    long long minuend = 0;
    long long subtrahend = 0;

    /* Read both numbers from one line of input. */
    if (scanf("%lld %lld", &minuend, &subtrahend) != 2) {
        return 1;
    }
    printf("%lld\n", subtract(minuend, subtrahend));
    return 0;
}
