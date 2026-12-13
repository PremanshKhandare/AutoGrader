#include <stdio.h>
int main(void) {
    long long n, v, total = 0;
    scanf("%lld", &n);
    while (n-- > 0 && scanf("%lld", &v) == 1)
        total += v;
    printf("%lld\n", total);
    return 0;
}
