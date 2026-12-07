#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Pinned CLI/P9 integration lab. No host device, network, stock NVRAM writes or custom grants."""
import argparse
import hashlib
import json
import os
import shutil
import subprocess as sp
import sys
import tarfile
import time
from pathlib import Path
from uuid import UUID

if not __debug__:
    raise SystemExit("Assertions required")
p = argparse.ArgumentParser(description=__doc__)
for arg in ("nova", "loader", "work", "worktrees", "firmware"):
    p.add_argument(arg, type=Path)
p.add_argument("--fixtures", type=Path, help="reuse the same unmodified P9 templates for a reference campaign")
p.add_argument("--prepare", action="store_true")
p.add_argument("--interactive", action="store_true", help="allow retry of guest tests under the same lock")
p.add_argument("--od", type=Path, help="isolated pre-freeze laboratory root")
args = p.parse_args()
root, loader, out, trees, fw = [getattr(args, k).resolve(strict=True)
                               for k in ("nova", "loader", "work", "worktrees", "firmware")]
if not root.is_relative_to(out.parent) or not (trees.parent / "OS-build").resolve() in out.parents:
    raise SystemExit("Run in the isolated OS-build assembly")
sys.path[:0] = [str(root / s) for s in ("boot/preparation-a8", "tests/ethernet_v1", "tests", "scripts")]
from banque import records, comparer_bases, BASES
from developpement import verifier_journal
from port_qemu import qualification
import cli, session_cli, bloc_qemu

os.umask(0o077)
architectures = {"x86_64": "x86_64-unknown-none", "aarch64": "aarch64-unknown-none-softfloat"}
limine = ("LimineLastBootedEntry", UUID("513ee0d0-6e43-cb05-b272-f146a2fcb88a").bytes_le)
def digest(b):
    return hashlib.sha256(b).hexdigest()

def prepare(arch):
    from pyfatfs.PyFat import PyFat
    from pyfatfs.PyFatFS import PyFatFS
    stage = out / arch
    esp = stage / "boot/esp.bin"
    esp.parent.mkdir(parents=True)
    efi = stage / "EFI/BOOT"
    efi.mkdir(parents=True)
    bins = loader / "limine-10.8.5/bin"
    if arch == "aarch64":
        shutil.copyfile(loader/"relay.efi", efi/"BOOTAA64.EFI")
        shutil.copyfile(bins/"BOOTAA64.EFI", efi/"LIMINE.EFI")
    else:
        shutil.copyfile(bins/"BOOTX64.EFI", efi/"BOOTX64.EFI")
    with esp.open("xb") as f:
        f.truncate(8*1024**2)
    fat = PyFat()
    fat.mkfs(str(esp), fat_type=16, volume_id=1)
    fat.close()
    with PyFatFS(str(esp)) as fs:
        fs.makedirs("/EFI/BOOT")
        for path in efi.iterdir():
            fs.writebytes("/EFI/BOOT/"+path.name, path.read_bytes())
    shutil.copyfile(root/"target"/architectures[arch]/"release/novaos", stage/"boot/novaos.elf")
    (stage/"limine.conf").write_text("timeout: 0\neditor_enabled: no\nremember_last_entry: no\nserial: yes\n/NovaOS\n    protocol: limine\n    path: boot():/boot/novaos.elf\n    cmdline: cli-test\n    resolution: 800x600x32\n")
    if args.od:
        shutil.copyfile(out/("kernel-"+arch),stage/"boot/novaos.elf")
        shutil.copyfile(out/("conf-"+arch),stage/"limine.conf")
    sp.run(["xorriso","-as","mkisofs","-R","-J","-V","NOVAOS","-e","boot/esp.bin",
            "-no-emul-boot","-efi-boot-part","--efi-boot-image","--protective-msdos-label",
            "-o",out/(arch+".iso"),stage], check=True)
    if args.od:
        return
    for sector in (512,4096):
        image = out/f"{arch}-{sector}.raw"
        if args.fixtures:
            source=args.fixtures.resolve(strict=True)/image.name
            if not source.is_file() or source.is_symlink() or image.exists():
                raise ValueError("Unsafe or missing template")
            shutil.copyfile(source,image)
            assert digest(source.read_bytes())==digest(image.read_bytes())
        else:
            session_cli.fixture_p9(image,sector)
        cli.verify_image(image,sector)

def campaign(arch,log):
    arm=arch=="aarch64"
    source=fw/"edk2-arm-vars.fd" if arm else root/"docs/validation/diagnostic-uefi-5m/supports.tar.gz"
    code=fw/("edk2-aarch64-code.fd" if arm else "edk2-x86_64-secure-code.fd")
    hashes=lambda: [digest(x.read_bytes()) for x in (source,code)]
    original=hashes()
    if arm:
        raw=source.read_bytes()
    else:
        assert original[0]=="89a08e1980ebd69c2e55f8cc7aa6d6e123b1a8ce927f7dc6fbfc37f44daf3a8c"
        with tarfile.open(source) as archive:
            raw=archive.extractfile("inactif.fd").read()
        assert digest(raw)=="8c09b326b45951f539619b4d0f33e5e8fdbafa1cca9b173468f9df7e4a7725e0"
    initial=records(raw)
    if arm:
        assert not initial
    else:
        assert [v[1] for k,v in initial.items() if k[0]=="SecureBootEnable"]==[b"\0"]
    def verify(data):
        assert hashes()==original
        state=records(data)
        assert state.get(limine)==initial.get(limine)
        if arm:
            assert not any(k[0] in (*BASES,"CustomMode","SecureBootEnable","certdb","VendorKeysNv") for k in state)
            bases={n:"absent" for n in BASES}
        else:
            db,=[digest(v[1]) for k,v in initial.items() if k[0]=="db"]
            bases=comparer_bases(initial,state,db)
        special=verifier_journal(data,bases,limine)
        assert not arm or not special
        return dict(sha256=digest(data),bases=bases,exceptions=special)
    log.update(original=original,initial=verify(raw),boots=[])
    bank=out/(arch+".fd")
    with bank.open("xb") as f:
        f.write(raw)
    try:
        for sector in (512,4096):
            attempt=0
            while True:
                attempt+=1
                assert shutil.disk_usage(out).free>32*2**30
                event=dict(sector=sector,attempt=attempt,before=verify(bank.read_bytes()))
                log["boots"].append(event)
                try:
                    import importlib, guest
                    importlib.reload(guest)
                    if args.od:
                        import od_guest
                        importlib.reload(od_guest).run(arch,sector,code,bank,attempt,out,args.od.resolve())
                    else:
                        guest.run_guest(arch,sector,code,bank,attempt,out,root)
                    event["ok"]=True
                except Exception as exc:
                    event["ok"]=False
                    print(repr(exc)[-900:],flush=True)
                finally:
                    event["after"]=verify(bank.read_bytes())
                if event["ok"]:
                    break
                if not args.interactive or input("retry / stop? ")!="retry":
                    raise RuntimeError("Guest failed")
    finally:
        bank.unlink()
        assert hashes()==original
        log.update(removed=not bank.exists(),final=original)

if args.prepare:
    for arch in architectures:
        prepare(arch)
else:
    report={}
    with (out/"guard.json").open("x") as f:
        try:
            with qualification(trees,report,action="NovaCoreUtils P9"):
                for arch in architectures:
                    report[arch]={}
                    campaign(arch,report[arch])
        finally:
            json.dump(report,f,indent=2)
