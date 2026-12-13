#include <stdio.h>

/* Bug: prints a floating-point result instead of the integer quotient. */
static double ratio(int dividend, int divisor) {
    return (double)dividend / divisor;
}

int main(void) {
    int dividend = 0;
    int divisor = 0;

    if (scanf("%d %d", &dividend, &divisor) != 2 || divisor == 0) {
        return 1;
    }
    printf("%f\n", ratio(dividend, divisor));
    return 0;
}
