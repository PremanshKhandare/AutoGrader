#include <stdio.h>

/* Wrong operator: this is the add program handed in for the multiply problem. */
static long long combine(long long lhs, long long rhs) {
    return lhs + rhs;
}

int main(void) {
    long long lhs = 0;
    long long rhs = 0;

    if (scanf("%lld %lld", &lhs, &rhs) != 2) {
        return 1;
    }
    printf("%lld\n", combine(lhs, rhs));
    return 0;
}
