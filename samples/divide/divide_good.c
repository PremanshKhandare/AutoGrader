#include <stdio.h>

/* Integer quotient in 64 bits: C truncates toward zero, and INT_MIN / -1 fits a long long. */
static long long divide(long long dividend, long long divisor) {
    return dividend / divisor;
}

int main(void) {
    long long dividend = 0;
    long long divisor = 0;

    /* The problem guarantees divisor != 0; reject bad input anyway. */
    if (scanf("%lld %lld", &dividend, &divisor) != 2 || divisor == 0) {
        return 1;
    }
    printf("%lld\n", divide(dividend, divisor));
    return 0;
}
