# SPDX-License-Identifier: MIT
import shutil
import sys
import subprocess as sp
from lot import A, B, REF, S, EXE, digest, environment, guard, verify

guard()
if digest(S / 'find/find') != digest(EXE):
    raise ValueError('binaire amont différent')
tests = ('arg-nan debug-missing-arg depth-unreadable-dir name-lbracket-literal name-slash '
         'newer operators-wrong-with-dash opt-numeric-arg printf_escapechars printf_inode '
         'refuse-noop user-group-max').split()
label = sys.argv[1] if len(sys.argv)>1 else 'upstream'
if not label.isalnum():
    raise ValueError(label)
dest = A / label
dest.mkdir()
names = ['tests/find/' + n + '.sh' for n in tests]
with (dest / 'suite.log').open('xb') as log:
    status = sp.run(['/usr/bin/make', '-j1', 'check-TESTS', 'TESTS=' + ' '.join(names)],
                    cwd=S, env=environment(), stdout=log, stderr=sp.STDOUT).returncode
for path in names:
    for ext in ('.log', '.trs'):
        src = (S / path).with_suffix(ext)
        if src.is_file():
            shutil.copyfile(src, dest / src.name)
if digest(S / 'find/find') != digest(EXE):
    raise ValueError('binaire amont remplacé')
# Rejouer le test de dates avec la même infrastructure GNU et la référence.
verify(REF, 'reference')
ref = B / ('suite-reference-' + label)
for d in ('tests','find','locate','xargs'):
    (ref / d).mkdir(parents=True)
for f in ('init.cfg','tests/init.sh','tests/find/newer.sh'):
    (ref / f).parent.mkdir(exist_ok=True)
    shutil.copyfile(S / f, ref / f)
(ref / 'find/find').symlink_to(REF)
env = dict(environment(), srcdir=str(ref), abs_top_builddir=str(ref), abs_top_srcdir=str(ref),
           fail='0', VERSION='4.11.0', built_programs='find')
with (dest / 'reference-newer.log').open('xb') as log:
    other = sp.run(['/bin/sh','tests/find/newer.sh'],cwd=ref,env=env,
                   stdout=log,stderr=sp.STDOUT).returncode
(dest / 'status.txt').write_text(f'make={status} reference-newer={other}\n')
raise SystemExit(status)
