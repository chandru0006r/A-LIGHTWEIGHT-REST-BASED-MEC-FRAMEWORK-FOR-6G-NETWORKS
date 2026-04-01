#include <stdio.h>
#include <time.h>

/**
 * Minimal C Execution Service
 * Used to isolate Tctrl by providing Texec < 0.1ms.
 */
int main() {
    // Current time is printed but not strictly necessary for the framework's Tctrl calc.
    // The goal is just to start and exit as fast as possible.
    printf("ok:%ld\n", (long)time(NULL));
    return 0;
}
