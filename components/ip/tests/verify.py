#!/usr/bin/env python3
"""Independent verifier. Raw streams and identity observations never go to Git."""
import hashlib
import ipaddress
import json
import os
from pathlib import Path
import re
import signal
import socket
import subprocess as sp
import sys
import time
from collections import Counter

root=Path(__file__).resolve().parents[1]
env={'LC_ALL':'C','TZ':'UTC0','PATH':'/nonexistent'}
names='address addrlabel maddress route rule neighbor neighbour ntable ntbl link l2tp fou ila macsec tunnel tunl tuntap tap token tcpmetrics tcp_metrics monitor xfrm mroute mrule netns netconf vrf sr nexthop mptcp ioam help stats'.split()
support={'address','link','neighbor','route','maddress','stats'}
scenario=dict(addrlabel='list',rule='show',ntable='show',l2tp='show tunnel',fou='show',ila='list',
              macsec='show',tunnel='show',tuntap='list',token='list',tcpmetrics='show',monitor='link',
              xfrm='policy list',mroute='show',mrule='show',netns='list',netconf='show',vrf='show',
              sr='tunsrc show',nexthop='list',mptcp='endpoint show',ioam='namespace show')
def check(v,key):
    if not v: raise AssertionError(key)
def identical(a,b):
    return type(a)==type(b) and (list(a)==list(b) and all(identical(a[k],b[k]) for k in a)
        if isinstance(a,dict) else len(a)==len(b) and all(identical(x,y) for x,y in zip(a,b))
        if isinstance(a,list) else a==b)
def validate_objects(seq):
    check(seq==names,'objects')
def same(a,b):
    check(identical(a,b),'difference')
def consistent(row):
    check(not ({'state','valid_life_time','preferred_life_time','table','protocol','operstate','metric'} & row.keys()),'invented')
def transition(row):
    check((row['before']!=row['after'])==(row['result']=='ok'),'effect')
def negatives():
    for key,fn in dict(object=lambda:validate_objects(names[:-1]),prefix=lambda:same('rule','route'),
                       byte=lambda:same(b'x\n',b'x'),number=lambda:same({'n':1},{'n':'1'}),
                       status=lambda:same((255,b'',b''),(1,b'',b'')),invented=lambda:consistent({'state':'UP'}),
                       forbidden=lambda:transition(dict(before='x',after='y',result='denied'))).items():
        try:fn()
        except AssertionError:yield key
        else: raise AssertionError(key)

def sha(b):return hashlib.sha256(b).hexdigest()

def capture(exe,args,label,stdin=b'',name='ip'):
    t=time.monotonic_ns()
    p=sp.run([name,*args],executable=exe,cwd=raw,input=stdin,capture_output=True,env=env,timeout=5)
    elapsed=time.monotonic_ns()-t
    for ext,stream in [('out',p.stdout),('err',p.stderr)]:
        (raw/(label+'.'+ext)).write_bytes(stream)
    (raw/(label+'.json')).write_text(json.dumps(dict(args=args,argv0=name,returncode=p.returncode,ns=elapsed)))
    return p.returncode,p.stdout,p.stderr

def apple(argv,label):
    p=sp.run(argv,capture_output=True,env=env,timeout=10)
    (raw/(label+'.out')).write_bytes(p.stdout)
    (raw/(label+'.err')).write_bytes(p.stderr)
    check(p.returncode==0,label)
    return p.stdout.decode(errors='replace')

def independent(label):
    interfaces=apple(['/sbin/ifconfig','-a'],label+'-ifconfig')
    indexes=socket.if_nameindex()
    (raw/(label+'-indices.json')).write_text(json.dumps(indexes))
    r=apple(['/usr/sbin/netstat','-rn'],label+'-routes')
    m=apple(['/usr/sbin/netstat','-g','-n'],label+'-groups')
    a=apple(['/usr/sbin/arp','-an'],label+'-arp')
    return interfaces,dict(indexes),r,m,a

