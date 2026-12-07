#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Build the existing laboratory loader without persistent Limine writes."""
import argparse, hashlib, os, subprocess, tarfile
from pathlib import Path

def build(root, work, archive):
    if hashlib.sha256(archive.read_bytes()).hexdigest() != '84e1e2789a0be980f791627da0e9b189b9ae95cf629acd1994992ba3dc275c5d':
        raise ValueError('Unexpected Limine 10.8.5 source')
    work.mkdir(mode=0o700)
    with tarfile.open(archive) as source:
        source.extractall(work, filter='data')
    src = work / 'limine-10.8.5'
    env = dict(os.environ, PATH='/opt/homebrew/opt/llvm/bin:/opt/homebrew/opt/gnu-sed/libexec/gnubin:' + os.environ['PATH'])
    rust = ['rustup', 'run', 'stable', 'rustc']
    sysroot = Path(subprocess.check_output(rust + ['--print','sysroot'], text=True).strip())
    env['LD_FOR_TARGET'] = str(sysroot / 'lib/rustlib/aarch64-apple-darwin/bin/gcc-ld/ld.lld')
    def run(*cmd, data=None):
        subprocess.run(cmd, input=data, check=True, cwd=src, env=env)
    patch = root / 'user/novaauth/service/limine_qemu/carte-complete.patch'
    run('patch','-F0','-p1',data=patch.read_bytes())
    patch = (root / 'boot/preparation-a8/limine.patch').read_bytes()
    run('patch','-F0','-p1',data=patch[patch.index(b'--- a/common/entry.s3.c'):])
    run('./configure','--enable-uefi-aarch64','--enable-uefi-x86-64')
    run('make','-j','2','limine-uefi-aarch64','limine-uefi-x86-64')
    run('sh', str(root / 'scripts/construire-relais-bootid.sh'), str(work / 'relay.efi'))

if __name__ == '__main__':
    p = argparse.ArgumentParser()
    for arg in ('novaos','work','archive'):
        p.add_argument(arg, type=Path)
    a = p.parse_args()
    build(a.novaos.resolve(), a.work.resolve(), a.archive.resolve())
