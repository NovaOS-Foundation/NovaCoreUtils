#!/usr/bin/env python3
"""In-memory protocol examples. No OS, socket, shell or subprocess adapter."""
from copy import deepcopy
from dataclasses import dataclass, field, asdict
from hashlib import sha256
from ipaddress import ip_address, ip_interface, ip_network
import json
from pathlib import Path
import re
import sys

def require(test, message):
    if not test:
        raise ValueError(message)

def number(s, bits):
    require(s.isdecimal() and 0 <= int(s) < 1<<bits, 'range')
    return int(s)

def pairs(args, allowed):
    require(len(args)%2==0,'missing value')
    d={}
    for k,v in zip(args[::2],args[1::2]):
        require(k in allowed and k not in d,'attribute')
        d[k]=v
    return d

def digest(state):
    return sha256(json.dumps(asdict(state),sort_keys=True).encode()).hexdigest()

@dataclass
class Model:
    links:dict=field(default_factory=dict)
    stores:dict=field(default_factory=dict)
    events:list=field(default_factory=list)
    generation:int=0

    def write(self,obj,act,key,data):
        t=self.stores.setdefault(obj,{})
        if act=='add': require(key not in t,'exists')
        if act in ('delete','change'): require(key in t,'absent')
        if act=='delete': del t[key]
        elif act=='flush':
            for k,v in list(t.items()):
                if all(v.get(i)==value for i,value in data.items()): del t[k]
        elif act in ('add','replace','change','set'):
            t[key]=data
        else: raise ValueError('unsupported verb')

    def device(self,d):
        dev=d.get('dev')
        require(dev in self.links,'device')
        return dev

    def change(self,cmd):
        obj,act,*a=cmd.split()
        if obj=='link':
            name=a.pop(0)
            if name=='dev': name=a.pop(0)
            require(re.fullmatch(r'[\w.-]{1,15}',name),'name')
            if act=='add':
                require(name not in self.links,'exists')
                d=pairs(a,{'type','mtu','index'})
                require(d.get('type') in ('dummy','bridge'),'type')
                self.generation+=1
                idx=number(d.get('index',str(self.generation)),32)
                require(idx>0 and not any(l['index']==idx for l in self.links.values()),'index')
                mtu=number(d.get('mtu','1500'),32)
                require(mtu>0,'mtu')
                self.links[name]=dict(type=d['type'],up=False,mtu=mtu,index=idx,birth=self.generation)
            elif act=='set':
                require(name in self.links,'device')
                require(a,'incomplete')
                if a[0] in ('up','down'): self.links[name]['up']=a.pop(0)=='up'
                d=pairs(a,{'mtu','master'})
                if 'mtu' in d:
                    n=number(d['mtu'],32)
                    require(n>0,'mtu')
                    self.links[name]['mtu']=n
                if 'master' in d:
                    parent=d['master']
                    require(parent!=name and self.links.get(parent,{}).get('type')=='bridge','master')
                    self.links[name]['master']=parent
            elif act=='delete':
                require(not a and name in self.links,'device')
                del self.links[name]
                for l in self.links.values():
                    if l.get('master')==name: del l['master']
                for table in self.stores.values():
                    for k,v in list(table.items()):
                        if v.get('dev')==name: del table[k]
            else: raise ValueError('link action')
        elif obj in ('address','neighbor','route','maddress'):
            if act=='flush':
                d=pairs(a,{'dev'})
                self.device(d)
                self.write(obj,act,'',d)
            else:
                dst=a.pop(0)
                fields={'address':{'dev','peer','scope','valid_lft','preferred_lft'},
                        'route':{'dev','metric','via','table'},
                        'neighbor':{'dev','lladdr','nud'},'maddress':{'dev'}}
                d=pairs(a,fields[obj])
                dev=self.device(d)
                if obj=='address':
                    addr=ip_interface(dst)
                    if 'peer' in d: require(ip_interface(d['peer']).version==addr.version,'family')
                    if 'scope' in d: require(d['scope'] in ('global','link','host'),'scope')
                    valid=number(d.get('valid_lft','4294967295'),32)
                    preferred=number(d.get('preferred_lft',str(valid)),32)
                    require(0<valid and preferred<=valid,'lifetime')
                if obj=='neighbor':
                    ip_address(dst)
                    require(d.get('nud','permanent') in ('permanent','reachable','stale','delay','failed','incomplete','noarp','probe'),'nud')
                    if 'lladdr' in d: require(re.fullmatch(r'(?:[a-f0-9]{2}:){5}[a-f0-9]{2}',d['lladdr']),'link address')
                if obj=='maddress':
                    require(re.fullmatch(r'(?:[a-f0-9]{2}:){5}[a-f0-9]{2}',dst) and int(dst[:2],16)&1,'multicast')
                key=dev+'/'+dst
                if obj=='route':
                    via=ip_address(d['via']) if 'via' in d else None
                    if dst=='default': dst='::/0' if via and via.version==6 else '0.0.0.0/0'
                    net=ip_network(dst)
                    if via:
                        require(net.version==via.version,'family')
                        require(any(v['dev']==dev and via in ip_interface(v['dst']).network
                                    for v in self.stores.get('address',{}).values()),'unreachable')
                    key=f"{net}:{number(d.get('table','254'),32)}:{number(d.get('metric','0'),32)}"
                self.write(obj,act,key,dict(dst=dst,**d))
        elif obj in ('rule','mrule','addrlabel','nexthop','token','netns','ntable','stats'):
            if obj in ('rule','mrule'):
                d=pairs(a,{'priority','from','table'})
                ip_network(d['from'])
                number(d['table'],32)
                key=str(number(d['priority'],32))
            elif obj=='addrlabel':
                d=pairs(a,{'prefix','label'})
                require(ip_network(d['prefix']).version==6,'family')
                number(d['label'],32)
                key=d['prefix']
            elif obj=='nexthop':
                d=pairs(a,{'id','via','dev'})
                key=str(number(d['id'],32))
                if act!='delete':
                    self.device(d)
                    ip_address(d['via'])
            elif obj=='netns':
                key=a.pop(0)
                require(not a and re.fullmatch(r'[a-z0-9]+',key),'namespace')
                d={}
            elif obj=='ntable':
                key=a.pop(0)
                d=pairs(a,{'dev','gc_thresh1'})
                self.device(d)
                number(d['gc_thresh1'],32)
            elif obj=='token':
                token=ip_address(a.pop(0))
                require(token.version==6,'family')
                d=pairs(a,{'dev'})
                key=self.device(d)
                d['token']=str(token)
            else:
                d=pairs(a,{'dev','l3_stats'})
                key=self.device(d)
                require(d.get('l3_stats') in ('on','off'),'switch')
            self.write(obj,act,key,d)
        elif obj=='macsec':
            dev=a.pop(0)
            require(self.links.get(dev,{}).get('type')=='macsec','device')
            require(a.pop(0)=='rx' and a.pop(0)=='sci','channel')
            key=dev+'/'+str(number(a.pop(0),64))
            require(not a or a in (['on'],['off']),'switch')
            self.write(obj,act,key,dict(dev=dev,enabled=a==['on']))
        elif obj=='xfrm':
            require(act=='policy','policy')
            act=a.pop(0)
            d=pairs(a,{'dir','src','dst','action'})
            require(d['dir'] in ('in','out','fwd'),'direction')
            require(ip_network(d['src']).version==ip_network(d['dst']).version,'family')
            require(d.get('action','allow') in ('allow','block'),'action')
            self.write(obj,act,'/'.join(d[k] for k in ('dir','src','dst')),d)
        elif obj in ('fou','ila','l2tp','tuntap','tunnel','mptcp','ioam','sr','tcpmetrics'):
            if obj=='fou':
                d=pairs(a,{'port','ipproto'})
                key=str(number(d['port'],16))
                if act=='add': number(d['ipproto'],8)
            elif obj=='ila':
                d=pairs(a,{'loc_match','loc'})
                key=d['loc_match']
                for value in d.values(): require(re.fullmatch(r'[0-9a-f]{1,4}(:[0-9a-f]{1,4}){3}',value),'locator')
            elif obj=='l2tp':
                require(a.pop(0)=='tunnel','kind')
                d=pairs(a,{'tunnel_id','peer_tunnel_id','encap','local','remote'})
                key=str(number(d['tunnel_id'],32))
                if act=='add':
                    number(d['peer_tunnel_id'],32)
                    require(d['encap']=='ip' and ip_address(d['local']).version==ip_address(d['remote']).version,'tunnel')
            elif obj=='tuntap':
                d=pairs(a,{'dev','mode'})
                key=d['dev']
                require(d['mode'] in ('tun','tap'),'mode')
            elif obj=='tunnel':
                key=a.pop(0)
                d=pairs(a,{'mode','local','remote'})
                if act=='add': require(d['mode']=='gre' and ip_address(d['local']).version==ip_address(d['remote']).version==4,'tunnel')
            elif obj=='mptcp':
                require(act=='endpoint','endpoint')
                act=a.pop(0)
                addr=str(ip_address(a.pop(0)))
                d=pairs(a,{'id','dev'})
                self.device(d)
                key=str(number(d['id'],8))
                d['address']=addr
            elif obj=='ioam':
                require(act=='namespace','namespace')
                act=a.pop(0)
                key=str(number(a.pop(0),16))
                d=pairs(a,{'data'})
                if 'data' in d: number(d['data'],32)
            elif obj=='sr':
                require(act=='tunsrc' and a.pop(0)=='set','tunsrc')
                act='set'
                key='src'
                require(len(a)==1 and ip_address(a[0]).version==6,'family')
                d={'src':a[0]}
            else:
                require(act=='flush' and not a,'flush')
                d={}
                key=''
            self.write(obj,act,key,d)
        else: raise ValueError('unmodeled')
        self.events.append([obj,act])

    def step(self,cmd):
        draft=deepcopy(self)
        try: draft.change(cmd)
        except (ValueError,KeyError,IndexError) as e: return str(e)
        self.__dict__.update(draft.__dict__)
        return 'ok'

    def view(self,command):
        obj,verb,*tail=command.split()
        require(verb=='show' and obj in ('mroute','netconf','vrf'),'view')
        d=pairs(tail,{'dev'})
        if 'dev' in d: self.device(d)
        return [v for v in self.stores[obj].values() if not d or v['dev']==d['dev']]

    def watch(self,deadline,interrupt=None):
        for tick,event in enumerate(self.events,1):
            if tick>deadline or tick==interrupt: break
            yield event

