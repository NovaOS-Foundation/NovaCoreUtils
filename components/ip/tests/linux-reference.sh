#!/bin/sh
# SPDX-License-Identifier: GPL-2.0-or-later
# Only inside an already authorized, disposable Linux lab. No installation.
set -eu
[ "$(uname -s)" = Linux ] && [ "$(id -u)" -ne 0 ] || exit 2
umask 077
export LC_ALL=C TZ=UTC0
archive=$(realpath "$1")
dest=$(realpath -m "$2")
mkdir "$dest"
cd "$dest"
printf '%s  %s\n' 5c1789d290bba048a6135ed1ab81b0402dd0fb528d1f1421765c42b1fc3d6289 "$archive" | sha256sum -c -
tar -xJf "$archive"
cd iproute2-7.3.0
make -j1 config.mk >../configure.log 2>&1
make -j1 V=1 SUBDIRS="lib ip" TARGETS=ip >../build.log 2>&1
cp config.mk ../
{
  uname -srm
  gcc --version
  ldd --version
  id -u
  grep -E '^(Cap|Uid:|Gid:)' /proc/self/status
  sha256sum ip/ip
  file ip/ip
  ldd ip/ip
  if command -v pkg-config >/dev/null; then pkg-config --modversion libbpf || true; fi
  if [ -r /proc/modules ]; then cut -d' ' -f1 /proc/modules; fi
  for d in etc/iproute2 /etc/iproute2 /usr/share/iproute2; do
    if [ -d "$d" ]; then find "$d" -type f -exec sha256sum {} +; fi
  done
} >../profile.txt 2>&1
python3 - <<'PY'
import os,json,pathlib,subprocess
exe=pathlib.Path('ip/ip').absolute()
base=exe.parents[2]
# Fixed allowlist. Do not feed candidate-only refusal cases to Linux.
for i,words in enumerate(['','-V','-Version','--version','--Version','-h','-help','--help','help','-N','-f','-b','-l','--','-j link show','-j addr show','-4 route show','-6 route show','-j neigh show']):
    p=subprocess.run(['ip',*words.split()],executable=exe,cwd=base,capture_output=True,
                     input=b'',env={'LC_ALL':'C','TZ':'UTC0','PATH':'/nonexistent'},timeout=5)
    for k in ('stdout','stderr'):(base/f'{i}.{k}').write_bytes(getattr(p,k))
    (base/f'{i}.json').write_text(json.dumps(dict(command=words,returncode=p.returncode)))
PY
