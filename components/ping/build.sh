#!/bin/sh
# SPDX-License-Identifier: BSD-3-Clause
set -eu
umask 077
cd "$(dirname "$0")"
: "$B" "$1"
case "$B" in */OS-build/NovaCoreUtils/ping-iputils/?*) ;; *) exit 2;; esac
case "$1" in first|second|dev|tests) ;; *) exit 2;; esac
out="$B/$1"
export LC_ALL=C TMPDIR="$B/tmp" CLANG_MODULE_CACHE_PATH="$B/cache"
mkdir -p "$out" "$TMPDIR" "$CLANG_MODULE_CACHE_PATH"
clang -std=c17 -D_DARWIN_C_SOURCE -Wall -Wextra -Werror -O2 -arch arm64 -c src/darwin.c -o "$out/darwin.o"
compile() {
    rustc --edition 2021 --target aarch64-apple-darwin -D warnings -C opt-level=2 \
        -C codegen-units=1 -C overflow-checks=yes -C "link-arg=$out/darwin.o" \
        --remap-path-prefix="$PWD"=ping "$@"
}
if [ "$1" = tests ]; then
    compile --test src/main.rs -o "$out/unit"
    compile tests/replay.rs -o "$out/replay"
else
    compile -C panic=abort -C strip=symbols src/main.rs -o "$out/ping"
fi
