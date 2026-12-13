#!/usr/bin/env python3
# SPDX-License-Identifier: BSD-3-Clause
"""Créer hors ligne un NOUVEAU disque NovaFS P9 de transfert pour NovaOS ARM64."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import struct
import subprocess
import tempfile


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def elf(path, maximum):
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.-]*", path.name):
        raise ValueError(f"{path.name!r} : utiliser un nom simple sans espace")
    meta = path.lstat()
    if not stat.S_ISREG(meta.st_mode) or not 64 <= meta.st_size <= maximum:
        raise ValueError(f"{path} : fichier ordinaire de taille adaptée requis")
    with path.open("rb") as stream:
        hdr = stream.read(64)
        if hdr[:7] != b"\x7fELF\x02\x01\x01" or struct.unpack_from("<HH", hdr, 16) != (2, 183):
            raise ValueError(f"{path} : ELF64 statique AArch64 attendu, pas un programme macOS")
        entry, offset = struct.unpack_from("<QQ", hdr, 24)
        stride, count = struct.unpack_from("<HH", hdr, 54)
        if stride != 56 or not count or offset + count * stride > meta.st_size:
            raise ValueError(f"{path} : table ELF incorrecte")
        stream.seek(offset)
        executable = False
        for _ in range(count):
            kind, flags, start, va, _, size, mem, _ = struct.unpack("<IIQQQQQQ", stream.read(56))
            if kind in (2, 3):
                raise ValueError(f"{path} : dépendance dynamique")
            if kind == 1:
                if size > mem or start + size > meta.st_size:
                    raise ValueError(f"{path} : segment invalide")
                executable |= bool(flags & 1 and va <= entry < va + size)
        if not executable:
            raise ValueError(f"{path} : entrée ELF hors code")
    return meta.st_size


def creer(args):
    tool = args.outil.resolve(strict=True)
    dest = args.sortie.absolute()
    receipt = dest.with_name(dest.name + ".json")
    if os.path.lexists(dest) or os.path.lexists(receipt):
        raise ValueError("nom déjà utilisé, choisir un nouveau fichier .img")
    if dest.suffix != ".img" or not dest.parent.is_dir():
        raise ValueError("fichier .img attendu dans un répertoire existant")
    capacity = args.mio * 1024**2
    geometry = [str(capacity // 4096), "512"]
    total, names = 0, set()
    for path in args.fichiers:
        if path.name.casefold() in names:
            raise ValueError("noms de fichiers en double")
        total += elf(path, capacity)
        names.add(path.name.casefold())
    if total >= capacity:
        raise ValueError("taille du lot supérieure à la capacité disponible")
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        tmp = Path(tmp)
        env = dict(os.environ, TMPDIR=str(tmp))
        def action(command, *extra, src=None, dst=None):
            # Les flux binaires sont des fichiers temporaires ordinaires.
            with (src or Path(os.devnull)).open("rb") as inp:
                def run(out):
                    p = subprocess.run([tool, command, *geometry, *extra], stdin=inp,
                                       stdout=out, stderr=subprocess.PIPE, env=env)
                    if p.returncode:
                        raise ValueError(f"{command} : {p.stderr.decode(errors='replace')[-600:]}")
                    return p.stderr if dst else p.stdout
                if dst:
                    with dst.open("xb") as out:
                        return run(out).decode()
                return run(subprocess.PIPE).decode()

        script, raw, disk = tmp/"commandes", tmp/"initial.img", tmp/"p9.img"
        files = []
        with script.open("x", encoding="ascii") as inp:
            print("mkdir /bin", file=inp)
            for path in args.fichiers:
                guest = "/bin/" + path.name
                print("create", guest, file=inp)
                h = hashlib.sha256()
                offset = 0
                with path.open("rb") as f:
                    while chunk := f.read(32768):
                        h.update(chunk)
                        print("write", guest, offset, chunk.hex(), file=inp)
                        offset += len(chunk)
                files.append(dict(nom=guest, octets=offset, sha256=h.hexdigest()))
            print("verify", file=inp)
        log = action("script", src=script, dst=raw)
        ids = re.search(r"^FS=([a-f0-9]{32}) LV=([a-f0-9]{32})$", log, re.M)
        if not ids:
            raise ValueError("identités NovaFS absentes")
        fs, lv = ids.groups()
        mig = action("migrate-content-p9", fs, lv, src=raw, dst=disk)
        if disk.stat().st_size != capacity or not json.loads(mig)["migration_verifiee"]:
            raise ValueError("migration vers P9 non vérifiée")
        action("verify", fs, lv, src=disk)
        slots = re.findall(r"^slot=([01]) génération=(\d+) ", action("inspect", src=disk), re.M)
        if len(slots) != 2 or {x for x, _ in slots} != {"0", "1"}:
            raise ValueError("ancres non vérifiables")
        slot, generation = max(slots, key=lambda x: int(x[1]))
        for i, f in enumerate(files):
            back = tmp/f"temoin-{i}"
            action("salvage", fs, lv, slot, f["nom"], src=disk, dst=back)
            if back.stat().st_size != f["octets"] or sha(back) != f["sha256"]:
                raise ValueError("divergence à la relecture " + f["nom"])
        report = dict(format="NovaFS P9", fs=fs, lv=lv, secteur=512, blocs=capacity//4096,
                      generation=int(generation), ancre=int(slot), fichiers=files,
                      sha256=sha(disk), outil_sha256=sha(tool))
        manifest = tmp/"recu.json"
        manifest.write_text(json.dumps(report, ensure_ascii=False, indent=2)+"\n")
        # La création par lien refuse tout écrasement, même si la destination vient d'apparaître.
        os.link(manifest, receipt)
        os.link(disk, dest)
    print(f"{dest} — {args.mio} Mio, {len(files)} ELF relus, SHA-256 {report['sha256']}")


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--outil", type=Path, default=Path(__file__).with_name("novafs"))
    parser.add_argument("--mio", type=int, default=32, choices=range(1,129), metavar="1..128")
    parser.add_argument("sortie", type=Path)
    parser.add_argument("fichiers", type=Path, nargs="+")
    try:
        creer(parser.parse_args())
    except (OSError, ValueError, KeyError, struct.error) as error:
        parser.exit(1, f"Transfert refusé : {error}\n")
