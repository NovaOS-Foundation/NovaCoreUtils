# SPDX-License-Identifier: MIT
import contextlib
import concurrent.futures
import errno
import gzip
import json
import os
import pty
import resource
import signal
import shutil
import socket
import stat
import struct
import subprocess as sp
import sys
import time
import tty
from pathlib import Path
from corpus import cases, inventory
from lot import A, B, EXE, HERE, REF, digest, environment, guard, record, verify


def fixture(d):
    # L'arbre partagé reste en lecture seule pour les deux processus.
    for folder in ('t/sub', 't/null', 'sizes', 'wide', 'loop', 'denied', 'mount', 'deep'):
        (d / folder).mkdir(parents=True)
    for name in ['a', 'sub/b', 'space here', 'new\nline', 'q"uote', "a'b", '-x', 'éclair',
                 'a*', '[', 'tabs\tX', '界', '.hidden', 'slash\\end', 'exec', 'noaccess']:
        f = d / 't' / name
        f.write_bytes(b'abc\0' if name != 'sub/b' else b'')
        f.chmod({'noaccess': 0, 'exec': 0o755}.get(name, 0o644))
        t = 1610000000000000000 + (1 if name == 'a' else 2)
        os.utime(f, ns=(t - 86400000000000, t))
    raw = os.fsencode(d / 't') + b'/\xff'
    try:
        with open(raw, 'xb'):
            pass
        nontext = 'ok'
    except OSError as exc:
        if exc.errno not in (errno.EILSEQ, errno.EINVAL):
            raise
        nontext = exc.errno
    os.link(d / 't/a', d / 't/hard')
    os.mkfifo(d / 't/fifo')
    # Pas de connexion. sockaddr_un est court sur Darwin.
    with contextlib.chdir(d), socket.socket(socket.AF_UNIX) as sock:
        sock.bind('t/socket')
    for key, target in [('t/link','a'), ('t/dirlink','sub'), ('t/broken','missing'),
                        ('loop/back','.'), ('self','self'), ('mount/device','/dev/null')]:
        (d / key).symlink_to(target)
    (d / '-start').touch()
    (d / 'denied/data').touch()
    (d / 'denied').chmod(0)
    for n in (0,1,2,511,512,513,1023,1024,1025,2**20,2**30,2**32+1):
        with (d / 'sizes' / str(n)).open('xb') as f:
            f.truncate(n)
    deep = d / 'deep'
    for _ in range(72):
        deep /= 'd'
        deep.mkdir()
    for i in range(720):
        (d / 'wide' / (f'f{i:04}' + 'a'*184)).touch()
    times = {}
    for i in range(1, 4):
        path = d / ('file'+str(i))
        path.touch()
        st = path.stat()
        times[path.name] = {t:getattr(st, 'st_'+t+'time_ns') for t in 'acm'}
        time.sleep(.01)
    return dict(times=times, nontext=nontext, dev=(d / 'mount').stat().st_dev,
                target_dev=(d / 'mount/device').stat().st_dev,
                ino=(d / 't/a').stat().st_ino, uid=os.getuid(), gid=os.getgid())


def state(path):
    if not os.path.lexists(path):
        return None
    s = path.lstat()
    data = [s.st_mode, s.st_uid, s.st_gid, s.st_nlink]
    if stat.S_ISDIR(s.st_mode):
        data.append({p.name: state(p) for p in path.iterdir()})
    elif stat.S_ISREG(s.st_mode):
        data.append(path.read_bytes().hex())
    elif stat.S_ISLNK(s.st_mode):
        data.append(os.readlink(path))
    else:
        raise ValueError(path)
    return data


def prepare(base, row):
    scratch = base / 'scratch'
    if os.path.lexists(scratch):
        shutil.rmtree(scratch)
    for file in ('calls', 'out', 'list', 'stream', 'pid'):
        (base / file).unlink(missing_ok=True)
    if row.get('scratch'):
        (scratch / 'sub').mkdir(parents=True)
        for name in ['a', 'sub/b']:
            (scratch / name).write_bytes(b'abc')
            os.utime(scratch / name, (1600000000,)*2)
        if 'remove' not in row['args']:
            (scratch / 'broken').symlink_to('absent')
    if 'listing' in row:
        (base / 'list').write_bytes(row['listing'].encode())
    return {f: state(base / f) for f in ('scratch', 'out', 'list', 'calls')}


