#include <stdio.h>

/* Reads `count` integers and returns their sum in 64 bits.
   The values are added as they are read, so no array (and no size limit) is needed. */
static long long sum_values(int count) {
    long long total = 0;

    for (int index = 0; index < count; index++) {
        int value = 0;
        if (scanf("%d", &value) != 1) {
            break;      /* fewer values than promised: sum what was read */
        }
        total += value;
    }
    return total;
}

int main(void) {
    int count = 0;

    /* First number: how many values follow. */
    if (scanf("%d", &count) != 1 || count < 1) {
        return 1;
    }
    printf("%lld\n", sum_values(count));
    return 0;
}
