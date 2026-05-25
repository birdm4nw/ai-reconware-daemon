/*
 * fileio.c — file I/O benign demo sample
 *
 * Reads a text file, counts lines/words/bytes (mini wc clone). Uses the
 * Win32 file API directly via stdio to keep imports varied vs other samples.
 *
 * Compile:
 *   x86_64-w64-mingw32-gcc -O2 -s fileio.c -o fileio.exe
 */
#include <stdio.h>
#include <stdlib.h>

int main(int argc, char **argv) {
    if (argc < 2) {
        printf("Usage: fileio <path>\n");
        return 1;
    }
    FILE *fp = fopen(argv[1], "rb");
    if (!fp) {
        perror("fopen");
        return 2;
    }

    unsigned long bytes = 0;
    unsigned long lines = 0;
    unsigned long words = 0;
    int in_word = 0;
    int c;
    while ((c = fgetc(fp)) != EOF) {
        bytes++;
        if (c == '\n') lines++;
        if (c == ' ' || c == '\t' || c == '\n' || c == '\r') {
            if (in_word) { words++; in_word = 0; }
        } else {
            in_word = 1;
        }
    }
    if (in_word) words++;
    fclose(fp);

    printf("%s: %lu lines, %lu words, %lu bytes\n",
           argv[1], lines, words, bytes);
    return 0;
}
