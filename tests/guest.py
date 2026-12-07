# SPDX-License-Identifier: MIT
import os, shutil, subprocess as sp, json, time, hashlib, sys

def digest(data):
    return hashlib.sha256(data).hexdigest()

def base(arch,code,bank,iso):
    argv = ["qemu-system-"+arch,"-accel","tcg","-m","384","-smp","1","-nic","none","-no-reboot",
            "-drive",f"if=pflash,unit=0,format=raw,readonly=on,file={code}",
            "-drive",f"if=pflash,unit=1,format=raw,file={bank}"]
    if arch=="aarch64":
        argv += ["-machine","virt,gic-version=2","-cpu","cortex-a72","-device","ramfb",
                 "-device","virtio-scsi-pci","-drive",f"if=none,id=cd,file={iso},format=raw,readonly=on,media=cdrom",
                 "-device","scsi-cd,drive=cd,bootindex=1"]
    else:
        argv += ["-machine","q35,smm=on","-cpu","max","-vga","std","-global",
                 "driver=cfi.pflash01,property=secure,value=on","-cdrom",str(iso),"-boot","order=d"]
    return argv

def run_guest(arch,sector,code,bank,attempt,out,root):
    import cli, bloc_qemu
    label = f"{arch}-{sector}-{attempt}"
    image = out/(label+".raw")
    shutil.copyfile(out/f"{arch}-{sector}.raw",image)
    iso = out/(arch+".iso")
    def machine(a,s,i,test,**opts):
        assert (a,s,i,test)==(arch,sector,image,True) and not opts
        argv=base(arch,code,bank,iso)
        return argv+bloc_qemu.command(a,s,i,controls=["-display","none","-monitor","none","-serial","stdio"])[2:],os.environ.copy()
    cli.machine=machine
    (root/"build").mkdir(exist_ok=True)
    result={"arch":arch,"sector":sector,"ms":{},"before":cli.verify_image(image,sector)}
    with cli.Terminal(arch,sector,image,label,test=True) as t:
        t.until(b"nsh> ",timeout=100)
        result["boot_ms"]=round((time.monotonic()-t.start)*1000,2)
        for command,expected,status in [
            ("pwd","\r\n/\r\n",0),("ls","documents",0),("cat documents/exemple.txt","\r\nNovaOS\r\n",0),
            ("head -n 1 documents/exemple.txt","NovaOS",0),("tail -n 1 documents/exemple.txt","NovaOS",0),
            ("wc -c documents/exemple.txt","7 documents/exemple.txt",0),("more documents/exemple.txt","NovaOS",0),
            ("mkdir dossier","",0),("mkdir dossier","",27),("touch dossier/vide","",0),
            ("cp documents/exemple.txt dossier/a","",0),("mv dossier/a dossier/b","",0),
            ("cat dossier/b","\r\nNovaOS\r\n",0),("rm dossier/b","",0),("rm dossier/vide","",0),
            ("rmdir dossier","",0),("od --version; echo retour=$?","retour=127",None),("cut --version; echo retour=$?","retour=127",None)]:
            dt=t.line(command,has=[expected]+(["commande inconnue"] if status is None else []),status=None if status is None else f"sortie {status}")
            result["ms"][command+" #"+str(status)] = round(dt,3)
        result["qemu_rss_kib"]=int(sp.check_output(["ps","-o","rss=","-p",str(t.vm.pid)]))
        t.exit()
    result["after"]=cli.verify_image(image,sector)
    assert result["after"]>result["before"]
    result["serial_sha256"]=digest(t.archive.read_bytes())
    (out/(label+".json")).write_text(json.dumps(result,indent=2)+"\n")
    print(label,"OK",flush=True)
