# SPDX-License-Identifier: BSD-3-Clause
"""Exécuter sans le répertoire de compilation, sauf le fichier livré."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess as sp
import time

a = Path(os.environ["A"])
p = Path(os.environ["B"]) / "livraison/ping"
profile = json.loads((a/"qualification/profiles.json").read_text())
assert p.is_file() and not p.is_symlink() and (p.stat().st_mode & 0o6000) == 0
assert hashlib.sha256(p.read_bytes()).hexdigest() == profile["binary"]
assert os.geteuid() == os.getuid() != 0
out = a/"final"
out.mkdir()
for family, dest in [("4", "127.0.0.1"), ("6", "::1")]:
    cmd = [str(p), "-"+family, "-n", "-c", "3", dest]
    start = time.monotonic_ns()
    run = sp.run(cmd, stdin=sp.DEVNULL, capture_output=True, timeout=7, cwd=out,
                 env={"LC_ALL":"C", "TZ":"UTC0", "PATH":"/nonexistent"})
    elapsed = time.monotonic_ns() - start
    (out/(family+".stdout")).write_bytes(run.stdout)
    (out/(family+".stderr")).write_bytes(run.stderr)
    (out/(family+".json")).write_text(json.dumps(dict(command=cmd,elapsed_ns=elapsed,
        status=run.returncode,uid=os.geteuid(),sha256=profile["binary"]), indent=2)+"\n")
    print(family,run.returncode,elapsed)
    print(run.stdout.decode(),end="")
    assert run.returncode == 0 and not run.stderr
    assert b"3 packets transmitted, 3 received, 0% packet loss," in run.stdout
    assert re.findall(rb"icmp_seq=(\d+)", run.stdout)==[b"1",b"2",b"3"]
    assert re.search(rb"rtt min/avg/max/mdev = \d+\.\d{3}(/\d+\.\d{3}){3} ms\n$",run.stdout)
assert hashlib.sha256(p.read_bytes()).hexdigest()==profile["binary"]
