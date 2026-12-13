# SPDX-License-Identifier: MIT
import hashlib
import json
import os
import shutil
import subprocess as sp
from pathlib import Path

HERE = Path(__file__).resolve().parent
LOCK = json.loads((HERE / 'inputs.json').read_text())
BASE = Path(os.environ.get('STUDIO', '/Users/thierry/SynologyDrive/Personnel/StudioProjects'))
LOT = os.environ['LOT']
if not LOT.isascii() or not LOT.isalnum():
    raise ValueError('LOT')
PART = Path('NovaCoreUtils/find-gnu') / LOT
B, A = (BASE / d / PART for d in ('OS-build', 'OS-archives'))
S = B / 'findutils-4.11.0'
REF = Path('/opt/homebrew/bin/gfind')
EXE = B / 'livraison/find'
os.umask(0o077)


def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def verify(path, field):
    if digest(path) != LOCK[field]:
        raise ValueError(f'SHA-256 incorrect {path}')


def guard():
    for path in (B, A):
        if path.resolve() != path or shutil.disk_usage(path.parents[2]).free < 34 << 30:
            raise RuntimeError(f'chemin ou réserve {path}')
    if os.path.lexists(BASE / 'OS-worktrees/.qualification-utilitaires-exclusive.lock'):
        raise RuntimeError('banc occupé')


def record(path, *args, **kw):
    with path.open('xb') as f:
        sp.run(args, stdout=f, stderr=sp.STDOUT, check=True, **kw)


def environment():
    return dict(PATH='/usr/bin:/bin:/usr/sbin:/sbin:/opt/homebrew/bin',
                HOME=str(B / 'home'), TMPDIR=str(B / 'tmp'), LC_ALL='C', TZ='UTC0',
                CLANG_MODULE_CACHE_PATH=str(B / 'cache'), MAKEFLAGS='-j1')
