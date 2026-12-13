#!/usr/bin/env python3
"""Operations and first gaps. Keep irreversible actions and untested forms in scope."""
import json,re,sys
from pathlib import Path
from collections import Counter
src,dest=map(Path,sys.argv[1:])
matrix=json.loads((dest/'matrix.json').read_text())
model=json.loads((dest/'model.json').read_text())
default_usage={'l2tp','fou','ila','macsec','xfrm','sr','mptcp','ioam','help'}
missing={
 'link':('link property show','Linux link properties and driver attributes'),
 'address':('address show label mock0','IFA_LABEL, state and lifetimes'),
 'route':('route show table 42','policy, named tables, metrics and kernel lookup'),
 'neighbor':('neighbor show nud reachable','NUD state and timers'),
 'stats':('stats show group xstats','Linux groups and offload counters'),
 'maddress':('maddress add 01:00:5e:00:00:01 dev mock0','group mutation, users and timers'),
 'addrlabel':('addrlabel list','IPv6 address label policy'),
 'rule':('rule list','routing policy database'),
 'ntable':('ntable show','neighbor table parameters'),
 'l2tp':('l2tp show tunnel','L2TP generic netlink'),
 'fou':('fou show','FOU generic netlink'),
 'ila':('ila list','ILA mapping family'),
 'macsec':('macsec show','MACsec family and protected data'),
 'tunnel':('tunnel show','Linux tunnel ioctls and mode selection'),
 'tuntap':('tuntap show','TUN/TAP attributes and owners'),
 'token':('token list','IPv6 token semantics'),
 'tcpmetrics':('tcpmetrics show','TCP metrics generic netlink'),
 'monitor':('monitor link','event subscription outside passive snapshots'),
 'xfrm':('xfrm policy list','XFRM state and policy'),
 'mroute':('mroute show','multicast forwarding cache'),
 'mrule':('mrule show','multicast routing policy'),
 'netns':('netns list','Linux namespaces and process context'),
 'netconf':('netconf show','network configuration netlink'),
 'vrf':('vrf show','Linux VRF and process bindings'),
 'sr':('sr tunsrc show','SEG6 attributes'),
 'nexthop':('nexthop list','nexthop identifiers and groups'),
 'mptcp':('mptcp endpoint show','MPTCP path manager'),
 'ioam':('ioam namespace show','IOAM6 namespace schema'),
 'help':('link help','per-object usage and exit paths'),
}
ops=[]
for entry in matrix['objects']:
    name=entry['canonical']
    if name!=entry['name']:continue
    default='usage' if name in default_usage else 'listen' if name=='monitor' else 'show'
    commands={'default':entry['line']}
    for x in entry['commands']:commands.setdefault(x['word'],x['line'])
    for verb,line in commands.items():
        cmd=name+' '+verb
        read=entry['darwin']=='partial' and (verb in ('default','show','list','lst') or
                                             verb=='get' and name in ('route','neighbor'))
        tested=[i for i in entry['simulation'] if model['transitions'][i]['command'].split()[1]==verb]
        ops.append(dict(name=name,verb=verb,default=default,handler=entry['handler'],
                        location=f"{entry['source'] if verb=='default' else entry['commands_file']}:{line}",
                        candidate='partial' if read else 'usage' if name=='help' else 'refused',
                        model=tested,gap=missing[name],strict_linux='blocked',
                        parameters='incomplete',full_qualification=False))
# Retain additional indexes for reviewer checks against the actual edition.
tests={}
for f in sorted((src/'testsuite/tests/ip').rglob('*.t')):
    tests[str(f.relative_to(src))]=[i for i,s in enumerate(f.read_text().splitlines(),1) if 'ts_ip ' in s]
man={}
for f in sorted((src/'man/man8').glob('ip*.8')):
    man[f.name]=[[i,s.strip()] for i,s in enumerate(f.read_text(errors='replace').splitlines(),1)
                  if s.startswith(('.SH ','.SS '))]
links={}
for f in sorted((src/'ip').glob('*.c')):
    for i,s in enumerate(f.read_text(errors='replace').splitlines(),1):
        m=re.search(r'\.id\s*=\s*"([^"]+)"',s)
        if m:links[m[1]]=f'{f.name}:{i}'
index=dict(entries=ops,link_profiles=links,manual_sections=man,upstream_tests=tests,
           missing_granularity=['nested selectors','build variants','netlink attributes','capability effects',
                                'raw Linux errno and signal paths','all render permutations'])
(dest/'coverage.json').write_text(json.dumps(index,indent=2,ensure_ascii=False)+'\n')
print('operations',len(ops),Counter(x['candidate'] for x in ops),'simulation',sum(bool(x['model']) for x in ops))
print('test, manual, link indexes',len(tests),len(man),len(links))