def simulate():
    s=Model(stores={'ntable':{'arp_cache':{}},'tcpmetrics':{'192.0.2.2':{}}})
    s.links['secure0']=dict(type='macsec',index=89)
    s.stores.update(vrf={'blue':dict(dev='blue',table=42)},
                    mroute={'a':dict(dev='mock0',group='239.1.1.1')},
                    netconf={'a':dict(dev='mock0',forwarding=False)})
    results=[]
    def case(command,expect='ok'):
        before=digest(s)
        actual=s.step(command)
        after=digest(s)
        assert expect==actual and (before!=after)==(actual=='ok'),(command,expect,actual)
        results.append(dict(command=command,before=before,after=after,result=actual))
        return actual=='ok'
    case('link add dev mock0 type dummy index 57')
    case('link add dev mock0 type dummy','exists')
    case('link add mock1 type bridge index 9000')
    case('link add mock2 type dummy index 57','index')
    case('link set mock0 up mtu 1400 master mock1')
    case('link set mock0 down mtu 4294967296','range')
    assert s.links['mock0']['up'] and s.links['mock0']['mtu']==1400
    case('route add default via 192.0.2.2 dev mock0','unreachable')
    case('address add 192.0.2.1/24 dev mock0')
    case('address add 2001:db8::1/64 dev mock0 valid_lft 60 preferred_lft 61','lifetime')
    case('address add 2001:db8::1/64 dev mock0 valid_lft 60 preferred_lft 59')
    case('address replace 192.0.2.1/24 dev mock0 scope link')
    case('address change 192.0.2.3/24 dev mock0','absent')
    case('route add default via 192.0.2.2 dev mock0 metric 1')
    case('route add default via 2001:db8::2 dev mock0 metric 2')
    case('route add 203.0.113.0/24 via 2001:db8::2 dev mock0','family')
    case('route add 203.0.113.0/24 dev mock0 metric 7')
    case('route add 203.0.113.0/24 dev mock0 metric 2')
    routes=list(s.stores['route'].values())
    best=min((r for r in routes if ip_address('203.0.113.1') in ip_network(r['dst'])),
             key=lambda r:(-ip_network(r['dst']).prefixlen,int(r['metric'])))
    assert best['metric']=='2'
    case('neighbor add 192.0.2.2 lladdr 02:00:00:00:00:01 dev mock0')
    assert s.stores['neighbor']['mock0/192.0.2.2']['lladdr']=='02:00:00:00:00:01'
    case('neighbor change 192.0.2.2 nud stale dev mock0')
    case('neighbor replace 192.0.2.2 nud invalid dev mock0','nud')
    case('neighbor flush dev mock0')
    assert not s.stores['neighbor']
    for command in [
        'maddress add 01:00:5e:00:00:01 dev mock0',
        'rule add priority 12 from 192.0.2.0/24 table 25',
        'mrule add priority 17 from 192.0.2.0/24 table 28',
        'nexthop add id 9 via 192.0.2.2 dev mock0',
        'token set ::42 dev mock0','addrlabel add prefix 2001:db8::/32 label 42',
        'ntable change arp_cache dev mock0 gc_thresh1 32',
        'stats set dev mock0 l3_stats on',
        'netns add mock','netns delete mock',
        'fou add port 7777 ipproto 47','fou delete port 7777',
        'ila add loc_match 1:2:3:4 loc 2:3:4:5',
        'tunnel add mock2 mode gre local 192.0.2.1 remote 192.0.2.2',
        'tuntap add dev mock3 mode tun',
        'l2tp add tunnel tunnel_id 2 peer_tunnel_id 3 encap ip local 192.0.2.1 remote 192.0.2.2',
        'mptcp endpoint add 192.0.2.1 id 9 dev mock0',
        'ioam namespace add 42 data 1','sr tunsrc set 2001:db8::1','tcpmetrics flush']:
        case(command)
    case('macsec add secure0 rx sci 17 on')
    case('macsec set secure0 rx sci 17 off')
    case('macsec delete secure0 rx sci 17')
    case('macsec add secure0 rx sci 18446744073709551616','range')
    case('xfrm policy add dir in src 192.0.2.0/24 dst 198.51.100.0/24 action block')
    case('xfrm policy delete dir in src 192.0.2.0/24 dst 198.51.100.0/24')
    case('xfrm policy add dir out src 192.0.2.0/24 dst 2001:db8::/32','family')
    views=['vrf show','mroute show dev mock0','netconf show dev mock0']
    mark=digest(s)
    assert [len(s.view(cmd)) for cmd in views]==[1,1,1]
    assert not s.view('netconf show dev mock1') and digest(s)==mark
    case('fou add port 65536 ipproto 47','range')
    case('ioam namespace add 65536','range')
    case('nexthop add id 2 via 192.0.2.1 dev gone','device')
    case('link delete dev mock0')
    assert not s.stores['route'] and not s.stores['address']
    case('link add mock0 type dummy index 57')
    assert s.links['mock0']['birth']==3
    for force in [False,True]:
        for command,status in [('link set mock0 up','ok'),('link delete gone','device'),('link set mock0 down','ok')]:
            if not case(command,status) and not force: break
        assert s.links['mock0']['up']!=force
    for obj in ['vrf','netns']:
        case(obj+' exec mock false','unmodeled' if obj=='vrf' else 'namespace')
    assert list(s.watch(3))==[['link','add'],['link','add'],['link','set']]
    assert list(s.watch(9,2))==[['link','add']] and not list(s.watch(0))
    return dict(transitions=results,views=views,events=s.events,deadline=3,interrupt=2)

if __name__=='__main__':
    data=simulate()
    Path(sys.argv[1]).write_text(json.dumps(data,indent=2)+'\n')
    print(len(data['transitions']),len(data['events']))
