#include <stdio.h>

/* Off by one: `i < n` stops before multiplying by n itself. */
static long long factorial(int n) {
    long long result = 1;
    for (int i = 1; i < n; i++) {
        result *= i;
    }
    return result;
}

int main(void) {
    int n = 0;

    if (scanf("%d", &n) != 1) {
        return 1;
    }
    printf("%lld\n", factorial(n));
    return 0;
}
