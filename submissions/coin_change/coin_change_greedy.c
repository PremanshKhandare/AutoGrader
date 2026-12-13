#include <stdio.h>
#include <stdlib.h>

/* Bug: greedy (largest coin first) is not optimal for coins like 1 3 4. */
static int descending(const void *a, const void *b) {
    return (*(const int *)b > *(const int *)a) - (*(const int *)b < *(const int *)a);
}

static int greedy_coins(int *coins, int coin_count, int amount) {
    int used = 0;
    qsort(coins, (size_t)coin_count, sizeof *coins, descending);
    for (int i = 0; i < coin_count; i++) {
        used += amount / coins[i];
        amount %= coins[i];
    }
    return amount == 0 ? used : -1;
}

int main(void) {
    int coin_count = 0;
    int amount = 0;
    int coins[20];

    if (scanf("%d %d", &coin_count, &amount) != 2 || coin_count < 1 || coin_count > 20) {
        return 1;
    }
    for (int i = 0; i < coin_count; i++) {
        if (scanf("%d", &coins[i]) != 1) {
            return 1;
        }
    }
    printf("%d\n", greedy_coins(coins, coin_count, amount));
    return 0;
}
