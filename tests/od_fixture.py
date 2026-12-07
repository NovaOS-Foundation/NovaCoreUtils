#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Offline fixture for the historical signed OD laboratory only."""
import hashlib, json, os, runpy, shutil, struct, subprocess as sp, sys
from pathlib import Path

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def prepare(root, work, history, key, openssl):
    if not __debug__:
        raise RuntimeError("Assertions required")
    os.umask(0o077)
    ref=json.loads((root/"novaOS/docs/validation/bail-elf-0240.json").read_text())
    witness=history/"temoin-installation-rdft0q53"
    public=sp.check_output([openssl,"pkey","-in",key,"-pubout","-outform","DER"])
    assert hashlib.sha256(public).hexdigest()=="08b2adf0c9455ae0aa2e1b1cd43f122e6ed1329849fef4878eb5524cee190b2c"
    assert public==(witness/"paquets/distribution.spki").read_bytes()
    (work/"distribution.spki").write_bytes(public)
    (work/"distribution.pub").write_bytes(public[-32:])
    build=runpy.run_path(str(root/"novaOS/user/novaauth/service/paquet_lab.py"))["build"]
    for arch,target,expected in [
        ("x86_64","x86_64-unknown-none","ee3214e604a818de2b5c1391a6957b6750e899b33a9ebcc8e667e2a9311933a5"),
        ("aarch64","aarch64-unknown-none-softfloat","2ed02b7c40d2b6aa270330de3a80b244098f46ca0afbb32d813bc2d5a7d259d6")]:
        iso=history/"bail-novaauth-n13nye5a/final"/("bail-"+arch+".iso")
        assert sha(iso)==ref["isos"][arch]["sha256"] and public[-32:] in iso.read_bytes()
        sp.run(["xorriso","-osirrox","on","-indev",iso,"-extract","/limine.conf",work/("conf-"+arch),
                "-extract","/boot/novaos.elf",work/("kernel-"+arch)],check=True)
        assert sha(work/("kernel-"+arch))==ref["isos"][arch]["composants"]["noyau"]["sha256"]
        elf=work.parent/"stable-a-od"/target/"release/od"
        assert sha(elf)==sha(work.parent/"stable-b-od"/target/"release/od")==expected
        manifest,payload=build(b"NovaODQualif0001",1,arch,[("od",elf)])
        mp=work/(arch+".manifest")
        sig=work/(arch+".signature")
        packet=work/(arch+".nxp")
        mp.write_bytes(manifest)
        sp.run([openssl,"pkeyutl","-sign","-rawin","-inkey",key,"-in",mp,"-out",sig],check=True)
        sp.run([openssl,"pkeyutl","-verify","-rawin","-pubin","-keyform","DER","-inkey",work/"distribution.spki",
                "-in",mp,"-sigfile",sig],check=True)
        packet.write_bytes(struct.pack("<I",len(manifest))+manifest+sig.read_bytes()+payload)
        for sector in (512,4096):
            source=witness/f"installation-{arch}-{sector}"
            copy=work/f"genesis-{arch}-{sector}"
            copy.mkdir()
            for name in ("identites.p9","autorite.raw"):
                shutil.copyfile(source/name,copy/name)
                assert sha(source/name)==sha(copy/name)
            sp.run([work.parent/"od-fixture/release/od-qualification-fixture",copy,str(sector),arch,
                    work/"distribution.pub",packet,witness/"paquets"/(arch+"-cat.nxp")],check=True)

if __name__=="__main__":
    prepare(*(Path(s).resolve(strict=True) for s in sys.argv[1:]))