def local(bin):
    before=independent('before')
    cases=['link show dev lo0','-4 address show dev lo0','-6 address show dev lo0','-j address show dev lo0',
      '-br link show dev lo0','route show','-6 route show','neighbor show','-6 neighbour show',
      '-j route get 127.0.0.1','-j route get ::1','-j link','-j address','-j route show table all',
      '-j neighbor','-j maddress','-j stats show','-j -s -s -d link show dev lo0',
      '-h -iec -s link show dev lo0','-o a show dev lo0','-N -4 addr show scope host dev lo0',
      '-p -j -6 addr show dev lo0','-c=always link show dev lo0','-c=never link show dev lo0',
      '-4 -6 -j address show dev lo0','-j address show to 127.0.0.1/32 dev lo0',
      'route show default','route show table local','-j neigh show nud all','-j -br address show dev lo0',
      'link show up dev lo0','-j link show down dev lo0','-j route show dev lo0','-j -4 maddr show dev lo0']
    views={}
    for i,cmd in enumerate(cases):
        key='live-'+str(i)
        rc,out,err=capture(bin,cmd.split(),key)
        check(rc==0 and not err,key)
        if '-j' in cmd:
            views[i]=json.loads(out)
            check(isinstance(views[i],list) and out.endswith(b'\n'),key)
            for x in views[i]:
                consistent(x)
                for addr in x.get('addr_info',[]):consistent(addr)
        elif i in (0,1,2,4):check(b'lo0' in out and out.endswith(b'\n'),key)
        if i in (22,23):check((b'\x1b[' in out)==(i==22),key)
        report('darwin',cmd,'NC','instantané',rc)
    for i,ip in ((9,'127.0.0.1'),(10,'::1')):
        check(views[i] and all(x['dst']==ip and x['dev']=='lo0' and x['lookup']=='snapshot' for x in views[i]),'lookup')
    check({'127.0.0.1','::1'} <= {x['local'] for x in views[3][0]['addr_info']},'loopbacks')
    check(views[31]==[] and views[17][0]['stats64']['rx']['bytes']>=0,'stats or empty')
    after=independent('after')
    check(before[1]==after[1]=={x['ifindex']:x['ifname'] for x in views[11]},'interface identity')
    # Compare addresses and MTUs within the correct interface stanza.
    for row in views[12]:
        dev=row['ifname']
        def stanza(ref):
            found=re.search('^'+re.escape(dev)+r':.*?(?=^\S|\Z)',ref[0],re.M|re.S)
            return found[0] if found else ''
        blocks=[stanza(t) for t in (before,after)]
        if 'mtu' in row:check(any('mtu '+str(row['mtu']) in b for b in blocks),'MTU')
        for addr in row['addr_info']:
            check(any(re.search(r'\binet6? '+re.escape(addr['local'])+r'(?=%|\s|$)',b) for b in blocks),'ifaddr')
    # Numeric native route views use shortened prefixes. Check only comparable keys.
    def native_ips(body):
        result=set()
        for line in body.splitlines():
            if not line.split():continue
            val=line.split()[0].split('/')[0].split('%')[0]
            try:result.add(str(ipaddress.ip_address(val)))
            except ValueError:pass
        return result
    for val in ('127.0.0.1','::1'):
        check(val in native_ips(before[2]) and val in native_ips(after[2]) and
              any(r['dst']==val and r.get('dev')=='lo0' for r in views[13]),'local route')
    checks={}
    for i,label,pos in ((13,'routes',2),(14,'neighbors',4),(15,'groups',3)):
        values=[x.get('dst',x.get('address')).split('/')[0] for x in views[i]]
        if i==14:
            check(not any(ipaddress.ip_address(v).is_loopback for v in values),'loopback neighbor')
            values=[v for v in values if ':' not in v]
        if i==15:values=[x['address'] for x in views[i] if x['family']!='link']
        checks[label]={'comparable':len(values),'seen':sum(v in before[pos] or v in after[pos] for v in values)}
    checks['changes']=[a!=b for a,b in zip(before,after)]
    (raw/'real.json').write_text(json.dumps(checks))
    print('Independent snapshots checked',len(cases),'cases')

def report(category,cmd,verdict,reference,rc=None,**extra):
    rows.append(dict(family=category,case=cmd,verdict=verdict,reference=reference,status=rc,
                     linux='blocked' if category not in ('object-prefix','command-prefix','fixture','model','view') else 'instrumented-only',**extra))

