/*
 * calc_simple.c — second benign sample for ReconWare demo
 *
 * A trivial calculator CLI. Slightly larger than hello_min.c to give
 * variety to the demo (different size/complexity profile).
 *
 * Compile:
 *   x86_64-w64-mingw32-gcc -O2 -s calc_simple.c -o calc_simple.exe
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

int main(int argc, char **argv) {
    if (argc != 4) {
        printf("Usage: calc_simple <num1> <op> <num2>\n");
        printf("  op: + - * /\n");
        return 1;
    }
    double a = atof(argv[1]);
    double b = atof(argv[3]);
    char op = argv[2][0];
    double r = 0;
    switch (op) {
        case '+': r = a + b; break;
        case '-': r = a - b; break;
        case '*': r = a * b; break;
        case '/':
            if (b == 0.0) { printf("Error: division by zero\n"); return 2; }
            r = a / b; break;
        default:
            printf("Unknown operator: %c\n", op); return 3;
    }
    printf("%.4f %c %.4f = %.4f\n", a, op, b, r);
    return 0;
}
