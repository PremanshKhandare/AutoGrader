#include <stdio.h>

/* Returns n! for 0 <= n <= 20; 20! = 2432902008176640000 still fits an unsigned long long. */
static unsigned long long factorial(int number) {
    unsigned long long product = 1;   /* 0! = 1: the loop below runs zero times */

    for (int factor = 2; factor <= number; factor++) {
        product *= (unsigned long long)factor;
    }
    return product;
}

int main(void) {
    int number = 0;

    /* Read n and reject values outside the problem's range. */
    if (scanf("%d", &number) != 1 || number < 0 || number > 20) {
        return 1;
    }
    printf("%llu\n", factorial(number));
    return 0;
}
