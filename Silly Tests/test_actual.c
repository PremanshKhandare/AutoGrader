#include <stdio.h>

int main() {
    int num1, num2, sum;

    // Prompt user for input
    printf("Enter two integers: ");
    scanf("%d %d", &num1, &num2);

    // Calculate sum
    sum = num1 + num2;

    // Display the result
    printf("Sum: %d + %d = %d\n", num1, num2, sum);

    return 0;
}
