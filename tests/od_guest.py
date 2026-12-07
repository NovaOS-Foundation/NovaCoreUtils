# SPDX-License-Identifier: MIT
"""Run OD through the historical signed lab, comparing complete bounded outputs."""
import json, os, re, shutil, subprocess as sp, sys, time
from pathlib import Path
from guest import base, digest

def run(arch, sector, code, bank, attempt, out, root):
    sys.path.insert(0,str(root/"novaOS/user/novaauth/service"))
    from paquet_qemu import Serial, prepare_vm
    iso=out/(arch+".iso")
    dest=out/f"run-{arch}-{sector}-{attempt}"
    suffix,env,disk,authority=prepare_vm(arch,sector,iso,out/f"genesis-{arch}-{sector}",dest,"")
    cmd=base(arch,code,bank,iso)
    cmd[cmd.index("-smp")+1]="2"
    cmd[cmd.index("-cpu")+1]="max"
    cmd+=suffix[2:]
    assert "-nic" in cmd and cmd[cmd.index("-nic")+1]=="none"
    data=(root/"livraison-od-0240/corpus-native.bin").read_bytes()
    corpus=dest/"corpus"
    corpus.write_bytes(data)
    oracle=dest/"od"
    shutil.copy2(shutil.which("god"),oracle)
    assert digest(oracle.read_bytes())=="d2a6fc516ec0745eded51099914c5ed51fd006c9251a086b90bf914611ace71d"
    cases=json.loads(Path(__file__).with_name("od_cases.json").read_text())
    # Same signed ELF and kernel as the full AArch64/512 run. Exercise the
    # storage-dependent paths again, including the two-file boundary and pipe.
    if (arch,sector)==("aarch64",4096):
        full=json.loads((out/"run-aarch64-512-1/results.json").read_text())
        assert full["success"] and len(full["tests"])==len(cases)==110
        assert all(row["ok"] for row in full["tests"])
        assert full["kernel"]==digest((out/"kernel-aarch64").read_bytes())
        assert full["iso"]==digest(iso.read_bytes())
        assert full["packet"]==digest((out/"aarch64.nxp").read_bytes())
        cases=[cases[i-1] for i in (1,6,9,11,12,79,80,82)]
    results=[]
    for args,pipe in cases:
        if args==["--version"]:
            rc,stdout,stderr=0,b"od (NovaOS) 0.24.0\nMIT License. Written by NovaOS contributors.\n",b""
        else:
            proc=sp.run([oracle,*[corpus if x=="@input" else x for x in args]],input=data,capture_output=True,
                        timeout=5,env=dict(os.environ,LC_ALL="C"))
            rc,stdout,stderr=proc.returncode,proc.stdout,proc.stderr
        assert max(len(stdout),len(stderr))<=64
        command=("cat donnees.tsv | od " if pipe else "od ")+" ".join(
            "donnees.tsv" if x=="@input" else x for x in args)+("" if pipe or "@input" in args else " donnees.tsv")
        results.append(dict(command=command,status=rc,stdout=stdout.hex(),stderr=stderr.hex()))
    def hashes():
        return [digest(x.read_bytes()) for x in (disk,authority)]
    report=dict(arch=arch,sector=sector,tests=results,before=hashes(),kernel=digest((out/("kernel-"+arch)).read_bytes()),
                iso=digest(iso.read_bytes()),packet=digest((out/(arch+".nxp")).read_bytes()),success=False)
    with (dest/"guest.serial").open("xb") as trace,sp.Popen(cmd,env=env,stdin=sp.PIPE,stdout=sp.PIPE,
            stderr=sp.STDOUT,bufsize=0) as vm:
        try:
            term=Serial(vm,trace)
            term.expect(rb"nsh> ")
            assert term.command("cd /travail")[0]==0
            for i,row in enumerate(results,1):
                start=time.monotonic()
                assert term.command("session reauthentifier")[0]==0
                pos=term.offset
                term.submit(row["command"]+"; echo NXR_$?__FIN")
                status=term.expect(rb"NXR_(\d+)__FIN\r?\n")
                term.expect(rb"nsh> ")
                buf=bytes(term.data[pos:term.offset])
                frames={}
                for pid,fd,n,h in re.findall(rb"NXFLUX pid=(\d+) fd=([12]) octets=(\d+) prefixe=([0-9a-f]*)",buf):
                    assert len(bytes.fromhex(h.decode()))==int(n)<=64
                    part=frames.setdefault(pid,{})
                    assert fd not in part
                    part[fd]=h.decode()
                replies=[f for f in frames.values() if b"1" in f]
                assert int(status[1])==row["status"] and replies==[{b"1":row["stdout"],b"2":row["stderr"]}],(i,row,replies)
                row.update(ok=True,ms=round((time.monotonic()-start)*1000,3))
                if i%20==0:
                    print(arch,sector,i,flush=True)
            term.send(b"exit\n")
            term.expect(rb"absents=0x0 muets=0x0")
            report["success"]=True
        finally:
            if vm.poll() is None:
                vm.terminate()
            try:
                vm.wait(timeout=15)
            except sp.TimeoutExpired:
                vm.kill()
                vm.wait()
            report.update(after=hashes())
            (dest/"results.json").write_text(json.dumps(report,indent=2)+"\n")
    print(arch,sector,len(results),"OK",flush=True)
