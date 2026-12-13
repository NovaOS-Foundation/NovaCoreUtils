# SPDX-License-Identifier: BSD-3-Clause
"""Vérification indépendante des pièces, sans lancer ping ni importer le banc."""
import base64
import collections
import hashlib
import itertools
import json
from pathlib import Path
import re
import sys


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(block):
    return hashlib.sha256(block).hexdigest()


def strict(a, b):
    return all(a[k] == b[k] for k in ("stdout","stderr","status","signal","sent","timeout"))


def options(keys):
    return (len(keys) == 40 and
            set(keys) == set("h?4bRT6FN3aABcCdDefHiIlLmMnOpqQrsStUvVwW"))


def negatives():
    correct = {"stdout": b"rtt min/avg/max/mdev = 0.001/0.003/0.005/0.002 ms\n",
               "stderr": b"", "signal": None, "status": 0, "sent": [], "timeout": False}
    require(strict(correct,correct), "égalité")
    require(not options(Path("upstream/options").read_text().replace(":","")[1:]),"option")
    require(not strict(correct,dict(correct,status=1)),"code")
    require(not strict(correct,dict(correct,stdout=correct["stdout"][:-1])),"caractère")
    require(not strict(correct,dict(correct,stdout=correct["stdout"].replace(b".003",b".004"))),"statistique")
    require(not strict(correct,dict(correct,signal=2)),"signal")
    require(not strict(correct,dict(correct,stderr=b" ")),"diagnostic")