def frontend(bin,oracle):
    lines=['','-h','-help','--help','help','-V','-Version','--version','--Version','-n','-N','-f','-f help',
           '-f alien','-4 -6','-l','-b','-rc','-rcvbuf bad','-j -j -p','-s -s','-d -d','-color=never',
           '-color=bad','-- -V','--','-','-x','LiNk','-numeric','-H','-br','-r','-a','-echo','-M','-B',
           '-t','-ts','-force','-iec','-o','-0','-c=always','-c=auto','-family inet6','-family link','-rc 5','-loops 3']
    for spec in table['options']:
        for n in range(2,len(spec['word'])+1):
            for token in (spec['word'][:n],'-'+spec['word'][:n]):
                if token not in lines:lines.append(token)
    for i,line in enumerate(lines):
        x=capture(bin,line.split(),'front'+str(i))
        y=capture(oracle,line.split(),'ref'+str(i))
        report('frontend',line,'I' if x==y else 'D','ip.c instrumenté',x[0],reference_status=y[0],
               stdout=x[1]==y[1],stderr=x[2]==y[2],signal=x[0]<0 or y[0]<0)
        check(x[0]>=0 and y[0]>=0,'signal')
    for i,cmd in enumerate(['iplink','ipaddr','iproute','ipneigh','xxlink','ipxfrm','ipnetns','ipvrf']):
        args=['show'] if i<5 else ['exec','mock','false']
        rc,_,_=capture(bin,args,'alias'+str(i),name=cmd)
        check((rc==0)==(i<5),'basename')
        report('invocation',cmd+' '+' '.join(args),'NC','spécification',rc)

def dispatch(trace,oracle):
    validate_objects([t['name'] for t in table['objects']])
    mapping={}
    for t in table['objects']:mapping.setdefault(t['handler'],t['name'])
    got=dict(re.findall(r'OBJECT (\S+) (\S+)',trace))
    expected={s[:n] for s in names for n in range(1,len(s)+1)}
    same(set(got),expected)
    for i,prefix in enumerate(sorted(expected)):
        result=capture(oracle,[prefix],'dispatch'+str(i))
        chosen='help' if result[0]==255 and result[2].startswith(b'Usage:') else mapping[result[1].decode().strip()]
        same(chosen,got[prefix])
        report('object-prefix',prefix,'I','do_cmd + matches',selected=chosen)
    got={(a,b):c for a,b,c in re.findall(r'VERB (\S+) (\S+) (\S+)',trace)}
    for t in table['objects']:
        for prefix in sorted({s['word'][:i] for s in t['commands'] for i in range(1,len(s['word'])+1)}):
            value=next((x['word'] for x in t['commands'] if x['word']==prefix or
                        (not x['exact'] and x['word'].startswith(prefix))),'?')
            same(got[t['name'],prefix],value)
            report('command-prefix',t['name']+' '+prefix,'NC','table extraite',selected=value)
    samples=re.findall(r'DATA (\d+) (\d+) ([0-9a-f]+)',trace)
    check(len(samples)==8,'samples')
    for i,pretty,data in samples:
        bits=[0,27,28,32][int(i)]
        stdin=''.join(f'mock{int(n==2)} 192.0.2.{n}0 192.0.2.20 {bits} '+('-' if n==2 else f'02:00:00:00:00:0{n}')+'\n' for n in [1,2,3])
        tag='fixture'+i+pretty
        (raw/(tag+'.in')).write_text(stdin)
        ref=capture(oracle,['@fixture',pretty],tag,stdin.encode())
        payload=bytes.fromhex(data)
        same(json.loads(payload),json.loads(ref[1]))
        same((0,payload,b''),ref)
        report('fixture',tag,'I','inet_addr_match + json_writer',json_types=True)

def objects(bin,model):
    for i,t in enumerate(table['objects']):
        name=t['name']
        canonical=next(o['name'] for o in table['objects'] if o['handler']==t['handler'])
        ops=['']+list(dict.fromkeys(x['word'] for x in t['commands']))
        if canonical in scenario and scenario[canonical] not in ops:ops.append(scenario[canonical])
        for j,op in enumerate(ops):
            args=[name]+op.split()
            rc,out,err=capture(bin,args,'op%d-%d'%(i,j))
            read=canonical in support and op in ('','show','list','lst')
            check(rc>=0 and (rc==0)==read and (not err if read else bool(err)),f'op {i} {j}')
            report('object',' '.join(args),'NC','spécification',rc,handler=t['handler'],
                   source=t['source']+':'+str(t['line']),darwin='read' if read else 'refused',
                   reason='' if read else err.decode().strip()[:130])
        t['profile']='Darwin arm64'
        t['canonical']=canonical
        t['darwin']='partial' if canonical in support else 'usage' if canonical=='help' else 'unavailable'
        t['scenarios']=[r['case'] for r in rows if r['family']=='object' and r['case'].split()[0]==name]
        t['strict_linux']='blocked'
        t['simulation']=[i for i,v in enumerate(model['transitions']) if v['command'].split()[0]==canonical and v['result']=='ok']
    denied=['link s dev mock0 up','link add mock0 type dummy','link del mock0','a flush dev mock0',
            'addr add 192.0.2.1/24 dev mock0','r replace default dev mock0','neigh f dev mock0',
            'neighbour get 192.0.2.1','-resolve a','-n mock link','netns exec mock false','vrf exec mock false',
            'stats set dev mock0 l3_stats on','monitor','route restore','link show dev absent_mock',
            'route show table 42','neigh show nud reachable','-4 route get ::1','-6 route get 127.0.0.1',
            '-family alien a','link show dev','a show to 127.0.0.1/33','-echo addr','-all link',
            'address delete 192.0.2.1/24 dev mock0','-batch /no-such-ip-batch']
    # This is always the locally built, read-only candidate. Never an upstream ip.
    for i,row in enumerate(model['transitions']):
        cmd=row['command']
        rc,out,err=capture(bin,cmd.split(),'sim-deny'+str(i))
        check(rc>0 and not out and bool(err),'offline operation admitted')
        report('model-refusal',cmd,'NC','frontière',rc,diagnostic=err.decode())
    for i,cmd in enumerate(denied):
        rc,out,err=capture(bin,cmd.split(),'deny'+str(i))
        check(rc>0 and not out and err,'deny '+str(i))
        report('refusal',cmd,'NC','frontière',rc,diagnostic=err.decode())

