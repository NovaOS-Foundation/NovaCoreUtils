#!/usr/bin/env python3
# SPDX-License-Identifier: BSD-3-Clause
"""Vérification locale du transfert. Aucun démarrage ni accès à un périphérique."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import zlib


def exiger(ok, message):
    if not ok:
        raise ValueError(message)


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def verifier_esp(path):
    data = path.read_bytes()
    exiger(len(data) == 64 * 1024**2 and data[510:512] == b"\x55\xaa", "MBR")
    last = len(data) // 512 - 1
    copies = []
    for pos, alt in ((1, last), (last, 1)):
        hdr = bytearray(data[pos*512:pos*512+92])
        crc = struct.unpack_from("<I", hdr, 16)[0]
        struct.pack_into("<I", hdr, 16, 0)
        exiger(hdr[:8] == b"EFI PART" and zlib.crc32(hdr) == crc, "CRC GPT")
        exiger(struct.unpack_from("<QQ", hdr, 24) == (pos, alt), "positions GPT")
        start, count, stride, crc = struct.unpack_from("<QIII", hdr, 72)
        tab = data[start*512:start*512+count*stride]
        exiger((count, stride) == (128, 128) and zlib.crc32(tab) == crc, "table GPT")
        copies.append(tab)
    exiger(copies[0] == copies[1], "tables divergentes")
    start, end = struct.unpack_from("<QQ", copies[0], 32)
    exiger((start, end) == (2048, 2048+60*2048-1), "taille ESP")
    esp = data[start*512:(end+1)*512]
    exiger(esp[82:90] == b"FAT32   " and b"BOOTAA64EFI" in esp, "ESP")
    exiger(esp.count(b"    cmdline: cli\n") == 1, "profil cli absent ou ambigu")
    print("GPT primaire et secours, ESP, sélection cli vérifiés")


def verifier(d, image):
    report = json.loads(image.with_name(image.name + ".json").read_text())
    tool = d/"novafs"
    exiger(sha(tool) == report["outil_sha256"], "outil modifié")
    exiger(sha(image) == report["sha256"], "image modifiée")
    args = [str(report["blocs"]), str(report["secteur"]), report["fs"], report["lv"]]
    with image.open("rb") as stream:
        subprocess.run([tool, "verify", *args], stdin=stream, stdout=subprocess.PIPE, check=True)
    names = []
    for entry in report["fichiers"]:
        name = entry["nom"]
        exiger(name.startswith("/bin/") and Path(name).parent == Path("/bin"), "chemin")
        with image.open("rb") as stream:
            out = subprocess.run([tool, "salvage", *args, str(report["ancre"]), name],
                                 stdin=stream, capture_output=True, check=True).stdout
        exiger(len(out) == entry["octets"], name)
        exiger(hashlib.sha256(out).hexdigest() == entry["sha256"], name)
        exiger(out == (d/"elf"/Path(name).name).read_bytes(), name)
        names.append(name)
    return sorted(names)


def tester(d, ping):
    cat = d/"elf/cat"
    disk = d/"Transfert-NovaFS.img"
    exiger(verifier(d, disk) == ["/bin/cat", "/bin/prefixe-temoin", "/bin/temoin"], "lot")
    with tempfile.TemporaryDirectory(dir=d) as tmp:
        tmp = Path(tmp)
        def run(*args, refus=None):
            p = subprocess.run([sys.executable, "-B", d/"disque.py", *args],
                               capture_output=True, text=True)
            if refus is None:
                exiger(p.returncode == 0, p.stderr)
            else:
                exiger(p.returncode != 0 and refus in p.stderr, p.stderr)

        out = tmp/"essai.img"
        run(out, cat)
        exiger(verifier(d, out) == ["/bin/cat"], "relecture")
        run(out, cat, refus="déjà utilisé")
        exiger(verifier(d, out) == ["/bin/cat"], "écrasement")
        absent = tmp/"absent.img"
        run(absent, cat, cat, refus="en double")
        sample = tmp/"invalide"
        sample.write_bytes(bytes(64))
        run(absent, sample, refus="ELF64")
        data = bytearray(cat.read_bytes())
        struct.pack_into("<Q", data, 24, 0)
        sample.write_bytes(data)
        run(absent, sample, refus="hors code")
        if ping:
            run(absent, ping, refus="ELF64")
        exiger(not absent.exists() and not (tmp/"absent.img.json").exists(), "reste inattendu")
    print("NovaFS P9, 3 ELF comparés, création et refus vérifiés")
    if ping:
        print("Exécutable ping macOS refusé")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--ping-macos", type=Path)
    cli.add_argument("--esp", type=Path)
    args = cli.parse_args()
    if args.esp:
        verifier_esp(args.esp)
    tester(Path(__file__).resolve().parent, args.ping_macos)
