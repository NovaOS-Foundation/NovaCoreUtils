#!/bin/sh
# SPDX-License-Identifier: GPL-2.0-or-later
set -eu
umask 077
cd "$(dirname "$0")"
case "${1:-}" in */OS-build/NovaCoreUtils/ip-iproute2/*) ;; *) echo "OS-build/NovaCoreUtils/ip-iproute2/<lot>/<build>" >&2; exit 1;; esac
out=$1
[ "$(uname -ms)" = 'Darwin arm64' ]
test "$(df -k "$(/usr/bin/dirname "$out")" | awk 'END{print $4}')" -gt 32505856
mkdir "$out"
export LC_ALL=C TZ=UTC0 TMPDIR="$out" MACOSX_DEPLOYMENT_TARGET=13.0
export CLANG_MODULE_CACHE_PATH="$out/cache"
nice -n 15 clang -arch arm64 -std=c17 -D_DARWIN_C_SOURCE -O2 -Wall -Wextra -Werror -c src/darwin.c -o "$out/passive.o"
shift
nice -n 15 rustc --edition 2021 --target aarch64-apple-darwin --crate-name ip -Dwarnings \
  -C opt-level=2 -C codegen-units=1 -C overflow-checks=yes -C strip=symbols \
  --remap-path-prefix="$PWD=." -C link-arg="$out/passive.o" "$@" src/main.rs -o "$out/ip"
chmod 700 "$out/ip"
shasum -a 256 "$out/ip"
