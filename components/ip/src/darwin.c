// SPDX-License-Identifier: GPL-2.0-or-later
// Native layouts stay on the SDK side of the boundary. All buffers are local.
#include <sys/types.h>
#include <sys/socket.h>
#include <sys/sysctl.h>
#include <net/if.h>
#include <net/if_dl.h>
#include <net/route.h>
#include <netinet/in.h>
#include <ifaddrs.h>
#include <errno.h>
#include <stdint.h>
#include <stddef.h>
#include <stdlib.h>
#include <string.h>

struct record {
    uint64_t counters[10];
    uint32_t kind, index, flags, mtu, type, family, prefix, aux, len;
    uint8_t addr[16], other[16], bytes[256], name[IFNAMSIZ];
};
_Static_assert(IFNAMSIZ == 16 && sizeof(struct record) == 424, "record ABI");
extern int collect(void *, const struct record *);

static int link_bytes(struct record *r, const uint8_t *p, size_t n) {
    const size_t start = offsetof(struct sockaddr_dl, sdl_data);
    if (n < start || p[1] != AF_LINK) return EINVAL;
    struct sockaddr_dl dl = {0};
    memcpy(&dl, p, start);
    if (start + dl.sdl_nlen + dl.sdl_alen > n) return EINVAL;
    r->len = dl.sdl_alen;
    memcpy(r->bytes, p + start + dl.sdl_nlen, r->len);
    if (!r->index) r->index = dl.sdl_index;
    r->type = dl.sdl_type;
    return 0;
}

static int ip_bytes(uint8_t *out, const uint8_t *p, size_t n, unsigned family) {
    const size_t offset = family == 4 ? offsetof(struct sockaddr_in, sin_addr)
                                      : offsetof(struct sockaddr_in6, sin6_addr);
    const size_t size = family == 4 ? 4 : 16;
    if (n < offset + size || p[1] != (family == 4 ? AF_INET : AF_INET6)) return EINVAL;
    memcpy(out, p + offset, size);
    // KAME stores the link index in the second word for scoped addresses.
    if (family == 6 && ((out[0] == 0xfe && (out[1] & 0xc0) == 0x80) ||
        (out[0] == 0xff && (out[1] & 15) <= 2))) out[2] = out[3] = 0;
    return 0;
}

// A BSD routing mask can be abbreviated down to a zero-length sockaddr.
static int netmask(struct record *r, const uint8_t *p, size_t n) {
    const size_t off = r->family == 4 ? offsetof(struct sockaddr_in, sin_addr)
                                       : offsetof(struct sockaddr_in6, sin6_addr);
    const size_t width = r->family == 4 ? 4 : 16;
    int zero = 0;
    for (size_t j = 0; j < width && off + j < n; ++j) {
        for (int bit = 128; bit; bit >>= 1) {
            if (!(p[off + j] & bit)) zero = 1;
            else if (zero) return EINVAL;
            else ++r->prefix;
        }
    }
    return 0;
}

static int interfaces(void *ctx) {
    struct ifaddrs *list = NULL;
    if (getifaddrs(&list) != 0) return errno;
    int rc = 0;
    for (const struct ifaddrs *i = list; i && !rc; i = i->ifa_next) {
        const struct sockaddr *a = i->ifa_addr;
        if (!a) continue;
        if (a->sa_len < 2 || !i->ifa_name) { rc = EINVAL; break; }
        struct record r = {.flags = i->ifa_flags};
        if (strlcpy((char *)r.name, i->ifa_name, sizeof r.name) >= sizeof r.name) {
            rc = EOVERFLOW; break;
        }
        if (a->sa_family == AF_LINK) {
            r.kind = 1;
            rc = link_bytes(&r, (const uint8_t *)a, a->sa_len);
            if (i->ifa_data) {
                struct if_data d;
                memcpy(&d, i->ifa_data, sizeof d);
                r.mtu = d.ifi_mtu;
                r.aux = 1;
            }
        } else if (a->sa_family == AF_INET || a->sa_family == AF_INET6) {
            r.kind = 2;
            r.family = a->sa_family == AF_INET ? 4 : 6;
            rc = ip_bytes(r.addr, (const uint8_t *)a, a->sa_len, r.family);
            const struct sockaddr *m = i->ifa_netmask, *dst = i->ifa_dstaddr;
            if (!m) r.prefix = UINT32_MAX;
            else if (!rc) rc = netmask(&r, (const uint8_t *)m, m->sa_len);
            if (!rc && dst && dst->sa_len >= 2 && dst->sa_family == a->sa_family &&
                (r.flags & (IFF_POINTOPOINT | IFF_BROADCAST))) {
                r.aux = r.flags & IFF_POINTOPOINT ? 1 : 2;
                rc = ip_bytes(r.other, (const uint8_t *)dst, dst->sa_len, r.family);
            }
        } else continue;
        if (!rc) rc = collect(ctx, &r);
    }
    freeifaddrs(list);
    return rc;
}

static int memberships(void *ctx) {
    struct ifmaddrs *list = NULL;
    if (getifmaddrs(&list) != 0) return errno;
    int rc = 0;
    for (const struct ifmaddrs *i = list; i && !rc; i = i->ifma_next) {
        const struct sockaddr *s = i->ifma_name, *a = i->ifma_addr;
        if (!s || !a || a->sa_len < 2) { rc = EINVAL; break; }
        struct record r = {.kind = 6};
        rc = link_bytes(&r, (const uint8_t *)s, s->sa_len);
        if (rc) break;
        r.len = 0;
        if (a->sa_family == AF_LINK) rc = link_bytes(&r, (const uint8_t *)a, a->sa_len);
        else if (a->sa_family == AF_INET || a->sa_family == AF_INET6) {
            r.family = a->sa_family == AF_INET ? 4 : 6;
            rc = ip_bytes(r.addr, (const uint8_t *)a, a->sa_len, r.family);
        } else continue;
        if (!rc) rc = collect(ctx, &r);
    }
    freeifmaddrs(list);
    return rc;
}

