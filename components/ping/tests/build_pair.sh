#!/bin/sh
# SPDX-License-Identifier: BSD-3-Clause
# Deux répertoires neufs, aucune copie depuis un autre fournisseur.
set -eu
umask 077
: "$B" "$A"
test "$(id -u)" != 0
test ! -e "$B/first"
test ! -e "$B/second"
test ! -e "$B/livraison"
for d in first second; do
    df -k "$B"
    # Marge d'un Gio pour une compilation séquentielle sans Cargo.
    test "$(df -k "$B" | awk 'END {print $4}')" -ge 32505856
    nice -n 10 sh build.sh "$d"
    shasum -a 256 "$B/$d/ping"
    otool -l "$B/$d/ping" | grep -A2 'cmd LC_UUID'
    "$B/$d/ping" -V
done
cmp "$B/first/ping" "$B/second/ping"
mkdir "$B/livraison"
cp "$B/first/ping" "$B/livraison/ping"
chmod 700 "$B/livraison/ping"
p="$B/livraison/ping"
test "$(lipo -archs "$p")" = arm64
file "$p"
otool -L "$p"
codesign --verify --strict "$p"
if otool -L "$p" | tail -n +2 | grep -v '^[[:space:]]*/usr/lib/libSystem.B.dylib '; then exit 1; fi
if strings "$p" | grep -E '/Users/thierry/|/sbin/ping'; then exit 1; fi
ls -l "$p"
shasum -a 256 "$p"
df -k "$B"
du -sk "$B" "$A"
