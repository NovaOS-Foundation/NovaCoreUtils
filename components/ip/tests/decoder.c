// SPDX-License-Identifier: GPL-2.0-or-later
// No system read in this test. Simulate exhaustion only in this translation unit.
#include <stdlib.h>
#include <assert.h>
#include <errno.h>
#include <string.h>
#include <sys/types.h>
#include <sys/sysctl.h>
static unsigned calls;
static int fake(int *m, unsigned int l, void *b, size_t *n, void *v, size_t w) {
    assert(m && l==6 && !v && w==0);
    calls++;
    if (!b) { *n=16; return 0; }
    errno=ENOMEM;
    return -1;
}
#define sysctl fake
#include "../src/darwin.c"
static int observed;
int collect(void *ctx,const struct record *r) {
    assert(ctx && r->kind==4 && r->family==6 && r->addr[15]==1 && r->prefix==128);
    ++observed;
    return 0;
}
int main(void) {
    uint8_t input[sizeof(struct rt_msghdr)+sizeof(struct sockaddr_in6)]={0};
    struct rt_msghdr h={.rtm_msglen=sizeof input,.rtm_version=RTM_VERSION,
        .rtm_addrs=RTA_DST,.rtm_flags=RTF_UP|RTF_HOST|RTF_LLINFO};
    struct sockaddr_in6 address={.sin6_family=AF_INET6,.sin6_len=sizeof address,.sin6_addr=IN6ADDR_LOOPBACK_INIT};
    memcpy(input,&h,sizeof h);
    memcpy(input+sizeof h,&address,sizeof address);
    for(size_t n=1;n<sizeof input;n++) assert(decode(input,input,n,4)==EINVAL);
    assert(!decode(input,input,sizeof input,4) && observed==1);
    assert(!decode(input,input,sizeof input,5) && observed==1);
    input[sizeof h]=255;
    assert(decode(input,input,sizeof input,4)==EINVAL);
    input[0]=input[1]=0;
    assert(decode(input,input,sizeof input,4)==EINVAL);
    struct record r={.family=4};
    uint8_t m[8]={0,0,0,0,255,255,0,1};
    assert(netmask(&r,m,sizeof m)==EINVAL);
    assert(snapshot(input,4)==EAGAIN && calls==6);
}
