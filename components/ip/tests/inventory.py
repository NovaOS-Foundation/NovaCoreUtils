#!/usr/bin/env python3
"""Generate the search index and dispatch tables, never run upstream tests."""
import ast
import hashlib
import json
from pathlib import Path
import re
import sys

root = Path(__file__).resolve().parents[1]
src = Path(sys.argv[1])
dest = Path(sys.argv[2]) if len(sys.argv) > 2 else root / 'upstream'
dest.mkdir(exist_ok=True)
ip = (src / 'ip/ip.c').read_text()
files = {p.relative_to(src).as_posix():p for p in sorted(src.rglob('*')) if p.is_file()}
sources = {k:p.read_text(errors='replace') for k,p in files.items() if k.startswith(('ip/','lib/','include/')) and p.suffix in ('.c','.h')}
def dump(name, item):
    (dest/name).write_text(json.dumps(item,indent=2,ensure_ascii=False)+'\n')

def line(text, pos):
    return text.count('\n',0,pos)+1

def handler(name):
    for path,text in sources.items():
        match = re.search(r'^(?:static )?int '+name+r'\(int argc, char \*\*argv\)\s*\{(.*?)^\}',text,re.S|re.M)
        if match:
            return path, line(text,match.start()),match[0]
    raise ValueError(name)

def keywords(text, start):
    return [dict(word=m[2],exact=m[1]!='matches',line=start+line(text,m.start())-1)
            for m in re.finditer(r'\b(matches|strcmp|strcasecmp)\(\s*(?:\*argv|argv\[0\]|opt),\s*"([^"]+)"',text)]

def subcommands(fun):
    file,at,body=handler(fun)
    sub=keywords(body,at)
    if fun=='do_multirule':
        file,at,body=handler('do_iprule')
        sub=keywords(body,at)
    if fun=='do_tcp_metrics':
        sub=[dict(word=m[1],exact=False,line=line(sources[file],m.start())) for m in
             re.finditer(r'\{\s*"(\w+)",\s*CMD_',sources[file])]+sub
    # Some handlers parse descendants in the same function.
    top={'do_ioam6':'help namespace schema monitor','do_seg6':'help hmac tunsrc',
         'do_mptcp':'help endpoint limits monitor'}
    if fun in top:
        sub=[item for item in sub if item['word'] in top[fun].split()]
    return file,sub

table=[]
for match in re.finditer(r'\{\s*"(\w+)",\s*(do_\w+)\s*\}',ip):
    name,fun=match.groups()
    path,start,body=handler(fun)
    file,sub=subcommands(fun)
    table.append(dict(name=name,handler=fun,dispatch=line(ip,match.start()),source=path,
                      line=start,commands_file=file,commands=sub))
assert len(table)==34 and len(set(t['handler'] for t in table))==29
opts=keywords(ip[ip.index('int main('):],line(ip,ip.index('int main(')))
opts=[o for o in opts if o['word'].startswith('-')]
opts.insert(next(i for i,o in enumerate(opts) if o['word']=='-help'),
            dict(word='-color',exact=False,line=line(ip,ip.index('matches_color('))))
dump('dispatch.json',dict(objects=table,options=opts))
with (dest/'dispatch.rs').open('w') as rs:
    print('// Generated from iproute2 7.3.0 by tests/inventory.py. See NOTICE.md.',file=rs)
    print("pub const OBJECTS: &[(&str, &str, &[(&str,bool)])] = &[",file=rs)
    def pair(o):
        return '("{}",{})'.format(o['word'],str(o['exact']).lower())
    names={}
    for t in table:
        canonical=names.setdefault(t['handler'],t['name'])
        print('    ("{}","{}", &[{}]),'.format(t['name'],canonical,','.join(map(pair,t['commands']))),file=rs)
    print('];\npub const OPTIONS: &[(&str,bool)] = &[',file=rs)
    for o in opts:
        print('    '+pair(o)+',',file=rs)
    print('];',file=rs)

usage=ip.split('fprintf(stderr,',1)[1].split(');',1)[0]
(dest/'usage.txt').write_text(''.join(ast.literal_eval(s) for s in re.findall(r'"(?:\\.|[^"\\])*"',usage)))
# Source coordinates are stable against the locked tar. This is a lexical
# index. A predicate, a manual mention and an executable case are distinct.
index={}
rules={
 'lexeme':r'\b(?:matches(?:_warn)?|str(?:n?cmp|casecmp)|parse_one_of)\s*\(',
 'precondition':r'\b(?:if|else if)\s*\(.*(?:argc|flags|filter|family|attr|seen|mask|&&|\|\|)',
 'refusal':r'\b(?:exit|usage|invarg|missarg|duparg2?|incomplete_command|perror|fprintf\(stderr|return -)',
 'output':r'\b(?:print_\w+|fprintf|printf|snprintf|fputs|puts)\(',
 'argument':r'\b(?:NEXT_ARG\w*|get_\w+|parse_\w+|addattr\w*|rta_addattr\w*)\b',
 'literal':r'"[^"]+"','configuration':r'^\s*#\s*(?:if|el|define)|\bHAVE_',
 'test':r'(^|\s)(?:ip|\$IP|\$\{IP\})\s',
 'manual':r'^\.(?:B|I|TP|SH|SS|BR|BI|IR|RB|RI)\b',
 'default':r'default:|argc\s*(?:[<=!]|$)|\bdefault\b',
}
patterns={k:re.compile(v) for k,v in rules.items()}
with (dest/'evidence.jsonl').open('w') as out:
    for key,p in files.items():
        text=p.read_text(errors='replace')
        lic=re.search(r'SPDX-License-Identifier:\s*([^\n*]+)',text)
        index[key]=[hashlib.sha256(p.read_bytes()).hexdigest(),lic[1].strip() if lic else 'review-before-reuse']
        if not (key.startswith(('ip/','man/man8/ip','testsuite/tests/ip/','etc/','lib/')) or key in
                ('configure','Makefile','include/utils.h','include/rt_names.h')): continue
        hits={}
        for n,s in enumerate(text.splitlines(),1):
            for cat,pat in patterns.items():
                if pat.search(s): hits.setdefault(cat,[]).append(n)
        literals=[(line(text,m.start()),m[1],m[2]) for m in re.finditer(
            r'\b(matches(?:_warn)?|str(?:n?cmp|casecmp))\([^,]*,\s*"([^"]+)"',text)]
        print(json.dumps(dict(file=key,lines=hits,comparisons=literals),separators=(',',':')),file=out)
dump('files.json',index)
print(len(table),len(names),len(opts),len(index),len((dest/'evidence.jsonl').read_bytes()))
