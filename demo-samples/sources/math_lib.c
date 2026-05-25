/*
 * math_lib.c — pure-compute benign demo sample
 *
 * No printf, no string ops — just numerical work (prime sieve + integer
 * Fibonacci). Returns the result via exit code. Minimal imports, smallest
 * possible non-trivial binary.
 *
 * Compile:
 *   x86_64-w64-mingw32-gcc -O2 -s math_lib.c -o math_lib.exe
 */
#include <stdio.h>
#include <stdlib.h>

static unsigned long fib(unsigned n) {
    unsigned long a = 0, b = 1;
    for (unsigned i = 0; i < n; i++) {
        unsigned long t = a + b;
        a = b;
        b = t;
    }
    return a;
}

static int sieve_count(int limit) {
    if (limit < 2) return 0;
    char *p = (char *)calloc((size_t)limit + 1, 1);
    if (!p) return -1;
    int count = 0;
    for (int i = 2; i <= limit; i++) {
        if (!p[i]) {
            count++;
            for (long j = (long)i * i; j <= limit; j += i) p[j] = 1;
        }
    }
    free(p);
    return count;
}

int main(int argc, char **argv) {
    int n = (argc > 1) ? atoi(argv[1]) : 30;
    int prime_limit = (argc > 2) ? atoi(argv[2]) : 1000;

    unsigned long f = fib((unsigned)n);
    int primes = sieve_count(prime_limit);

    printf("fib(%d) = %lu\n", n, f);
    printf("primes up to %d = %d\n", prime_limit, primes);
    return 0;
}
