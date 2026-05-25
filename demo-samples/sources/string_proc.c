/*
 * string_proc.c — string manipulation utility (benign demo sample)
 *
 * Reads a string from argv, applies a few transformations (uppercase,
 * reverse, count vowels), and prints results. Slightly different import
 * profile than hello_min.c — uses ctype + string helpers.
 *
 * Compile:
 *   x86_64-w64-mingw32-gcc -O2 -s string_proc.c -o string_proc.exe
 */
#include <stdio.h>
#include <string.h>
#include <ctype.h>

static void to_upper(char *s) {
    for (; *s; s++) *s = (char)toupper((unsigned char)*s);
}

static void reverse(char *s) {
    size_t n = strlen(s);
    for (size_t i = 0; i < n / 2; i++) {
        char t = s[i];
        s[i] = s[n - 1 - i];
        s[n - 1 - i] = t;
    }
}

static int count_vowels(const char *s) {
    int n = 0;
    for (; *s; s++) {
        char c = (char)tolower((unsigned char)*s);
        if (c == 'a' || c == 'e' || c == 'i' || c == 'o' || c == 'u') n++;
    }
    return n;
}

int main(int argc, char **argv) {
    if (argc < 2) {
        printf("Usage: string_proc <text>\n");
        return 1;
    }
    char buf[512];
    strncpy(buf, argv[1], sizeof(buf) - 1);
    buf[sizeof(buf) - 1] = '\0';

    printf("input:    \"%s\"\n", buf);
    printf("length:   %zu\n", strlen(buf));
    printf("vowels:   %d\n", count_vowels(buf));

    char upper[512]; strncpy(upper, buf, sizeof(upper)); upper[sizeof(upper)-1]='\0';
    to_upper(upper);
    printf("upper:    \"%s\"\n", upper);

    char rev[512]; strncpy(rev, buf, sizeof(rev)); rev[sizeof(rev)-1]='\0';
    reverse(rev);
    printf("reversed: \"%s\"\n", rev);
    return 0;
}
