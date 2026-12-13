#include <stdio.h>
#include <stdlib.h>

#define MAX_COINS 20

/* Bottom-up DP: fewest[x] = fewest coins that make x exactly, or -1. O(k * amount). */
static int min_coins(const int *coins, int coin_count, int amount) {
    int *fewest = malloc((size_t)(amount + 1) * sizeof *fewest);
    if (fewest == NULL) {
        return -1;
    }
    fewest[0] = 0;                                   /* amount 0 needs no coins */
    for (int target = 1; target <= amount; target++) {
        fewest[target] = -1;                         /* -1 = not reachable (yet) */
        for (int coin = 0; coin < coin_count; coin++) {
            /* Use this coin last: the rest must be made optimally first. */
            int rest = target - coins[coin];
            if (rest >= 0 && fewest[rest] >= 0 && (fewest[target] < 0 || fewest[rest] + 1 < fewest[target])) {
                fewest[target] = fewest[rest] + 1;
            }
        }
    }
    int answer = fewest[amount];
    free(fewest);
    return answer;
}

int main(void) {
    int coin_count = 0;
    int amount = 0;
    int coins[MAX_COINS];

    if (scanf("%d %d", &coin_count, &amount) != 2 || coin_count < 1 || coin_count > MAX_COINS) {
        return 1;
    }
    /* Read the coin values (unlimited supply of each). */
    for (int index = 0; index < coin_count; index++) {
        if (scanf("%d", &coins[index]) != 1) {
            return 1;
        }
    }
    printf("%d\n", min_coins(coins, coin_count, amount));
    return 0;
}
