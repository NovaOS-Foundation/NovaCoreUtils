#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Re-run the three OD-only fixes using their historical assertions and the common lab lock."""
import hashlib, json, os, runpy, shutil, subprocess as sp, sys, types
from pathlib import Path
if not __debug__:
    raise SystemExit("Assertions required")
work, trees = [Path(s).resolve(strict=True) for s in sys.argv[1:]]
os.umask(0o077)
sys.path[:0]=[str(work/"a/novaOS"/p) for p in ("tests/ethernet_v1","scripts","tests")]
from port_qemu import qualification
root=Path(__file__).resolve().parent/"od-io"
src=root/"livraison-od-0240"
manifest=json.loads((root/"sources.json").read_text())
for name,h in manifest["sha256"].items():
    assert hashlib.sha256((src/name).read_bytes()).hexdigest()==h
out=work/"io"
(out/"od-cargo/release").mkdir(parents=True)
shutil.copy2(work/"a-od-target/release/od",out/"od-cargo/release/od")
paths=types.ModuleType("paths")
paths.ROOT,paths.BUILD,paths.ARCHIVES,paths.HISTORICAL=root,out,None,None
sys.modules["paths"]=paths
locks=[]
def lock(action):
    report={}
    locks.append(report)
    return qualification(trees,report,action=action)
exclusive=types.ModuleType("exclusive")
exclusive.exclusive=lock
sys.modules["exclusive"]=exclusive
os.chdir(out)
os.environ["TMPDIR"]=str(work/"tmp")
failures=[]
try:
    for name in ("regressions-od","options-boundaries-od","read-faults-od","close-faults-od","io-checks"):
        script=src/(name+".py")
        sys.argv=[str(script),str(root)]
        try:
            if name=="io-checks":
                with lock(name):
                    sp.run(["cc","-dynamiclib","-O2",src/"io-fault.c","-o",out/"od-write-fault.dylib"],check=True)
                    runpy.run_path(str(script),run_name="__main__")
            else:
                runpy.run_path(str(script),run_name="__main__")
        except SystemExit as exc:
            if exc.code:
                failures.append(name)
finally:
    (out/"locks.json").write_text(json.dumps(locks,indent=2))
if failures:
    raise SystemExit(str(failures))
