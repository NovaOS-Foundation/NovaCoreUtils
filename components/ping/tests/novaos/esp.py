#!/usr/bin/env python3
# SPDX-License-Identifier: BSD-3-Clause
"""Exécuter depuis l'assemblage novaOS ARM64 après make ARCH=aarch64 build."""
import argparse
from pathlib import Path
import struct
import sys
import uuid
import zlib


def produire(out):
    base = Path.cwd()
    sys.path.insert(0, str(base/"scripts"))
    import esp_installation
    kernel = base/"target/aarch64-unknown-none-softfloat/release/novaos"
    # Le constructeur officiel réserve le relais BootID au profil réseau.
    # Pour le disque GPT autonome, utiliser le chemin Limine standard.
    esp = esp_installation.construire(kernel, 512)
    sectors = dict(struct.iter_unpack("<I512s", esp))
    # Ce noyau ordinaire sélectionne le terminal avec « cli ». Préserver la
    # taille du fichier FAT et remplacer uniquement sa configuration reconnue.
    prefix = (base/"boot/limine.conf").read_bytes()
    expected = prefix + b"    cmdline: systeme-gpt\n"
    if len(expected) > 512 or b"cmdline:" in prefix:
        raise ValueError("configuration Limine non reconnue")
    numbers = [key for key, data in sectors.items() if data == expected.ljust(512, b"\0")]
    if len(numbers) != 1:
        raise ValueError("secteur de configuration absent ou ambigu")
    config = (prefix + b"    cmdline: cli\n").ljust(len(expected), b"\n")
    sectors[numbers[0]] = config.ljust(512, b"\0")
    size = 64 * 2048
    first = 2048
    count = struct.unpack_from("<I", sectors[0], 32)[0]
    if count != 60*2048 or max(sectors) >= count or len(sectors)*516 != len(esp):
        raise ValueError("géométrie inattendue")
    tables = bytearray(128*128)
    guid = uuid.uuid4().bytes_le
    kind = uuid.UUID("c12a7328-f81f-11d2-ba4b-00a0c93ec93b").bytes_le
    struct.pack_into("<16s16sQQQ72s", tables, 0, kind, uuid.uuid4().bytes_le,
                     first, first+count-1, 0, "NovaOS".encode("utf-16le"))
    mbr = bytearray(512)
    struct.pack_into("<B3sB3sII", mbr, 446, 0, b"\x00\x02\x00", 0xee,
                     b"\xff"*3, 1, size-1)
    mbr[-2:] = b"\x55\xaa"
    with out.open("xb") as disk:
        disk.truncate(size*512)
        disk.write(mbr)
        for pos, alt, offset in ((1, size-1, 2), (size-1, 1, size-33)):
            head = bytearray(struct.pack("<8sIIIIQQQQ16sQIII", b"EFI PART", 65536,
                             92, 0, 0, pos, alt, 34, size-34, guid, offset, 128, 128,
                             zlib.crc32(tables)))
            struct.pack_into("<I", head, 16, zlib.crc32(head))
            disk.seek(pos*512)
            disk.write(head)
            disk.seek(offset*512)
            disk.write(tables)
        for number, data in sectors.items():
            disk.seek((first+number)*512)
            disk.write(data)
    image = out.read_bytes()
    if image.count(config) != 1:
        raise ValueError("sélection de la session CLI non vérifiée")
    for path in (kernel, base/"third_party/limine/BOOTAA64.EFI"):
        if image.count(path.read_bytes()) != 1:
            raise ValueError("fichier EFI ou ELF à contrôler")
    print(out, len(image), "octets, Limine, sélection cli et noyau vérifiés")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("sortie", type=Path)
    produire(cli.parse_args().sortie)
