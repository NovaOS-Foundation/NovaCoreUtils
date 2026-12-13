// SPDX-License-Identifier: MIT
// Auxiliaire du banc. Un enregistrement par appel, sans interpréteur.
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <stdint.h>

static void field(FILE *log, const char *s) {
    size_t size = strlen(s);
    uint64_t n = size;
    if (fwrite(&n, sizeof n, 1, log) != 1 || fwrite(s, 1, size, log) != size)
        exit(125);
}
int main(int argc, char **argv) {
    if (argc < 2 || !getenv("CALLS")) return 125;
    if (getenv("PID_TRACE")) {
        FILE *trace = fopen(getenv("PID_TRACE"), "wx");
        if (!trace || fprintf(trace, "%ld", (long)getpid()) < 0 || fclose(trace)) return 125;
    }
    FILE *f = fopen(getenv("CALLS"), "ab");
    char *cwd = getcwd(NULL, 0);
    if (!f || !cwd) return 125;
    int code = strcmp(argv[1], "7") == 0 ? 7 : 0;
    if (strcmp(argv[1], "remove") == 0) {
        if (argc != 3 || (strcmp(argv[2], "../scratch/a") &&
                          strcmp(argv[2], "../scratch/sub/b")) ||
            unlink(argv[2])) code = 124;
    }
    uint64_t header[2] = {(uint64_t)argc, (uint64_t)code};
    if (fwrite(header, sizeof header, 1, f) != 1) return 125;
    field(f, cwd);
    free(cwd);
    for (int i = 0; i < argc; ++i) field(f, argv[i]);
    return fclose(f) ? 125 : code;
}