def verify(directory, executable, export):
    def read(name):
        return json.loads((directory/(name+".json")).read_bytes())
    db = {key:base64.b64decode(value,validate=True) for key,value in read("raw").items()}
    require(all(sha(v)==k for k,v in db.items()),"empreinte d'un flux")
    prof = read("profiles")
    require(sha(executable.read_bytes())==prof["binary"],"binaire")
    require(prof["uid"]==prof["euid"]!=0 and prof["linux"] is None,"profil")
    inv, cases, rows = read("inventory"), read("corpus"), read("results")
    labels = inv["options"]
    require(options(labels) and inv["getopt"]==Path("upstream/options").read_text(),"inventaire")
    require(len(rows)==len(cases)==len({r["id"] for r in rows}),"nombre")
    pairs={c["options"] for c in cases if c["family"]=="Paires"}
    require(pairs==set(map("".join,itertools.combinations(labels,2))),"paires")
    require({c["options"] for c in cases if c["id"].startswith("opt-")}==set(labels),"couverture")
    for k,item in labels.items():
        forms=[c["args"] for c in cases if c["options"]==k and c["id"].startswith("opt-")]
        require(["-"+k] in forms,k)
        if item["argument"]:
            require(any(len(f)==2 for f in forms) and any(len(f[0])>2 for f in forms),k)
    tally=collections.defaultdict(collections.Counter)
    stream=collections.Counter()
    signals=collections.Counter()
    network=collections.Counter()
    table=[]
    for c,r in zip(cases,rows):
        key=c["id"]
        require((r["id"],r["kind"],r["family"])==(key,c["kind"],c["family"]),key)
        require(r["linux"]==("not_run" if c["kind"]=="excluded" else "blocked"),key)
        a,b=r.get("candidate"),r.get("reference")
        kind=c["kind"]
        verdict="not_run"
        if a:
            for x in (a,b):
                if not x:continue
                require(x["reaped"] and not x["timeout"] and x["elapsed_ns"]>0,key)
                require((x["status"] is None)!=(x["signal"] is None),key)
                require(x["stdout"] in db and x["stderr"] in db,key)
            out,err=db[a["stdout"]],db[a["stderr"]]
            if b:
                verdict="identical" if strict(a,b) else "different"
                for field in ("status","signal","stdout","stderr","sent","timeout"):
                    require(r["equal"][field]==(a[field]==b[field]),key)
                    stream[field]+=int(a[field]==b[field])
                stream["comparisons"]+=1
                if kind=="engine":require(strict(a,b),key)
            else:
                verdict="incomparable"
            if kind in ("real","interrupt","snapshot"):
                network["planned"]+=1
                if a["status"]==c["expected"]:
                    match=re.search(rb"(\d+) packets transmitted, (\d+) received, 0% packet loss",out)
                    require(match and int(match[1])==int(match[2])>0,key)
                    require(re.search(rb"^PING (127\.0\.0\.1|::1) ",out,re.M),key)
                    require(b"wrong data byte" not in out and b"(BAD CHECKSUM!)" not in out,key)
                    network["passed"]+=1
                    network["replies"]+=int(match[2])
                    if kind!="real":require("SIGINT" in a["sent"],key)
                    if kind=="snapshot":require("SIGQUIT" in a["sent"] and b"1/1 packets" in err,key)
                    require(r["effect"],key)
                else:
                    require(a["status"]==2 and b"IPV6_DONTFRAG" in err and not r["effect"],key)
                    network["refused"]+=1
            if kind=="pipe":require(a["signal"]==13,key)
            if kind=="local":require(a["status"]==c["expected"] and err,key)
            if key in ("opt-104","opt-63","unknown-0","unknown-1"):
                prefix=b"ping: invalid option -- '-'\n" if key.startswith("unknown") else b""
                require(a["status"]==2 and out==b"" and err==prefix+Path("upstream/usage").read_bytes(),key)
            if key=="opt-86":
                require(a["status"]==0 and not err and out.startswith(b"ping from iputils 20250605\n"),key)
            signals[str(a["status"] if a["signal"] is None else -a["signal"])]+=1
        else: require(kind=="excluded",key)
        require(verdict==r["verdict"],key)
        for group in [r["family"],"Total"]:
            counts=tally[group]
            counts["planned"]+=1
            counts["executed"]+=int(a is not None)
            counts[verdict]+=1
            counts["linux_"+r["linux"]]+=1
        cause=r.get("reason","")
        if verdict=="different":
            cause="getopt Darwin" if kind=="getopt" else "ERANGE Darwin"
        if a and not r["effect"]:cause="IPV6_DONTFRAG denied"
        source={"engine":"ping/ping_common.c:747-1014","parser":"ping/ping.c:393-611",
                "getopt":"ping/ping.c:393","pipe":"iputils_common.c:35-71",
                "interrupt":"ping/ping_common.c:244-254","snapshot":"ping/ping_common.c:995-1014"}.get(
                    kind,"ping/ping.c, ping/ping6_common.c, ping/ping_common.c")
        table.append([key,c["family"],kind,json.dumps(c["args"],ensure_ascii=False),c.get("name","ping"),
                      json.dumps(c.get("env",{})),source,verdict,r["linux"],r.get("effect",""),cause,
                      *[(x.get(k) if x else "") for x in [a,b] for k in ["status","signal","stdout","stderr"]]])
    summary=dict(binary=prof["binary"],families=tally,fields=stream,network=network,statuses=signals,
                 options=len(labels),pairs=len(pairs),linux_pairs=0)
    print(json.dumps(summary,ensure_ascii=False,indent=2))
    if export:
        dst=Path("results")
        (dst/"summary.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2)+"\n")
        heading="id family kind argv argv0 environment source verdict linux effect cause status signal stdout stderr ref_status ref_signal ref_stdout ref_stderr".split()
        content="\n".join("\t".join("-" if x is None or x=="" else str(x) for x in row) for row in [heading]+table)
        (dst/"cases.tsv").write_text(content+"\n")
        data=[]
        for k,r in labels.items():
            copy={key:r[key] for key in ["argument","forms","function","source","lines","help_lines","manual_lines","test_lines","limits","alternatives","rejects"]}
            copy.update(option=k,cases=[c["id"] for c in cases if c["options"]==k])
            copy["scope"] = ("help" if k in "h?" else "version" if k=="V" else
                "refusal" if k in "FmN" else "partial" if k in "eMIT" else
                "offline" if k in "AbdfHlLrR" else "local")
            data.append(copy)
        (dst/"options.json").write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n")


if __name__=="__main__":
    negatives()
    verify(Path(sys.argv[1]), Path(sys.argv[2]), "--export" in sys.argv)
    print("Vérification des flux, des options et des témoins négatifs réussie.")
