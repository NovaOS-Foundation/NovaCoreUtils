# SPDX-License-Identifier: BSD-3-Clause
"""Les cas d'analyse restent sans destination. Les échos portent sur deux littéraux."""
from pathlib import Path
import ast
import hashlib
import itertools
import json
import re

V4, V6 = "127.0.0.1", "::1"
VALUES = {
    "T": ["tsonly", "tsandaddr", "tsprespec", "other"],
    "F": ["0", "0xfffff", "1048576", "-1", "x", "0Xfe"],
    "N": ["help", "unknown"],
    "c": ["1","0","-1","+2","2.1"," 2","2 ","9223372036854775807","9223372036854775808",""],
    "e": ["42","0","65535","65536","-1","1.1"],
    "i": ["0.1","0","0.001","0.002","0.0029","-1","2147483.647","2147483.648","0,1","1s","nan","inf","1e-9999","0x1p-1","abc",""],
    "I": ["lo0","lo",V4,V6,"::1%lo0","::z","not-an-interface"],
    "l": ["1","0","3","4","65536","65537"],
    "m": ["42","0","4294967295","4294967296","-1"],
    "M": ["do","dont","want","probe","invalid"],
    "p": ["ab","ABC","0123456789abcdef"*2,"01"*17,"00xy",""],
    "Q": ["0","0xff","255","256","x","0xz","-1","0X10"],
    "s": ["56","0","-1","15","16","65467","65468","65507","65508","65527","65528","2147483647","2147483648"],
    "S": ["4096","0","1","2147483647","2147483648"],
    "t": ["64","0","255","256","-1"],
    "w": ["1","0","2147483647","2147483648","-1","0.1","0,1"],
    "W": ["1.1","0","0.000001","4294.967295","4294.967296","-1","1s","0,01","inf","nan",""]
}
def inventory(root):
    lock=json.loads(Path("inputs.json").read_text())
    for name,digest in lock["inputs"].items():
        assert hashlib.sha256((root/name).read_bytes()).hexdigest()==digest,name
    p=(root/"ping/ping.c").read_text()
    h=(root/"ping/ping.h").read_text()
    common=(root/"ping/ping_common.c").read_text()
    node=(root/"ping/node_info.c").read_text()
    manual=(root/"doc/ping.xml").read_text()
    tests=(root/"test/ping/meson.build").read_text()
    selector=next(line for line in p.splitlines() if "getopt(argc" in line)
    spec="".join(re.findall(r'"([^"]+)"',selector))
    assert spec==Path("upstream/options").read_text()
    opts=re.findall(r"([^:])(:?)",spec)
    assert len(opts)==len(set(k for k,_ in opts))==40
    assert {k for k,arg in opts if arg}==set(VALUES)
    for name,src,start,end in [("usage",common,"void usage(void)","exit(2);"),("node",node,"\nint niquery_option_help_handler","index ? exit")]:
        block=src.split(start)[-1].split(end)[0]
        assert "".join(ast.literal_eval(s) for s in re.findall(r'"[^"]*"',block))==Path("upstream/"+name).read_text()
    queries=[s+("=" if a=="1" else "") for s,a in re.findall(r'NIQUERY_OPTION\("([^"]+)",\s+([01])',node)]
    assert queries==Path("upstream/queries").read_text().splitlines()
    def where(text,pattern):
        return [i for i,line in enumerate(text.splitlines(),1) if re.search(pattern,line)]
    rows={}
    switch=p[p.index(selector):p.index("/* Create sockets */")]
    for k,arg in opts:
        key=re.escape(k)
        label=where(p,r"case '"+key+r"':")
        match=re.search(r"case '"+key+r"':(.*?)(?=\n\t\t(?:case |default:))",switch,re.S)
        body=match.group(1).strip() if match else "default: usage();"
        rows[k]=dict(argument=bool(arg),forms=["-"+k+"VALUE","-"+k+" VALUE"] if arg else ["-"+k],
            function="help/status 2" if k in "h?" else ("version" if k=="V" else "option"),
            source="ping/ping.c",lines=label or where(p,r"getopt\(argc"),
            help_lines=where(common,r'"  -'+key+r"\s"),
            manual_lines=where(manual,r"<option>-[a-zA-Z0-9]*"+key+r"(?=[A-Za-z0-9]*<|$)"),
            test_lines=where(tests,r"['\"]-"+key),body=body,
            limits=re.findall(r"strto(?:u)?l_or_err\(.*?\),\s*([^)]*)\)",body,re.S),
            alternatives=re.findall(r'strcmp\(optarg, "([^"]+)"',body),
            rejects=re.findall(r'error\(.*?_\("([^"]+)"\)',body,re.S))
    rules={}
    for path in ["ping/ping.c","ping/ping6_common.c","ping/ping_common.c","ping/node_info.c","iputils_common.c","ping/ping.h"]:
        lines=(root/path).read_text().splitlines()
        rules[path]=[dict(line=i+1,text="\n".join(lines[max(i-2,0):i+2])) for i,s in enumerate(lines)
            if re.search(r"\berror\(|\busage\(|#define\s+(?:IDENTIFIER_MAX|MAXPACKET|MIN_\w+|MAX_DUP_CHK)|^.*(?:argc >|strcmp\(optarg|rts->(?:opt_|deadline)|rts\.opt_)",s)]
    aliases=re.findall(r"argv\[0\]\[strlen\(argv\[0\]\) - 1\] == '(.)'",p)
    assert aliases==["4","6"]
    return dict(getopt=spec,options=rows,invocation_suffix=aliases,queries=queries,rules=rules,
                combinations=["".join(pair) for pair in itertools.combinations(rows,2)],
                macros=[s for s in h.splitlines() if re.match(r"#define\s+(?:MAX|MIN|IDENTIFIER_)",s)])

