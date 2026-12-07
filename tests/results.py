#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Collect bounded public measurements. Raw guest traces and paths stay private."""
import argparse, hashlib, json, statistics, subprocess as sp, tomllib
from pathlib import Path

def read(path):
    return json.loads(path.read_text())

def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()

def guard(path):
    data=read(path/"guard.json")
    assert data["liberation"]
    for arch in ("x86_64","aarch64"):
        state=data[arch]
        assert state["removed"] and not (path/(arch+".fd")).exists()
        assert state["original"]==state["final"]
        assert {x["sector"] for x in state["boots"] if x["ok"]}=={512,4096}
        for boot in state["boots"]:
            assert boot["before"]["bases"]==boot["after"]["bases"]==state["initial"]["bases"]
    return data

def ordinary(path):
    control=guard(path)
    result=[]
    for arch in ("x86_64","aarch64"):
        for boot in control[arch]["boots"]:
            if not boot["ok"]:
                continue
            label=f'{arch}-{boot["sector"]}-{boot["attempt"]}'
            row=read(path/(label+".json"))
            row["template"]=sha(path/f'{arch}-{boot["sector"]}.raw')
            row["kernel"]=sha(path/arch/"boot/novaos.elf")
            row["sum_success_ms"]=round(sum(t for s,t in row["ms"].items() if s.endswith(" #0")),3)
            assert len({s.split()[0] for s in row["ms"] if s.endswith(" #0")})==13
            result.append(row)
    return dict(control=control,profiles=result)

def signed(path):
    control=guard(path)
    profiles=[]
    for arch in ("x86_64","aarch64"):
        for boot in control[arch]["boots"]:
            if not boot["ok"]:
                continue
            run=path/f'run-{arch}-{boot["sector"]}-{boot["attempt"]}'
            row=read(run/"results.json")
            assert row["success"] and all(t["ok"] for t in row["tests"])
            row["trace"]=sha(run/"guest.serial")
            row["median_ms_including_reauth"]=round(statistics.median(t["ms"] for t in row["tests"]),3)
            profiles.append(row)
    return dict(control=control,profiles=profiles)

def main():
    if not __debug__:
        raise SystemExit("Assertions required")
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("work",type=Path)
    root=p.parse_args().work
    data=dict(ordinary=ordinary(root/"lab"),baseline=ordinary(root/"baseline"),od=signed(root/"od-lab"))
    for one,two in zip(data["ordinary"]["profiles"],data["baseline"]["profiles"],strict=True):
        assert (one["arch"],one["sector"],one["template"])==(two["arch"],two["sector"],two["template"])
    data["host"]=read(root/"host/inputs.json")
    report=read(next((root/"host").glob("od-tests-*/results.json")))
    data["host"]["od_differential"]={k:report[k] for k in ("cases","seed","negative_seed","oracle_sha256")}
    assert not report["failures"]
    data["versions"]={"rust":sp.check_output(["rustup","run","stable","rustc","-V"],text=True).strip()}
    for tool in ("qemu-system-x86_64","qemu-system-aarch64","god","gcut"):
        data["versions"][tool]=sp.check_output([tool,"--version"],text=True).splitlines()[0]
    print(json.dumps(data,indent=2,sort_keys=True))

if __name__=="__main__":
    main()
