#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Audit projected commits, bytes and metadata against immutable source objects."""
import argparse
from functools import lru_cache
import hashlib
import json
import os
from pathlib import Path
import subprocess as sp

ROOT = Path(__file__).resolve().parents[1]
PRE = "4b648031698f6855ee6caa88458ef1f2d27b9ed5"
FROZEN = "33bfa7c67cc805b56ccb81619774ee54005b2fcb"
ENV = dict(os.environ, GIT_NO_REPLACE_OBJECTS="1", GIT_NO_LAZY_FETCH="1", GIT_OPTIONAL_LOCKS="0")


class Objects:
    def __init__(self, path):
        self.cmd = ["git", "-C", path]
        self.proc = sp.Popen(self.cmd+["cat-file","--batch"],env=ENV,stdin=sp.PIPE,stdout=sp.PIPE)

    def revisions(self, tip):
        return set(sp.check_output(self.cmd+["rev-list",tip],env=ENV,text=True).splitlines())

    @lru_cache(8192)
    def read(self, oid):
        p = self.proc
        p.stdin.write((oid+"\n").encode())
        p.stdin.flush()
        actual, kind, n = p.stdout.readline().split()
        data = p.stdout.read(int(n))
        assert p.stdout.read(1)==b"\n" and actual.decode()==oid
        assert hashlib.sha1(kind+b" "+n+b"\0"+data).hexdigest()==oid
        return data

    @lru_cache(8192)
    def tree(self, oid):
        raw = self.read(oid)
        entries = {}
        pos = 0
        while pos<len(raw):
            end = raw.index(b"\0",pos)
            mode, name = raw[pos:end].decode().split(" ",1)
            pos = end+21
            entries[name]=(mode,raw[end+1:pos].hex())
        return entries

    def get(self, oid, path):
        for name in path.split("/"):
            mode,oid=self.tree(oid)[name]
        return mode,oid

    def files(self, oid, prefix=""):
        for name,(mode,h) in self.tree(oid).items():
            if mode=="40000":
                yield from self.files(h,prefix+name+"/")
            else:
                yield prefix+name,mode,h

    def commit(self, oid):
        head,message=self.read(oid).split(b"\n\n",1)
        lines=head.splitlines()
        return (lines[0][5:].decode(),[x[7:].decode() for x in lines if x.startswith(b"parent ")],
                [x for x in lines if x.startswith((b"author ",b"committer ",b"encoding "))],message)

    def close(self):
        self.proc.stdin.close()
        assert self.proc.wait()==0


def check(source):
    if not __debug__:
        raise RuntimeError("Assertions required")
    src,dst=Objects(source),Objects(ROOT)
    count=files=0
    try:
        index=json.loads((ROOT/"provenance/sources.json").read_text())
        history=json.loads((ROOT/"provenance/history.json").read_text())
        assert index.keys()==history.keys()
        for name,ref in index.items():
            rows=history[name]
            assert src.revisions(ref["original"])==rows.keys()
            assert dst.revisions(ref["projection"])=={h for h,_ in rows.values() if h}
            if FROZEN in rows:
                assert name=="sources/od" and rows[FROZEN]==[None,"frozen"]
            for h,(projected,kind) in rows.items():
                if kind not in ("projected","host-only"):
                    assert kind in ("unchanged","outside","frozen","external-evidence-or-dependency")
                    continue
                before,parents,meta,message=src.commit(h)
                after,projected_parents,m2,message2=dst.commit(projected)
                assert h!=FROZEN and meta==m2 and message==message2
                if kind=="host-only":
                    assert name=="sources/od" and h.startswith(("4879391f","f822baba","c8957b28"))
                else:
                    assert set(projected_parents)<={rows[p][0] for p in parents}
                for path,mode,blob in dst.files(after):
                    assert mode in ("100644","100755")
                    base=before
                    if kind=="host-only" and path not in ("components/od/src/host.rs","components/od/src/platform.rs"):
                        base=src.commit(PRE)[0]
                    assert src.get(base,"components/LICENSE" if path=="LICENSE" else path)==(mode,blob)
                    assert dst.read(blob)==src.read(blob)
                    files+=1
                count+=1
        print(json.dumps(dict(branches=len(index),commits_per_branch=count,files_per_commit=files)))
    finally:
        src.close()
        dst.close()


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source",type=Path)
    check(parser.parse_args().source)
