# SPDX-License-Identifier: BSD-3-Clause
"""Extraits amont exécutés hors réseau. Aucun appel de socket, même sur erreur."""
import hashlib
import json
import os
from pathlib import Path
import subprocess

base = Path(os.environ["B"])
src = base / "up"
dest = base / "tests"
dest.mkdir(exist_ok=True)
lock = json.loads(Path("inputs.json").read_text())
for path, digest in lock["inputs"].items():
    assert hashlib.sha256((src/path).read_bytes()).hexdigest() == digest, path

def part(file, start, stop=None):
    text = (src/file).read_text()
    i = text.index(start)
    return text[i:text.index(stop, i) if stop else None] + "\n"

ping, common, header = "ping/ping.c", "ping/ping_common.c", "ping/ping.h"
pre = r"""
#include <sys/types.h>
#include <sys/socket.h>
#include <netdb.h>
#include <arpa/inet.h>
#include <netinet/ip.h>
#include <stdint.h>
#include <stdlib.h>
#include <limits.h>
#include <ctype.h>
#include <errno.h>
#include <string.h>
#include <math.h>
#include <unistd.h>
#include <locale.h>
#include <setjmp.h>
#include <stdarg.h>
#include "iputils_common.h"
#define PACKAGE_NAME "iputils"
#define getaddrinfo_flags AI_CANONNAME
#define PING6_NONCE_MEMORY 1
#define IPV6_FLOWINFO_FLOWLABEL 0xfffff
#define IP_PMTUDISC_DONT 0
#define IP_PMTUDISC_WANT 1
#define TOS_MAX 255
#ifndef IPOPT_TS_PRESPEC
#define IPOPT_TS_PRESPEC 3
#endif
static const char *program_invocation_short_name;
""" + (src/"git-version.h.meson").read_text().replace("@VCS_TAG@", lock["release"])
pre += part(header, "#ifndef SCOPE_DELIMITER", "static inline void set_signal")
pre += part(header, "static inline void acknowledge", "extern void usage")
pre += part("iputils_common.c", "void error(", "\n#endif")
pre += part("iputils_common.c", "int close_stream", "static unsigned int iputil_srand_fallback")
pre += part("iputils_common.c", "void print_config")
pre += part(common, "void usage(", "void limit_capabilities")
pre += part(common, "void fill(", "static void sigexit")
pre += part(common, "static inline void update_interval", "/*\n * pinger")
pre += part(common, "int gather_statistics(", "inline int is_ours")
pre += part("ping/node_info.c", "\nint niquery_option_help_handler(", "\nint niquery_option_handler(")
pre += """
static int niquery_option_handler(struct ping_ni *ni, const char *arg) {
    if (!strcmp(arg,"help") || !strcmp(arg,"unknown"))
        return niquery_option_help_handler(ni, !strcmp(arg,"help"), arg);
    return 0; /* autres formes sans exécution du module NI */
}
struct ping_rts *global_rts;
"""
pre += part(ping,"static double ping_strtod", "int\nmain(")
# Le main de test s'arrête à la fin de l'analyseur, avant toute ouverture réseau.
argv = part(ping, "int\nmain(", "/* Create sockets */")
argv = argv.replace("limit_capabilities(&rts);", "rts.uid=getuid(); program_invocation_short_name=argv[0];")
argv += "return 77;\n}\n"
for name, code in [("parser", argv), ("oracle", Path("tests/scenario.c").read_text())]:
    source = dest/(name+".c")
    source.write_text(pre + code)
    subprocess.run(["clang", "-arch", "arm64", "-std=gnu17", "-O1", "-I", src,
                    "-Wno-format", "-Wno-deprecated-declarations", source, "-o", dest/name], check=True)
