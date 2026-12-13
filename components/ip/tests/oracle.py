#!/usr/bin/env python3
"""Build a test-only, offline instrument from the locked iproute2 release."""
from pathlib import Path
import hashlib,json,re,sys,subprocess
root=Path(__file__).resolve().parents[1]
src,out=map(Path,sys.argv[1:])
out.mkdir()
locked=json.loads((root/'upstream/files.json').read_text())
def read(name):
    data=(src/name).read_bytes()
    assert hashlib.sha256(data).hexdigest()==locked[name][0],name
    return data.decode()

ip=read('ip/ip.c')
utils=read('lib/utils.c')
def extract(text,name):
    return re.search(r'^(?:static )?(?:void|bool|int|ssize_t) '+name+r'\([^;{]+?\)\s*\{.*?^\}',text,re.M|re.S)[0]
pre=r'''
#include <stdio.h>
#include <stdlib.h>
#include <stdbool.h>
#include <errno.h>
#include <string.h>
#include <limits.h>
#include <arpa/inet.h>
#include <unistd.h>
#define AF_PACKET 1001
#define AF_MPLS 1002
#define AF_BRIDGE 1003
#define MAX_ARGS 512
#define LIBDIR "/unused"
#define NEXT_ARG() do { argv++; if (--argc <= 0) incomplete_command(); } while(0)
typedef unsigned int __u32;
typedef struct { __u32 data[4]; } inet_prefix;
enum { COLOR_OPT_NEVER, COLOR_OPT_AUTO, COLOR_OPT_ALWAYS };
int cmdlineno,pretty,numeric,rcvbuf,human_readable,use_iec,resolve_hosts,timestamp_short;
const char *_SL_;
struct rtnl_handle { int fd; };
#define drop_cap() ((void)0)
#define rtnl_open(a,b) 0
#define rtnl_set_strict_dump(h) ((void)0)
#define rtnl_close(h) ((void)0)
#define netns_switch(n) -1
#define get_libbpf_version() NULL
#define default_color_opt() COLOR_OPT_NEVER
#define check_enable_color(a,b) ((void)0)
#define strdupa(s) strcpy(__builtin_alloca(strlen(s)+1),s)
#define strchrnul(s,c) ((s)+strcspn((s),"="))
'''
parts=[pre,read('include/version.h')]
for name in 'matches missarg invarg incomplete_command get_unsigned read_family getcmdline makeargs do_batch inet_addr_match'.split():
    parts.append(extract(utils,name))
parts.append(extract(read('lib/color.c'),'matches_color'))
for fun in sorted(set(re.findall(r'\{\s*"\w+",\s*(do_\w+)\s*\}',ip))-{'do_help'}):
    parts.append('static int '+fun+'(int c,char **v){puts("'+fun+'");return 0;}')
parts.append(ip[ip.index('int preferred_family'):].replace('int main(', 'int frontend('))
parts.append(read('lib/json_writer.c').replace('<malloc.h>','<stdlib.h>'))
(out/'json_writer.h').write_text(read('include/json_writer.h'))
parts.append(r'''
int main(int argc,char **argv) {
    if (argc!=3 || strcmp(argv[1],"@fixture")) return frontend(argc,argv);
    json_writer_t *j=jsonw_new(stdout);
    jsonw_pretty(j,atoi(argv[2]));
    jsonw_start_array(j);
    char name[16],ip[64],net[64],mac[64];
    unsigned width;
    while(scanf("%15s %63s %63s %u %63s",name,ip,net,&width,mac)==5) {
        inet_prefix addr={0},prefix={0};
        int af=strchr(ip,':')?AF_INET6:AF_INET;
        if(width>(af==AF_INET?32:128) || inet_pton(af,ip,&addr.data)!=1 ||
           inet_pton(af,net,&prefix.data)!=1) return 2;
        if(inet_addr_match(&addr,&prefix,width)) continue;
        jsonw_start_object(j);
        jsonw_string_field(j,"dst",ip);
        jsonw_string_field(j,"dev",name);
        if(strcmp(mac,"-")) jsonw_string_field(j,"lladdr",mac);
        jsonw_end_object(j);
    }
    jsonw_end_array(j);
    jsonw_destroy(&j);
    return 0;
}
''')
(out/'offline.c').write_text('\n'.join(parts))
subprocess.run(['clang','-O1','-std=gnu17',str(out/'offline.c'),'-o',str(out/'ip')],check=True)
