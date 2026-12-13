#include <stdio.h>

/* Multiplies two integers in 64 bits: |a * b| <= 2^62 always fits a long long. */
static long long multiply(long long lhs, long long rhs) {
    return lhs * rhs;
}

int main(void) {
    long long lhs = 0;
    long long rhs = 0;

    /* Read both numbers from one line of input. */
    if (scanf("%lld %lld", &lhs, &rhs) != 2) {
        return 1;
    }
    printf("%lld\n", multiply(lhs, rhs));
    return 0;
}
