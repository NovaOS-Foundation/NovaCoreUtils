# SPDX-License-Identifier: MIT
import argparse
import json
from pathlib import Path
import platform
import shutil
import subprocess as sp
import tarfile
from lot import A, B, EXE, HERE, LOCK, REF, S, digest, environment, guard, record, verify

parser = argparse.ArgumentParser()
parser.add_argument('--fetch', action='store_true')
args = parser.parse_args()
guard()
if platform.system() != 'Darwin' or platform.machine() != 'arm64':
    raise RuntimeError('Darwin ARM64 requis')
verify(REF, 'reference')
recipe = REF.parents[1] / 'opt/findutils/.brew/findutils.rb'
verify(recipe, 'recipe')
for directory in (A / 'inputs', B / 'tmp', B / 'home', B / 'gpg', B / 'logs', B / 'cache'):
    directory.mkdir(parents=True, exist_ok=True)
env = environment()
src = A / 'inputs' / LOCK['source'].split('/')[-1]
sig = src.with_suffix('.xz.sig')
keys = src.parent / 'gnu-keyring.gpg'
if args.fetch:
    for dest, url in [(src, LOCK['source']), (sig, LOCK['source'] + '.sig'), (keys, LOCK['keyring'])]:
        if dest.exists():
            raise FileExistsError(dest)
        sp.run(['/usr/bin/curl', '-q', '--proto', '=https', '--proto-redir', '=https',
                '-fsSL', '--max-time', '120', '-o', dest, url], check=True, env=env)
verify(src, 'archive')
verify(sig, 'signature')
record(A / 'signature.log', '/opt/homebrew/bin/gpgv', '--homedir', B / 'gpg',
       '--status-fd=1', '--keyring', keys, sig, src, env=env)
if '[GNUPG:] VALIDSIG ' + LOCK['signer'] + ' ' not in (A / 'signature.log').read_text():
    raise ValueError('signataire')
with tarfile.open(src) as f:
    S.mkdir()
    f.extractall(B, filter='data')
patch = HERE / 'find-version.patch'
shutil.copyfile(patch, src.parent / patch.name)
record(A / 'patch.log', '/usr/bin/patch', '-p1', '-F0', '-i', patch, cwd=S, env=env)
for name in ['COPYING', 'AUTHORS', 'NEWS', 'README']:
    shutil.copyfile(S / name, src.parent / name)
shutil.copyfile(recipe, src.parent / recipe.name)
for opt in ('NO_ANALYTICS', 'NO_AUTO_UPDATE', 'NO_INSTALL_FROM_API', 'NO_ENV_HINTS',
            'NO_BOOTSNAP', 'NO_INSTALL_CLEANUP', 'DEVELOPER'):
    env['HOMEBREW_' + opt] = '1'
env.update(HOMEBREW_CACHE=str(B / 'cache'), HOMEBREW_TEMP=str(B / 'tmp'),
           HOMEBREW_LOGS=str(B / 'logs'))
record(A / 'build.log', '/opt/homebrew/bin/brew', 'ruby', HERE / 'package.rb', cwd=S, env=env)
guard()
# Le produit est l'exécutable compilé par la formule, renommé dans le lot.
EXE.parent.mkdir()
(B / 'pkg/bin/gfind').rename(EXE)
for name in ['COPYING', 'AUTHORS', 'find/find.1']:
    shutil.copyfile(S / name, EXE.parent / Path(name).name)
shutil.copyfile(S / 'config.h', A / 'config.h')
shutil.copyfile(S / 'config.log', A / 'config.log')
record(A / 'links', '/usr/bin/otool', '-L', EXE, env=env)
record(A / 'symbols', '/usr/bin/nm', '-u', EXE, env=env)
record(A / 'arch', '/usr/bin/file', EXE, env=env)
if (EXE.is_symlink() or digest(EXE) != digest(S / 'find/find') or
        digest(EXE) == LOCK['reference'] or EXE.samefile(REF) or
        'arm64' not in (A / 'arch').read_text() or
        [s.strip().split()[0] for s in (A / 'links').read_text().splitlines()[1:]]
        != ['/usr/lib/libSystem.B.dylib']):
    raise ValueError('autonomie')
manifest = {str(p): digest(p) for p in (src, sig, keys, recipe, REF, EXE, S / 'find/find',
            S / 'config.h', patch, HERE / 'package.rb', HERE / 'build.py')}
(A / 'build.json').write_text(json.dumps(manifest, indent=2))
public = dict(program='find', package='GNU findutils 4.11.0', license='GPL-3.0-or-later',
              source=LOCK['source'], source_sha256=LOCK['archive'], sha256=digest(EXE),
              platform=platform.platform(), packager='NovaOS', patch_sha256=digest(patch),
              formula_sha256=LOCK['recipe'])
(EXE.parent / 'manifest.json').write_text(json.dumps(public, indent=2)+'\n')
print(digest(EXE), EXE)
