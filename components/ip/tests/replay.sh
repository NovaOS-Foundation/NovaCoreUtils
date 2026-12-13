#!/bin/sh
# SPDX-License-Identifier: GPL-2.0-or-later
# Fresh OS-build and OS-archives lots only. Preserve evidence before cleanup.
set -eu
umask 077
cd "$(dirname "$0")/.."
case "$1" in /*/OS-build/NovaCoreUtils/ip-iproute2/*) ;; *) exit 2;; esac
case "$2" in /*/OS-archives/NovaCoreUtils/ip-iproute2/*) ;; *) exit 2;; esac
B=$1 A=$2 inputs=$3
test "$(basename "$B")" = "$(basename "$A")"
mkdir "$B" "$A"
export TMPDIR="$B" LC_ALL=C TZ=UTC0 PYTHONDONTWRITEBYTECODE=1
measure() {
  df -k "$B"
  du -sk "$B" "$A"
  test "$(df -k "$B" | awk 'END{print $4}')" -gt 32505856
}
measure
nice -n 15 python3 tests/provenance.py "$inputs" "$B/keys"
tar -xJf "$inputs/iproute2-7.3.0.tar.xz" -C "$B"
U="$B/iproute2-7.3.0"
nice -n 15 python3 tests/inventory.py "$U" "$B/upstream"
diff -qr upstream "$B/upstream"
measure
nice -n 15 python3 tests/oracle.py "$U" "$B/oracle"
nice -n 15 clang -Wall -Wextra -Werror tests/decoder.c -o "$B/decoder"
"$B/decoder"
./build.sh "$B/unit" --test
nice -n 15 "$B/unit/ip" --test-threads=1 --nocapture > "$A/rust.log"
nice -n 15 python3 tests/simulation.py "$B/model.json"
measure
./build.sh "$B/repro-1"
./build.sh "$B/repro-2"
cmp "$B/repro-1/ip" "$B/repro-2/ip"
mkdir "$B/livraison"
cp -p "$B/repro-1/ip" "$B/livraison/ip"
codesign --verify --strict "$B/livraison/ip"
otool -L "$B/livraison/ip"
measure
nice -n 15 python3 tests/verify.py "$B/livraison/ip" "$A/qualification" "$B/oracle/ip" "$A/rust.log" "$B/model.json"
nice -n 15 python3 tests/export.py "$A/qualification" "$B/model.json" "$A/results"
measure
nice -n 15 python3 tests/coverage.py "$U" "$A/results"
