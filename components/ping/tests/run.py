# SPDX-License-Identifier: BSD-3-Clause
"""Qualification séquentielle. Usage depuis components/ping, voir README."""
import base64
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import re
import signal
import subprocess as sp
import sys
import time
from corpus import corpus, inventory, V4, V6

B=Path(os.environ["B"]).resolve()
A=Path(os.environ["A"]).resolve()
assert "/OS-build/NovaCoreUtils/ping-iputils/" in str(B)
assert "/OS-archives/NovaCoreUtils/ping-iputils/" in str(A)
assert os.geteuid()!=0 and os.geteuid()==os.getuid()
dev=sys.argv[1:]==["dev"]
exe=B/("dev" if dev else "livraison")/"ping"
out=B/"trial" if dev else A/"qualification"
out.mkdir(exist_ok=True)
env=dict(LC_ALL="C",TZ="UTC0",PATH="/nonexistent")
blobs={}

def digest(data):
    return hashlib.sha256(data).hexdigest()

def store(data):
    ident=digest(data)
    blobs[ident]=base64.b64encode(data).decode()
    return ident

def save(name,data):
    (out/name).write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n")

def invoke(path,c):
    flags=c["kind"]
    args=[c.get("name","ping"),*c["args"]]
    extra={}
    write_fd=None
    if flags=="pipe":
        read_fd,write_fd=os.pipe()
        os.close(read_fd)
        extra[c["stream"]]=write_fd
    begin=time.monotonic_ns()
    stdout=extra.get("stdout",sp.PIPE)
    stderr=extra.get("stderr",sp.PIPE)
    timeout=False
    sent=[]
    with sp.Popen(args,executable=path,stdin=sp.DEVNULL,stdout=stdout,stderr=stderr,
                  cwd=out,env=env|c.get("env",{})) as p:
        if write_fd is not None: os.close(write_fd)
        try:
            if flags in ("interrupt","snapshot"):
                # Ne jamais envoyer de signal à un autre processus.
                time.sleep(.35)
                if flags=="snapshot" and p.poll() is None:
                    p.send_signal(signal.SIGQUIT)
                    sent.append("SIGQUIT")
                    time.sleep(.25)
                if p.poll() is None:
                    p.send_signal(signal.SIGINT)
                    sent.append("SIGINT")
            data,err=p.communicate(timeout=6)
        except sp.TimeoutExpired:
            timeout=True
            p.kill()
            data,err=p.communicate()
        code=p.returncode
        assert p.poll() is not None
    return dict(stdout=store(data or b""),stderr=store(err or b""),status=code if code>=0 else None,
                signal=-code if code<0 else None,timeout=timeout,elapsed_ns=time.monotonic_ns()-begin,
                sent=sent,reaped=True)

def raw(r,key):
    return base64.b64decode(blobs[r[key]])

def effect(c,r):
    if r["timeout"]:return False
    if "expected" in c and c["expected"]!=(r["status"] if r["signal"] is None else -r["signal"]):return False
    data=raw(r,"stdout")
    err=raw(r,"stderr")
    if c["kind"] in ("interrupt","snapshot","real"):
        target=V4 if V4 in c["args"] else V6
        prefix={"live-8":b"PATTERN: 0xab0c\n","live-9":b"PATTERN: 0x010203\n"}.get(c["id"],b"")
        if not data.startswith(prefix+f"PING {target} ({target}) ".encode()):return False
        counts=re.search(rb"(\d+) packets transmitted, (\d+) received, 0% packet loss, time (\d+)ms",data)
        if not counts:return False
        n=3 if c["id"] in ("live-0","live-1") else 2 if c["id"] in ("live-12","live-13","live-26","live-27") else 1
        if (int(counts[1]),int(counts[2]))!=(n,n):return False
        quiet=c["id"] in ("live-12","live-13")
        seqs=[int(x) for x in re.findall(rb"icmp_seq=(\d+)",data)]
        if seqs!=([] if quiet else list(range(1,n+1))):return False
        if (b"rtt min/avg/max/mdev =" in data)!=(c["id"] not in ("live-6","live-7")):return False
        if c["id"]=="live-10" and not (re.search(rb"\[\d+\.\d{6}\]",data) and b"\x07" in data):return False
        if c["id"]=="live-11" and not (b"ident=42" in data and b"AF_INET6" in err):return False
        if c["kind"]=="snapshot" and not (b"1/1 packets" in err and "SIGQUIT" in r["sent"]):return False
        if c["kind"]!="real" and "SIGINT" not in r["sent"]:return False
        if c["expected"]==1 and not 900_000_000<=r["elapsed_ns"]<=3_000_000_000:return False
    if c["kind"]=="getopt":
        if r["status"]!=2 or data or not err.endswith(Path("upstream/usage").read_bytes()):return False
    if c["kind"]=="local" and not err:return False
    return True

def compare(x,y):
    return {k:x[k]==y[k] for k in ("stdout","stderr","status","signal","sent","timeout")}

idx=inventory(B/"up")
cases=corpus(idx)
save("inventory.json",idx)
save("corpus.json",cases)
rows=[]
for c in cases:
    k=c["kind"]
    row=dict(id=c["id"],family=c["family"],kind=k,linux="blocked" if k!="excluded" else "not_run")
    if k=="excluded":
        row.update(verdict="not_run",reason=c["reason"])
    else:
        candidate=invoke(B/"tests/replay" if k=="engine" else exe,c)
        row.update(candidate=candidate,effect=effect(c,candidate))
        if k in ("parser","engine","getopt"):
            ref=invoke(B/"tests"/("oracle" if k=="engine" else "parser"),c)
            row.update(reference=ref,equal=compare(candidate,ref))
            if k=="getopt":row.update(reason="getopt Darwin")
            if ref["timeout"] or ref["status"]==77:row.update(verdict="blocked",reason="oracle")
            else:row["verdict"]="identical" if all(row["equal"].values()) and row["effect"] else "different"
        else:
            row.update(verdict="incomparable",reason="no Linux binary")
        if not row["effect"] or row["verdict"] in ("different","blocked"):
            print(c["id"],c["args"],row["verdict"],candidate["status"],candidate["signal"],
                  raw(candidate,"stdout")[:140],raw(candidate,"stderr")[:160],flush=True)
            if "reference" in row:
                print("REF",ref["status"],raw(ref,"stdout")[:140],raw(ref,"stderr")[:160],flush=True)
    rows.append(row)
save("results.json",rows)
save("raw.json",blobs)
save("profiles.json",dict(environment=env,stdin="devnull",terminal=False,uid=os.getuid(),euid=os.geteuid(),
     binary=digest(exe.read_bytes()),linux=None,
     instruments={p.name:digest(p.read_bytes()) for p in (B/"tests").iterdir() if p.is_file()}))
print("N",len(rows),"results",Counter(r["verdict"] for r in rows),"functional",Counter(r.get("effect") for r in rows))
for group in sorted(set(r["family"] for r in rows)):
    print(group,Counter(r["verdict"] for r in rows if r["family"]==group))