def calls(data):
    def take():
        nonlocal data
        n, = struct.unpack_from('<Q', data)
        data = data[8:]
        return n

    def field():
        nonlocal data
        n = take()
        if n > len(data):
            raise ValueError('appel tronqué')
        value = data[:n].hex()
        data = data[n:]
        return value

    result = []
    while data:
        count, code = take(), take()
        if code not in (0, 7):
            raise RuntimeError('auxiliaire en échec')
        result.append(dict(status=code, cwd=field(), argv=[field() for _ in range(count)]))
    return result


def drain(master):
    chunks = []
    while True:
        try:
            block = os.read(master, 8192)
        except OSError as error:
            if error.errno == errno.EIO:
                break
            raise
        if not block:
            break
        chunks.append(block)
    return b''.join(chunks)


def limit_output():
    # S'applique exclusivement au fils. Le tampon final de fclose est aussi soumis à la limite.
    signal.signal(signal.SIGXFSZ, signal.SIG_IGN)
    resource.setrlimit(resource.RLIMIT_FSIZE, (0, 0))


def launch(base, row, exe, args, env):
    mode = row.get('mode', 'pipe')
    with contextlib.ExitStack() as stack:
        stdout = sp.PIPE
        if mode == 'tty':
            master, slave = pty.openpty()
            stack.callback(os.close, master)
            pool = stack.enter_context(concurrent.futures.ThreadPoolExecutor(1))
            writer = stack.enter_context(os.fdopen(slave, 'wb'))
            tty.setraw(slave)
            reader = pool.submit(drain, master)
            stdout = writer
        elif mode == 'readonly':
            stdout = stack.enter_context((base / 'data/t/a').open('rb'))
        elif mode == 'file':
            stdout = stack.enter_context((base / 'stream').open('xb'))
        elif mode == 'broken':
            r, w = os.pipe()
            os.close(r)
            stdout = stack.enter_context(os.fdopen(w, 'wb'))
        kwargs = dict(input=os.fsencode(row.get('stdin', '')))
        if row.get('same'):
            kwargs = dict(stdin=stack.enter_context((base / 'list').open('rb')))
        if row.get('limit'):
            kwargs['preexec_fn'] = limit_output
        proc = sp.run(args, executable=exe, env=env, cwd=base / 'data', stdout=stdout,
                      stderr=sp.PIPE, timeout=15, **kwargs)
        out = proc.stdout or b''
        if mode == 'tty':
            writer.close()
            out = reader.result(timeout=5)
        if mode == 'file':
            out = (base / 'stream').read_bytes()
    log = base / 'calls'
    return dict(stdout=out.hex(), stderr=proc.stderr.hex(), status=proc.returncode,
                signal=max(-proc.returncode, 0), tree=state(base / 'scratch'),
                files=state(base / 'out'), calls=calls(log.read_bytes()) if log.exists() else [])


