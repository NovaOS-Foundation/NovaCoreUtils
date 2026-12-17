#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Préparer hors dépôt un assemblage vérifiable. Prepare a pinned out-of-tree assembly."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tarfile

HERE = Path(__file__).resolve().parents[1]
PIN = 'e13e51375bcefc0087fc3c4ce2d5f9cb3c6596d9'
COMMANDS = 'pwd ls cat head mkdir rm probe cp mv touch more wc tail rmdir'.split()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path, help='NovaOS local Git repository')
    parser.add_argument('output', type=Path, help='new private directory under OS-build/NovaCoreUtils')
    args = parser.parse_args()
    src, out = args.source.resolve(strict=True), args.output.resolve()
    if out.is_relative_to(src) or out.is_relative_to(HERE) or shutil.disk_usage(out.parent).free < 35 * 2**30:
        parser.error('Unsafe destination or insufficient space')
    env = dict(os.environ, GIT_NO_LAZY_FETCH='1', GIT_OPTIONAL_LOCKS='0', GIT_NO_REPLACE_OBJECTS='1')
    cmd = ['git', '-C', str(src), 'archive', PIN, 'novaOS', 'novaFS', 'components',
           'livraison-cut-0240', 'distribution']
    out.mkdir(mode=0o700)
    bridge = out / 'bridge'
    bridge.mkdir()
    with subprocess.Popen(cmd, env=env, stdout=subprocess.PIPE) as process:
        with tarfile.open(fileobj=process.stdout, mode='r|') as stream:
            stream.extractall(bridge, filter='data')
        if process.wait():
            raise SystemExit('Incomplete pinned export')
    inputs = json.loads((HERE / 'provenance/inputs.json').read_text())
    for name, expected in inputs.items():
        original = bridge / ('components/LICENSE' if name == 'LICENSE' else name)
        local = HERE / name
        for path in (original, local):
            if path.is_symlink() or hashlib.sha256(path.read_bytes()).hexdigest() != expected:
                raise SystemExit(f'Source mismatch: {name}')
        shutil.copyfile(local, original)
        if name.startswith('components/coreutils/'):
            (out / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(local, out / name)
    for name in ('Cargo.toml', 'Cargo.lock'):
        shutil.copyfile(HERE / name, out / name)
    exec_client(bridge)
    print(out)


def exec_client(bridge):
    """Remplacer le client EXEC figé par le portage R2. Replace the pinned EXEC client with the R2 port."""
    record = json.loads((HERE / 'provenance/exec-client.json').read_text())
    folder = bridge / 'components/exec-client'
    found = {p.relative_to(bridge).as_posix() for p in folder.rglob('*') if p.is_file() or p.is_symlink()}
    if found != record['bridge'].keys():
        raise SystemExit('Source mismatch: components/exec-client')
    for name, expected in record['bridge'].items():
        path = bridge / name
        if path.is_symlink() or hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            raise SystemExit(f'Source mismatch: {name}')
    for name, expected in record['local'].items():
        local, target = HERE / name, bridge / name
        if local.is_symlink() or hashlib.sha256(local.read_bytes()).hexdigest() != expected:
            raise SystemExit(f'Source mismatch: {name}')
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(local, target)


if __name__ == '__main__':
    main()
