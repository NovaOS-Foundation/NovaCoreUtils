#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Darwin ARM64. Keep historical assertions, redirect scratch paths and identify the exact inputs."""
import argparse, hashlib, json, os, shutil, subprocess as sp, sys
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__)
for arg in ("source","work"):
    p.add_argument(arg,type=Path)
a=p.parse_args()
work=a.work.resolve(strict=True)
source=a.source.resolve(strict=True)
if not __debug__ or work.is_relative_to(source):
    raise SystemExit("Use an isolated build tree and enable assertions")
os.umask(0o077)
out=work/"host"
out.mkdir()
os.environ["TMPDIR"]=str(work/"tmp")
def show(rev,path):
    return sp.check_output(["git","--no-optional-locks","-C",source,"show",rev+":"+path])
def sha(data):
    return hashlib.sha256(data).hexdigest()
od=work/"a-od-target/release/od"
cut=work/"a-cut-target/release/cut"
pre="4b648031698f6855ee6caa88458ef1f2d27b9ed5"
initial="008d62b82d5d7c7ffb601bb15a0bdee09af1b6c1"
# Keep the historical oracle and comparison code verbatim. Replace only the
# directory setup and the final git metadata lookup (no worktree here).
original=show(pre,"livraison-od-0240/differential.py")
lines=original.decode().splitlines()
assert lines[1].startswith("from paths import ") and lines[77].startswith("report=")
lines[1]="BUILD=__import__('pathlib').Path(__file__).parent"
lines[3]="nova=pathlib.Path(sys.argv[1])"
lines[77]="report=dict(harness="+repr(sha(original))+",oracle_sha256=hashlib.sha256(oracle.read_bytes()).hexdigest(),binary_sha256=hashlib.sha256(nova.read_bytes()).hexdigest(),seed=seed,cases=len(cases),negative_seed=seed+1,observations=observed,failures=fail)"
script=out/"od.py"
script.write_text("\n".join(lines)+"\n")
rc=sp.run([sys.executable,"-B",script,od],cwd=out).returncode
base=out/"livraison-cut-0240"
for path in (base/"lab",base/"bin",out/"components/cut"):
    path.mkdir(parents=True)
(out/"components/cut/VERSION").write_bytes((work/"a/components/cut/VERSION").read_bytes())
shutil.copy2(cut,base/"bin/cut-darwin-arm64")
test=base/"lab/options.py"
test.write_bytes(show(initial,"livraison-cut-0240/lab/options.py"))
rc2=sp.run([sys.executable,"-B",test,"--novaOS","--large","--jsonl",out/"cut.jsonl.gz"],cwd=out).returncode
(out/"inputs.json").write_text(json.dumps(dict(od=sha(od.read_bytes()),cut=sha(cut.read_bytes()),
    od_test=sha(original),cut_test=sha(test.read_bytes()),od_status=rc,cut_status=rc2),indent=2))
raise SystemExit(rc or rc2)