def run(base, dest, row, meta):
    name = row.get('name', 'find')
    repl = {'@HELPER@': str(base / 'child'), '@ABS@': str(base / 'data/t'),
            **{'@'+k.upper()+'@': str(meta[k]) for k in ('uid','gid','ino')}}
    args = [name, *(repl.get(a, a) for a in row['args'])]
    env = dict(PATH=str(base / 'safe'), LC_ALL=row.get('locale','C'), TZ='UTC0',
               CALLS=str(base / 'calls'), HOME=str(base / 'safe'), TMPDIR=str(base / 'safe'))
    if row.get('insecure'):
        env['PATH'] += ':.'
    if row.get('posix'):
        env['POSIXLY_CORRECT'] = '1'
    if '-delete' in args and (not row.get('scratch') or args[1] != '../scratch'):
        raise ValueError('suppression hors témoin')
    if any(a in args for a in ('-D','-atime','-ctime','-mtime','-mmin','-amin','-cmin','-daystart')):
        now = time.time()
        if now % 1 > .8:
            time.sleep(1.01 - now % 1)
    trace = '-D' in args and 'exec' in args and '-exec' in args
    if trace:
        env['PID_TRACE'] = str(base / 'pid')
    before = prepare(base, row)
    start = time.time_ns()
    lhs = launch(base, row, base / 'ref' / Path(name).name, args, env)
    pid1 = (base / 'pid').read_text() if trace else None
    if before != prepare(base, row):
        raise ValueError('état initial différent')
    rhs = launch(base, row, base / 'cand' / Path(name).name, args, env)
    stop = time.time_ns()
    delta = [k for k in lhs if lhs[k] != rhs[k]]
    verdict = 'diff' if delta else 'same'
    if ('-D' in args or set(args).intersection(('-atime','-ctime','-mtime','-amin','-cmin','-mmin'))) \
            and start // 10**9 != stop // 10**9:
        verdict = 'variable'
    pid2 = (base / 'pid').read_text() if trace else None
    if trace:
        # Deux oracles sémantiques distincts. Aucune réécriture des flux du verdict.
        for pid, observation in [(pid1, lhs), (pid2, rhs)]:
            if f'(PID={pid})'.encode() not in bytes.fromhex(observation['stderr']):
                raise ValueError('PID absent de la trace GNU')
        if pid1 != pid2 and delta == ['stderr']:
            verdict = 'variable'
    if row.get('timestamps'):
        x,y = row['timestamps']
        expected = b''.join((f+'\n').encode() for f in args[1:4]
                            if meta['times'][f][x] > meta['times']['file2'][y])
        if bytes.fromhex(lhs['stdout']) != expected:
            raise ValueError(('horodatage', row, expected, lhs))
    item = dict(**row, child_pids=[pid1, pid2], argv=args, env=env, cwd=str(base / 'data'), before=before, start=start,
                stop=stop, ref=lhs, candidate=rhs, delta=delta, verdict=verdict)
    dest.write(json.dumps(item, separators=(',', ':')) + '\n')
    if verdict != 'same':
        print(row['id'], verdict, delta, args[:9], flush=True)


def main():
    guard()
    verify(REF, 'reference')
    if EXE.samefile(REF) or digest(EXE) != json.loads((A / 'build.json').read_text())[str(EXE)]:
        raise RuntimeError('candidat')
    label = sys.argv[1]
    if not label.isascii() or not label.isalnum():
        raise ValueError(label)
    dest, base = A / label, B / label
    dest.mkdir()
    base.mkdir()
    for key, exe in [('ref', REF), ('cand', EXE)]:
        (base / key).mkdir()
        for name in ('find', 'gfind', 'alias'):
            (base / key / name).symlink_to(exe)
    for folder in ('data', 'safe'):
        (base / folder).mkdir()
    record(dest / 'child.log', '/usr/bin/clang', '-Wall', '-Wextra', '-Werror', HERE / 'child.c',
           '-o', base / 'child', env=environment())
    meta = fixture(base / 'data')
    meta.update(reference=digest(REF), candidate=digest(EXE), child=digest(base / 'child'))
    forms = inventory()
    plan = cases(forms)
    (dest / 'fixtures.json').write_text(json.dumps(meta))
    (dest / 'forms.json').write_text(json.dumps(forms, indent=2))
    (dest / 'plan.json').write_text(json.dumps(plan))
    with gzip.open(dest / 'raw.jsonl.gz', 'xt') as output:
        for i, row in enumerate(plan):
            if i % 20 == 0:
                guard()
            run(base, output, row, meta)
    # Témoin à deux exécutions du seul oracle. Hors des comptes du candidat.
    probe = next(r for r in plan if '-D exec' in r['forms'] and '-exec' in r['args'])
    control = []
    for _ in range(2):
        prepare(base, probe)
        argv = ['find', *[str(base / 'child') if x == '@HELPER@' else x for x in probe['args']]]
        env = dict(PATH=str(base / 'safe'), LC_ALL='C', TZ='UTC0', CALLS=str(base / 'calls'),
                   PID_TRACE=str(base / 'pid'), HOME=str(base / 'safe'), TMPDIR=str(base / 'safe'))
        reply = launch(base, probe, base / 'ref/find', argv, env)
        pid = (base / 'pid').read_text()
        control.append(dict(reply=reply, child=pid, argv=argv))
    (dest / 'gnu-vs-gnu.json').write_text(json.dumps(control, indent=2))
    print(len(plan), 'paires enregistrées', meta)


if __name__ == '__main__':
    main()