def batches(bin):
    good=b"# heading\r\nlink show dev \\\n'lo0'\r\n"
    bad=b'link s dev mock0 up\n'
    data=good+bad+b'-force link show\n'+b'link show dev "lo0"\n'
    (raw/'private.batch').write_bytes(data)
    for i,(force,path) in enumerate([(False,'-'),(True,'-'),(False,'private.batch'),(True,'private.batch')]):
        args=(['-force'] if force else [])+['-b',path]
        rc,out,err=capture(bin,args,'batch'+str(i),data if path=='-' else b'')
        check(rc==1 and out.count(b'lo0')==1+force and (path+':4').encode() in err and
              ((path+':5').encode() in err)==force,'lot')
        report('batch',' '.join(args),'NC','frontière',rc,diagnostic=err.decode())
    for i,stimulus in enumerate([b'link show "\n',b'link \\\n',b'\0',b'x '*512,b'a'*1048577]):
        rc,out,err=capture(bin,['-b','-'],'invalid-batch'+str(i),stimulus)
        check(rc==1 and err and not out,'invalid batch')
        report('batch','malformed '+str(i),'NC','spécification',rc)
    # Start with a closed pipe to avoid scheduling-dependent races.
    r,w=os.pipe()
    os.close(r)
    try:p=sp.run(['ip','-V'],executable=bin,env=env,stdout=w,stderr=sp.PIPE,timeout=5)
    finally:os.close(w)
    check(p.returncode!=0,'closed')
    report('signal','closed stdout','NC','Darwin',p.returncode)
    with sp.Popen(['ip','-b','-'],executable=bin,env=env,stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.PIPE) as p:
        p.send_signal(signal.SIGTERM)
        p.wait(timeout=3)
        check(p.returncode==-signal.SIGTERM,'signal')
        report('signal','SIGTERM','NC','Darwin',p.returncode)

if __name__=='__main__':
    os.umask(0o077)
    binary,raw=map(Path,sys.argv[1:3])
    check(binary.is_absolute() and binary.name=='ip' and not binary.is_symlink(),'binary')
    check('OS-build/NovaCoreUtils/ip-iproute2/' in str(binary.resolve()),'lot')
    check(b'NovaOS macOS arm64, read-only' in binary.read_bytes(),'missing read-only marker')
    raw.mkdir()
    rows=[]
    table=json.loads((root/'upstream/dispatch.json').read_text())
    local(binary)
    if len(sys.argv)>3:
        oracle,log,modelpath=map(Path,sys.argv[3:6])
        model=json.loads(modelpath.read_text())
        for cmd in model['views']:
            report('view',cmd,'NC','simulation')
        report('view','monitor bounded interrupted','NC','simulation')
        for row in model['transitions']:
            transition(row)
            report('model',row['command'],'NC','simulation',effect=row['result'])
        dispatch(log.read_text(),oracle)
        frontend(binary,oracle)
        objects(binary,model)
        batches(binary)
        witnesses=list(negatives())
        same(len(witnesses),7)
        print('negative controls',witnesses)
        for group in dict.fromkeys(r['family'] for r in rows):
            print(group,dict(Counter(r['verdict'] for r in rows if r['family']==group)))
        print('differences',[r['case'] for r in rows if r['verdict']=='D'])
        (raw/'summary.json').write_text(json.dumps(dict(negative=witnesses,
            sha256=sha(binary.read_bytes()),objects=table['objects']),indent=2)+'\n')
        (raw/'cases.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows))
