/*
 * hello_min.c — minimal benign sample for ReconWare demo
 *
 * Goal: produce the smallest possible Windows PE that prints a message.
 * Structurally similar to MalDeb's benign training subset:
 *   - Tiny (~3-10 KB)
 *   - Single section dominated by code
 *   - No digital signature
 *   - No installer / no compression
 *   - Minimal imports (just kernel32)
 *
 * Compile:
 *   x86_64-w64-mingw32-gcc -O2 -s -nostdlib -mconsole \
 *     -Wl,--subsystem,console -Wl,--entry=mainCRTStartup \
 *     hello_min.c -o hello_min.exe -lkernel32
 *
 * Or with stdlib (slightly bigger):
 *   x86_64-w64-mingw32-gcc -O2 -s hello_min.c -o hello_min.exe
 */
#include <windows.h>

int main(void) {
    const char msg[] = "Hello from ReconWare demo (benign sample)\n";
    DWORD written = 0;
    HANDLE h = GetStdHandle(STD_OUTPUT_HANDLE);
    WriteFile(h, msg, (DWORD)(sizeof(msg) - 1), &written, NULL);
    return 0;
}
