#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Build only inside a prepared assembly. Requires the pinned offline Cargo cache."""
import argparse, os, shutil, subprocess as sp
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__)
p.add_argument("assembly",type=Path)
p.add_argument("profile",choices=("ordinary","od","cut"))
p.add_argument("target_dir",type=Path)
a=p.parse_args()
base=a.assembly.resolve(strict=True)
target=a.target_dir.resolve()
if target.exists() or shutil.disk_usage(target.parent).free<35*2**30:
    p.error("A fresh target and 35 GiB free are required")
rust=["rustup","run","stable"]
env=dict(os.environ,CARGO_TARGET_DIR=str(target),CARGO_NET_OFFLINE="true",CARGO_INCREMENTAL="0",
         RUSTC=sp.check_output(["rustup","which","--toolchain","stable","rustc"],text=True).strip())
for k in ("RUSTFLAGS","CARGO_ENCODED_RUSTFLAGS"):
    env.pop(k,None)
ordinary=a.profile=="ordinary"
cwd=base if ordinary else base/"components"/a.profile
linker=(str(base/"bridge/novaOS/user/novafs/service.ld") if ordinary
        else "../../novaOS/user/novafs/service.ld")
cargo=rust+["cargo","build","--offline","--release","--locked"]
if not ordinary:
    sp.run(cargo,cwd=cwd,env=env,check=True)
env["RUSTFLAGS"]=("-Crelocation-model=static -Cno-redzone=yes -Clink-arg=-zmax-page-size=4096 -Clink-arg=-T"
                  +linker+("" if ordinary else " -Cstrip=symbols"))
for isa in ("aarch64-unknown-none-softfloat","x86_64-unknown-none"):
    sp.run(cargo+["--target",isa],cwd=cwd,env=env,check=True)
