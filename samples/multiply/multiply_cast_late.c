#include <stdio.h>

/* Looks safe, but a * b is computed in int and overflows BEFORE it is widened. */
static long long product(int first, int second) {
    long long result = first * second;
    return result;
}

int main(void) {
    int first = 0;
    int second = 0;

    if (scanf("%d %d", &first, &second) != 2) {
        return 1;
    }
    printf("%lld\n", product(first, second));
    return 0;
}