static int route_row(void *ctx, const uint8_t *p, size_t n, int neighbors) {
    struct rt_msghdr h;
    if (n < sizeof h) return EINVAL;
    memcpy(&h, p, sizeof h);
    // LLINFO also marks host routes on loopback. Keep the route view
    // complete and require a link-layer gateway for the cache view.
    if (neighbors && !(h.rtm_flags & RTF_LLINFO)) return 0;
    size_t off = sizeof h;
    const uint8_t *sa[RTAX_MAX] = {0};
    for (unsigned j = 0; j < RTAX_MAX; ++j) {
        if (!(h.rtm_addrs & (1u << j))) continue;
        if (off >= n) return EINVAL;
        size_t len = p[off];
        // Darwin routing messages use 32-bit alignment even on LP64.
        size_t advance = len ? (len + 3u) & ~(size_t)3 : 4;
        if (advance > n - off) return EINVAL;
        sa[j] = p + off;
        off += advance;
    }
    const uint8_t *d = sa[RTAX_DST], *g = sa[RTAX_GATEWAY], *m = sa[RTAX_NETMASK];
    if (!d || d[0] < 2) return EINVAL;
    if (neighbors && (!g || g[0] < 2 || g[1] != AF_LINK ||
        h.rtm_flags & (RTF_LOCAL | RTF_BROADCAST | RTF_MULTICAST))) return 0;
    if (d[1] != AF_INET && d[1] != AF_INET6) return 0;
    struct record r = {.kind = neighbors ? 5 : 4, .index = h.rtm_index,
        .flags = h.rtm_flags, .family = d[1] == AF_INET ? 4 : 6, .mtu = h.rtm_rmx.rmx_mtu};
    if (ip_bytes(r.addr, d, d[0], r.family)) return EINVAL;
    if (h.rtm_flags & RTF_HOST) r.prefix = r.family == 4 ? 32 : 128;
    else if (!m) r.prefix = UINT32_MAX;
    else if (netmask(&r, m, m[0])) return EINVAL;
    if (g && g[0] >= 2) {
        if (neighbors && g[1] == AF_LINK) {
            if (link_bytes(&r, g, g[0])) return EINVAL;
        } else if (!neighbors && (h.rtm_flags & RTF_GATEWAY) && g[1] == d[1]) {
            if (ip_bytes(r.other, g, g[0], r.family)) return EINVAL;
            r.aux = 1;
        }
    }
    return collect(ctx, &r);
}

static int decode(void *ctx, const uint8_t *p, size_t n, int mode) {
    while (n) {
        uint16_t len;
        if (n < 4) return EINVAL;
        memcpy(&len, p, sizeof len);
        if (len < 4 || len > n || p[2] != RTM_VERSION) return EINVAL;
        int rc = 0;
        if (mode == 3 && p[3] == RTM_IFINFO2) {
            struct if_msghdr2 h;
            if (len < sizeof h) return EINVAL;
            memcpy(&h, p, sizeof h);
            const struct if_data64 *s = &h.ifm_data;
            struct record r = {.kind = 3, .index = h.ifm_index,
                .counters = {s->ifi_ibytes, s->ifi_ipackets, s->ifi_ierrors, s->ifi_iqdrops,
                s->ifi_imcasts, s->ifi_obytes, s->ifi_opackets, s->ifi_oerrors,
                s->ifi_collisions, s->ifi_omcasts}};
            if (!(h.ifm_addrs & RTA_IFP) || len == sizeof h) return EINVAL;
            const uint8_t *dl = p + sizeof h;
            if (*dl > len - sizeof h || link_bytes(&r, dl, *dl)) return EINVAL;
            size_t namesize = dl[offsetof(struct sockaddr_dl, sdl_nlen)];
            if (!namesize || namesize >= IFNAMSIZ) return EINVAL;
            memcpy(r.name, dl + offsetof(struct sockaddr_dl, sdl_data), namesize);
            rc = collect(ctx, &r);
        } else if (mode != 3) rc = route_row(ctx, p, len, mode == 5);
        if (rc) return rc;
        n -= len;
        p += len;
    }
    return 0;
}

int snapshot(void *ctx, int mode) {
    if (mode == 1) return interfaces(ctx);
    if (mode == 6) return memberships(ctx);
    if (mode < 3 || mode > 5) return EINVAL;
    int mib[] = {CTL_NET, PF_ROUTE, 0, 0, mode == 3 ? NET_RT_IFLIST2 : NET_RT_DUMP, 0};
    // Retry a growing table at most three times, then report a partial read as failure.
    for (unsigned i = 0; i < 3; ++i) {
        size_t n = 0;
        if (sysctl(mib, 6, NULL, &n, NULL, 0)) return errno;
        if (!n) return 0;
        if (n > PTRDIFF_MAX) return EOVERFLOW;
        void *buf = malloc(n);
        if (!buf) return ENOMEM;
        size_t used = n;
        int ok = sysctl(mib, 6, buf, &used, NULL, 0);
        int rc = ok ? errno : (used > n ? EOVERFLOW : decode(ctx, buf, used, mode));
        free(buf);
        if (!ok || rc != ENOMEM) return rc;
    }
    return EAGAIN;
}
