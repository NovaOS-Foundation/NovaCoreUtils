#!/usr/bin/env python3
"""Check immutable compressed archive, signatures and Git objects without a network."""
import hashlib
import json
import lzma
from pathlib import Path
import subprocess as sp
import sys
import tarfile

root=Path(__file__).resolve().parents[1]
lock=json.loads((root/'inputs.json').read_text())
files=json.loads((root/'upstream/files.json').read_text())
data,temp=map(Path,sys.argv[1:])
temp.mkdir(mode=0o700)
archive=data/'iproute2-7.3.0.tar.xz'
def object_id(kind,payload):
    return hashlib.sha1(f'{kind} {len(payload)}\0'.encode()+payload).hexdigest()

assert hashlib.sha256(archive.read_bytes()).hexdigest()==lock['archive_sha256']
assert lock['archive_sha256']+'  '+archive.name in (data/'sha256sums.asc').read_text()
assert object_id('tag',(data/'v7.3.0.tag').read_bytes())==lock['tag']
assert object_id('commit',(data/'commit').read_bytes())==lock['commit']
assert (data/'v7.3.0.tag').read_text().startswith('object '+lock['commit']+'\n')
assert (data/'commit').read_text().startswith('tree '+lock['tree']+'\n')
assert b'BEGIN PGP SIGNATURE' not in (data/'v7.3.0.tag').read_bytes()
with (temp/'public.gpg').open('xb') as ring:
    for key in ('80A77F6095CDE47E','632D3A06589DA6B1'):
        sp.run(['gpg','--no-options','--no-autostart','--homedir',temp,'--batch','--dearmor'],
               input=(data/(key+'.asc')).read_bytes(),stdout=ring,check=True)
for sig,extra,source,signer in [('iproute2-7.3.0.tar.sign',['-'],lzma.decompress(archive.read_bytes()),'tar_signer'),
                                 ('sha256sums.asc',[],b'','checksum_signer')]:
    check=sp.run(['gpgv','--keyring',temp/'public.gpg','--status-fd','1',data/sig,*extra],
                 input=source,capture_output=True,check=True)
    assert 'VALIDSIG '+lock[signer] in check.stdout.decode()
    print('VALIDSIG',lock[signer])

tree={}
for line in (data/'tree.txt').read_text().splitlines():
    fields,path=line.split('\t',1)
    mode,kind,oid=fields.split()
    assert kind=='blob'
    node=tree
    *dirs,name=path.split('/')
    for segment in dirs: node=node.setdefault(segment,{})
    node[name]=(mode,oid)

def hash_tree(node):
    payload=b''
    for k,v in sorted(node.items(),key=lambda x:x[0]+('/' if isinstance(x[1],dict) else '')):
        mode,oid=('40000',hash_tree(v)) if isinstance(v,dict) else v
        payload+=(mode+' '+k+'\0').encode()+bytes.fromhex(oid)
    return object_id('tree',payload)
assert hash_tree(tree)==lock['tree']
seen=set()
with tarfile.open(archive) as tar:
    for m in tar:
        if m.isdir():continue
        rel=m.name.split('/',1)[1]
        entry=tree
        for bit in rel.split('/'):entry=entry[bit]
        blob=m.linkname.encode() if m.issym() else tar.extractfile(m).read()
        mode='120000' if m.issym() else '100755' if m.mode&0o111 else '100644'
        assert (mode,object_id('blob',blob))==entry,rel
        if not m.issym():assert hashlib.sha256(blob).hexdigest()==files[rel][0]
        seen.add(rel)
assert len(seen)==len((data/'tree.txt').read_text().splitlines())
print('Matching files and modes',len(seen))
