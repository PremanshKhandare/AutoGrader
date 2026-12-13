#include <stdio.h>

/* Correct answers, but plain recursion without memoisation is exponential. */
static int coins[20];
static int coin_count;

static int fewest(int amount) {
    if (amount == 0) {
        return 0;
    }
    int best = -1;
    for (int i = 0; i < coin_count; i++) {
        if (coins[i] <= amount) {
            int rest = fewest(amount - coins[i]);
            if (rest >= 0 && (best < 0 || rest + 1 < best)) {
                best = rest + 1;
            }
        }
    }
    return best;
}

int main(void) {
    int amount = 0;

    if (scanf("%d %d", &coin_count, &amount) != 2 || coin_count < 1 || coin_count > 20) {
        return 1;
    }
    for (int i = 0; i < coin_count; i++) {
        if (scanf("%d", &coins[i]) != 1) {
            return 1;
        }
    }
    printf("%d\n", fewest(amount));
    return 0;
}