def family(k):
    for group,chars in [("Adresses","46IHn"),("Délais","cAilwW"),("Messages","espO"),
                        ("Présentation","3aDqUv"),("Système","bBCRTFNdfLmMQrSt")]:
        if k in chars:return group
    return "Invocation"

def corpus(index):
    rows=[]
    def add(key,fam,args,kind="parser",options="",**kwargs):
        rows.append(dict(id=key,family=fam,args=args,kind=kind,options=options,**kwargs))
    add("no-destination","Invocation",[])
    for k,row in index["options"].items():
        key="opt-"+str(ord(k))
        if row["argument"]:
            add(key+"-missing",family(k),["-"+k],"getopt",k)
            for i,val in enumerate(VALUES[k]):
                add(key+"-"+str(i),family(k),["-"+k,val],"parser",k)
            add(key+"-joined",family(k),["-"+k+VALUES[k][0]],"parser",k)
        else:
            add(key,family(k),["-"+k],"parser",k)
    for pair in index["combinations"]:
        # Évaluer la première décision du parseur. Aucun envoi, aucun hôte.
        args=["-"+k+("name" if k=="N" else VALUES[k][0] if k in VALUES else "") for k in pair]
        add("pair-"+"-".join(str(ord(k)) for k in pair),"Paires",args,"parser",pair)
    for i,query in enumerate(index["queries"]):
        if query=="help":continue
        value={"subject-ipv4=":V4,"subject-ipv6=":V6,"subject-name=":"localhost","subject-fqdn=":"localhost."}.get(query,"")
        add("ni-"+str(i),"Système",["-N",query+value],"local","N",expected=2)
    for i,args in enumerate([["-46"],["-64"],["-44"],["-66"],["-RTtsonly"],["-Ttsonly","-R"],
            ["-nHn"],["-HnH"],["-nnqvD3"],["-p1","-q","-p2"],["-qpff"],
            ["-c2","-c1"],["-c2","-c0"],["-t1","-t255"],["-Mdo","-Mdont"],
            ["-i0.002","-l3"],["-Ilo0","-I::1"],["-V","-h"],["-h","-V"],["--"]]):
        add("combo-"+str(i),"Invocation",args)
    for i,name in enumerate(["ping4","ping6","other4","other6","/bin/ping"]):
        add("alias-"+str(i),"Invocation",["-4" if name.endswith("6") else "-6"],name=name)
    for i,flag in enumerate(["--help","--version","-j","-:"]):
        add("unknown-"+str(i),"Invocation",[flag],"getopt")
    for i,env in enumerate([{"IPUTILS_PING_PTR_LOOKUP":"0"},{"IPUTILS_PING_PTR_LOOKUP":"1"},{"LC_ALL":"C.UTF-8"},{"POSIXLY_CORRECT":"1"}]):
        add("env-"+str(i),"Invocation",["-n"],env=env)
    for i,args in enumerate([["-4",V6],["-6",V4],["-6",V6,V6],["-4","-R",V4,V4],
             ["-I","nonexisting",V4],["-I","lo",V6],["-6","-I",V4,V6],["-4","-I",V6,V4],
             ["-6","::1%not-an-interface"],["-R","-s65468",V4],["-s65508",V4],["-s65528",V6],
             ["-4","-Mwant",V4],["-6","-Mprobe",V6],["-F1",V6],["-m42",V4],
             ["-Nname",V6],["-ve0",V4],[V4,V4],["-6","-Ttsonly",V6],["-4","-F1",V4],
             ["-Nipv4","-Nipv6",V6],["-I","lo0","-I::1%lo0",V4]]):
        add("refusal-"+str(i),"Adresses" if i<9 else "Système",["-c1","-W1",*args],"local",
            expected=1 if 9<=i<=11 else 2)
    for i,args in enumerate([["-4","-n","-c","3",V4],["-6","-n","-c","3",V6],
             ["-4nc1","--",V4],["-6nc1","--",V6],[V4,"-n","-c1"],[V6,"-n","-c1"],
             ["-4n","-c1","-s0",V4],["-6n","-c1","-s15",V6],
             ["-4n","-c1","-pabc","-s17",V4],["-6n","-c1","-p010203","-s16",V6],
             ["-4nD3a","-c1",V4],["-6nUv","-e42","-c1",V6],
             ["-4nqO","-c2","-i0.25",V4],["-6nq","-c2","-i0.25",V6],
             ["-4n","-I",V4,"-c1",V4],["-6n","-I",V6,"-c1",V6],
             ["-4n","-Ilo0","-c1",V4],["-6n","-Ilo0","-c1",V6],
             ["-4nBC","-c1",V4],["-6nBC","-c1",V6],
             ["-4n","-t64","-S16384","-Q0x10","-Mdo","-c1",V4],
             ["-6n","-t64","-S16384","-Q16","-Mdont","-c1",V6],
             ["-4n","-c1","-w1","-W1.1",V4],["-6n","-c1","-w1","-W1.1",V6],
             ["-n","-c1",V4],["-n","-c1",V6],
             ["-4n","-c1","-c2","-i0.25",V4],["-6n","-c2","-i0.25","-W0.5",V6],
             ["-4n","-c3","-w1","-i2",V4],["-6n","-c3","-w1","-i2",V6],
             ["-4n","-c1","-W0",V4],["-6n","-c1","-W0",V6]]):
        add("live-"+str(i),["Adresses","Invocation","Messages","Présentation","Délais"][0 if i in (0,1) or 14<=i<=21 else 1 if 2<=i<=5 else 2 if 6<=i<=9 else 3 if 10<=i<=13 else 4],
            args,"real",expected=1 if i in (28,29) else 0,name=("ping4" if i==24 else "ping6" if i==25 else "ping"))
    for i,flag in enumerate(["-t64","-S16384","-Q16","-Mdont","-Mdo"]):
        add("isolate-v6-"+str(i),"Système",["-6n",flag,"-c1","-W1",V6],"real",expected=0)
    for dest in [V4,V6]:
        for op in ["interrupt","snapshot"]:
            add(op+("-4" if dest==V4 else "-6"),"Fin",["-n","-c3","-i1",dest],op,expected=0)
    for stream,flag in [("stdout","-V"),("stderr","-h")]:
        add("pipe-"+stream,"Fin",[flag],"pipe",stream=stream,expected=-13)
    for t in (0,1,7,999,1000,1004,1005,9989,9994,9995,10000,10049,10050,99949,99950,100000,100499,100500,1000000,2000000000):
        for flag in ["x","3"]:
            add("round-"+flag+"-"+str(t),"Présentation",[flag,"56","0","1","S0",f"R1,{t},64"],"engine")
    cases=[
        ("total","x",56,0,1,"S0"),("partial","x",56,0,3,"S0 R1,15,64 S1000500 S2000000 R3,42,64"),
        ("deadline","x",56,1,2,"S0 R1,40,64 S500000"),
        ("early","x",56,0,5,"S0 R1,12,64"),("empty","x",56,0,5,""),
        ("dup","x",56,0,2,"S0 R1,50,64 R1,55,64 S1000000 R2,60,64"),
        ("order","x",56,0,2,"S0 S1000000 R2,1,64 R1,1000200,64"),
        ("error","x",56,0,1,"S0 E1"),("corrupt","x",56,0,1,"S0 B1,8,64"),
        ("short","x",56,0,1,"S0 R1,42,32"),("tiny","x",0,0,1,"S0 R1,0,8"),
        ("quiet","q",56,0,1,"S0 R1,19,64"),("verbose","v",56,0,1,"S0 R1,21,64"),
        ("status","x",56,0,2,"S0 R1,21,64 Q S1000000 Q R2,24,64"),
        ("large","3",56,0,2,"S0 R1,2000000000,64 S1000000 R2,1999999999,64"),
        ("adaptive","A",56,0,2,"S0 R1,8,64 S2000 R2,12,64"),
        ("flood","f",56,0,2,"S0 R1,12,64 S2000 R2,9,64")]
    for key,flags,size,deadline,count,actions in cases:
        add("event-"+key,"Messages" if key in ("dup","order","short","tiny","error","corrupt") else "Délais",
            [flags,str(size),str(deadline),str(count),*actions.split()],"engine")
    for key,why in {"broadcast":"diffusion","raw":"socket brut","flood":"fort débit","preload":"préchargement",
                    "so-debug":"droits","no-route":"routage","multicast":"multidiffusion","node-info":"requête non Echo",
                    "record-route":"option IP","timestamp":"option IP","ptr":"DNS inverse","pmtu":"dépend du chemin"}.items():
        add("excluded-"+key,"Système",[],"excluded",reason=why)
    assert len({c["id"] for c in rows})==len(rows)
    return rows
