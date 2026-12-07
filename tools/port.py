#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Reassemble a port in a new isolated directory. Never check out the original repository."""
import argparse, json, os, shutil, subprocess as sp, tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PRE = "4b648031698f6855ee6caa88458ef1f2d27b9ed5"
ENV = dict(os.environ, GIT_OPTIONAL_LOCKS="0", GIT_NO_LAZY_FETCH="1", GIT_NO_REPLACE_OBJECTS="1")


def git(repo, *cmd):
    return sp.check_output(["git", "-C", repo, *cmd], env=ENV)


def main():
    refs = json.loads((ROOT/"provenance/sources.json").read_text())
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source", type=Path)
    p.add_argument("branch", choices=sorted(set(refs)-{"main"}))
    p.add_argument("output", type=Path)
    a = p.parse_args()
    src, out = a.source.resolve(strict=True), a.output.resolve()
    if out.is_relative_to(src) or out.is_relative_to(ROOT) or shutil.disk_usage(out.parent).free < 35*2**30:
        p.error("Unsafe destination or insufficient space")
    ref = refs[a.branch]
    od = a.branch=="sources/od"
    rev = PRE if od else ref["original"]
    tip = ref["projection"]
    if git(src,"rev-parse",rev+"^{commit}").decode().strip()!=rev:
        p.error("Missing source revision")
    paths = git(src,"ls-tree","--name-only",rev).decode().splitlines()
    projected = git(ROOT,"ls-tree","--name-only",tip).decode().splitlines()
    selected = [k for k in paths if k in ("components","novaOS","novaFS","distribution")
                or (k in projected and k.startswith(("livraison-","qualification-","preuves-")))]
    out.mkdir(mode=0o700)
    with sp.Popen(["git","-C",src,"archive",rev,"--",*selected],stdout=sp.PIPE,env=ENV) as proc:
        with tarfile.open(fileobj=proc.stdout,mode="r|") as tar:
            tar.extractall(out,filter="data")
        if proc.wait():
            raise SystemExit("Incomplete assembly")
    rows = git(ROOT,"ls-tree","-rz",tip).split(b"\0")
    for row in filter(None,rows):
        spec, name = row.split(b"\t",1)
        name = os.fsdecode(name)
        if name=="LICENSE" or name.split("/")[0] not in selected:
            continue
        path = out/name
        if not path.is_file() or path.is_symlink() or not path.resolve().is_relative_to(out) or path.stat().st_nlink!=1:
            raise SystemExit("Missing or unsafe path "+name)
        data = git(ROOT,"cat-file","blob",spec.split()[2])
        if data!=path.read_bytes() and not (od and name in ("components/od/src/host.rs","components/od/src/platform.rs")):
            raise SystemExit("Unexpected change "+name)
        path.write_bytes(data)
    if a.branch=="lab/cut-main":
        # The archived lock omits nova-system. Only the disposable copy changes.
        lock = out/"components/cut/Cargo.lock"
        shutil.copyfile(ROOT/"provenance/Cargo.cut-main.lock", lock)
    print(rev,tip,out)


if __name__=="__main__":
    main()
