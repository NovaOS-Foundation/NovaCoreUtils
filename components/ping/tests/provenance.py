# SPDX-License-Identifier: BSD-3-Clause
"""Vérification hors ligne des objets Git et des deux signatures du lot."""
import hashlib
import json
import os
from pathlib import Path
import subprocess as sp
import tempfile


def git(kind, data):
    return hashlib.sha1(kind + b" %d\0" % len(data) + data).digest()


def tree(path):
    entries = []
    for f in path.iterdir():
        name = os.fsencode(f.name)
        key = name
        if f.is_symlink():
            mode, digest = b"120000", git(b"blob", os.fsencode(os.readlink(f)))
        elif f.is_dir():
            key += b"/"
            mode, digest = b"40000", tree(f)
        else:
            mode = b"100755" if f.stat().st_mode & 0o100 else b"100644"
            digest = git(b"blob", f.read_bytes())
        entries.append((key, mode + b" " + name + b"\0" + digest))
    return git(b"tree", b"".join(v for _, v in sorted(entries)))


def check(test, name):
    if not test:
        raise ValueError(name)
    print("OK", name, flush=True)


B = Path(os.environ["B"]).resolve()
source = B/"up"
ref = Path(os.environ["REF"]).resolve()
lock = json.loads(Path("inputs.json").read_text())
tag, annotated, commit = (json.loads((ref/(k+".json")).read_text())
                          for k in ("tag", "annotated", "commit"))
check(hashlib.sha256((ref/"upstream.tar.gz").read_bytes()).hexdigest() == lock["archive_sha256"],"archive")
check(tree(source).hex() == lock["tree"] == commit["tree"]["sha"], "tree "+lock["tree"])
check(tag["object"]["sha"] == annotated["sha"] == lock["tag"] and
      annotated["tag"] == lock["release"], "tag "+lock["release"])
check(annotated["object"]["sha"] == commit["sha"] == lock["commit"],"commit "+lock["commit"])
for name, digest in lock["inputs"].items():
    check(hashlib.sha256((source/name).read_bytes()).hexdigest()==digest,name)

with tempfile.TemporaryDirectory(dir=B) as temp:
    home = Path(temp)
    ring = home/"keys.gpg"
    sp.run(["gpg","--batch","--no-options","--homedir",home,"--dearmor","-o",ring,
            source/"Documentation/project-keys.gpg"],check=True)
    for kind, obj in (("tag",annotated),("commit",commit)):
        v = obj["verification"]
        message = v["payload"].encode()
        sig = v["signature"].encode()
        if kind == "tag":
            check(message.startswith(("object "+lock["commit"]+"\n").encode()),"target")
            check(git(b"tag",message+sig).hex()==lock["tag"],"tag object")
        else:
            check(message.startswith(("tree "+lock["tree"]+"\n").encode()),"commit tree")
            ids = [git(b"commit",message.replace(b"\n\n",b"\ngpgsig "+
                   s.replace(b"\n",b"\n ")+b"\n\n",1)).hex() for s in [sig,sig.rstrip(b"\n")]]
            check(lock["commit"] in ids,"commit object")
        (home/"sig").write_bytes(sig)
        (home/"msg").write_bytes(message)
        result = sp.run(["gpgv","--homedir",home,"--keyring",ring,"--status-fd","1",
                         home/"sig",home/"msg"],stdout=sp.PIPE,check=True)
        check(b"VALIDSIG "+lock["signature"].encode()+b" " in result.stdout,kind+" OpenPGP")
