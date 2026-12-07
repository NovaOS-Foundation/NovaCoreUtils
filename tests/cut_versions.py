#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Check both historical releases and distinguish their help contracts."""
import gzip, hashlib, json, os, shutil, subprocess as sp, sys, tarfile
from pathlib import Path
if not __debug__:
    raise SystemExit("Assertions required")
repo,work=[Path(p).resolve(strict=True) for p in sys.argv[1:]]
original="008d62b82d5d7c7ffb601bb15a0bdee09af1b6c1"
tool=work/"host/livraison-cut-0240/lab/options.py"
target=work/"cut-initial"
target.mkdir()
with sp.Popen(["git","--no-optional-locks","-C",repo,"archive",original,"components"],stdout=sp.PIPE) as proc:
    with tarfile.open(fileobj=proc.stdout,mode="r|") as tar:
        tar.extractall(target,filter="data")
    assert proc.wait()==0
base=target/"livraison-cut-0240"
(base/"lab").mkdir(parents=True)
(base/"bin").mkdir()
shutil.copy2(tool,base/"lab/options.py")
sp.run(["rustup","run","stable","cargo","build","--offline","--release","--locked"],cwd=target/"components/cut",
       env=dict(os.environ,CARGO_TARGET_DIR=str(target/"target")),check=True)
shutil.copy2(target/"target/release/cut",base/"bin/cut-darwin-arm64")
sp.run([sys.executable,"-B",base/"lab/options.py","--novaOS","--large","--jsonl",target/"initial.jsonl.gz"],
       cwd=target,check=True)
# The original predicate looked for the literal word Syntaxe. The main
# revision specifies a new bilingual title, options block, example and man link.
count=0
for lang in ("fr","FR-ca","fr-Latn-FR","en-US","fr--CA","fr_CA.UTF-8"):
    fr=lang in ("fr","FR-ca","fr-Latn-FR")
    title="Extraire des octets, des caractères ou des champs." if fr else "Select bytes, characters or fields."
    options=(work/"a/components/cut"/("options.fr" if fr else "options.en")).read_text()
    example="Exemple" if fr else "Example"
    golden=f"cut — {title}\ncut OPTION... [FILE]...\n{options}\n{example}: cut -f1,3 donnees.tsv\nman cut\n".encode()
    for opt in ("--help","--he"):
        for side in ("a","b"):
            proc=sp.run([work/(side+"-cut-target/release/cut"),opt],capture_output=True,
                        env=dict(os.environ,LC_ALL="C",LANG=lang))
            assert (proc.returncode,proc.stdout,proc.stderr)==(0,golden,b""),(lang,opt,side)
            count+=1
print("Adapted CUT exact help checks",count)
