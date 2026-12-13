// SPDX-License-Identifier: BSD-3-Clause
#define __APPLE_USE_RFC_3542
#include <arpa/inet.h>
#include <errno.h>
#include <fcntl.h>
#include <net/if.h>
#include <netdb.h>
#include <netinet/in.h>
#include <netinet/ip.h>
#include <poll.h>
#include <signal.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <sys/time.h>
#include <unistd.h>

double parse_decimal(const char *p, size_t *end, int *range) {
  char *tail;
  errno = 0;
  double x = strtod(p, &tail);
  *range = errno;
  *end = (size_t)(tail - p);
  return x;
}
int parse_bits(const char *p, int *valid) {
  char *tail;
  int hex = p[0] == '0' && (p[1] == 'x' || p[1] == 'X');
  int x = (int)strtol(p + (hex ? 2 : 0), &tail, hex ? 16 : 10);
  *valid = !*tail;
  return x;
}
static volatile sig_atomic_t done, snapshot;
static void handle(int sig) {
  if (sig == SIGQUIT)
    snapshot = 1;
  else
    done = 1;
}
int signals_init(void) {
  struct sigaction action = {.sa_handler = handle};
  sigemptyset(&action.sa_mask);
  if (sigaction(SIGQUIT, &action, NULL) || sigaction(SIGINT, &action, NULL) ||
      sigaction(SIGALRM, &action, NULL))
    return -1;
  action.sa_handler = SIG_DFL;
  return sigaction(SIGPIPE, &action, NULL);
}
int interrupted(void) {
  if (done)
    return 1;
  if (snapshot) {
    snapshot = 0;
    return 2;
  }
  return 0;
}
static socklen_t address(struct sockaddr_storage *storage, int six,
                         const uint8_t *ip, unsigned scope) {
  memset(storage, 0, sizeof(*storage));
  if (six) {
    struct sockaddr_in6 *a = (void *)storage;
    a->sin6_len = sizeof *a;
    a->sin6_family = AF_INET6;
    a->sin6_scope_id = scope;
    memcpy(&a->sin6_addr, ip, 16);
    return sizeof *a;
  }
  struct sockaddr_in *a = (void *)storage;
  a->sin_len = sizeof *a;
  a->sin_family = AF_INET;
  memcpy(&a->sin_addr, ip, 4);
  return sizeof *a;
}
int reverse_name(int six, const uint8_t *ip, unsigned scope, char *out,
                 socklen_t size) {
  struct sockaddr_storage a;
  socklen_t n = address(&a, six, ip, scope);
  return getnameinfo((void *)&a, n, out, size, NULL, 0, NI_NAMEREQD);
}
int echo_socket(int six) {
  return socket(six ? AF_INET6 : AF_INET, SOCK_DGRAM,
                six ? IPPROTO_ICMPV6 : IPPROTO_ICMP);
}
int configure(int fd, int six, const char *flags, unsigned iface, int ttl,
              int tos, int snd, int df, const uint8_t *options,
              socklen_t length) {
  int on = 1, off = 0, level = six ? IPPROTO_IPV6 : IPPROTO_IP;
  unsigned char byte = 0;
#define SET(l, k, x)                                                           \
  do {                                                                         \
    if (setsockopt(fd, l, k, &(x), sizeof(x)) < 0)                             \
      return -1;                                                               \
  } while (0)
  if (iface)
    SET(level, six ? IPV6_BOUND_IF : IP_BOUND_IF, iface);
  if (strchr(flags, 'r'))
    SET(SOL_SOCKET, SO_DONTROUTE, on);
  if (strchr(flags, 'd'))
    SET(SOL_SOCKET, SO_DEBUG, on);
  if (strchr(flags, 'b'))
    SET(SOL_SOCKET, SO_BROADCAST, on);
  if (strchr(flags, 'L')) {
    if (six)
      SET(level, IPV6_MULTICAST_LOOP, off);
    else
      SET(level, IP_MULTICAST_LOOP, byte);
  }
  if (ttl >= 0) {
    byte = (unsigned char)ttl;
    if (six)
      SET(level, IPV6_MULTICAST_HOPS, ttl);
    else
      SET(level, IP_MULTICAST_TTL, byte);
    SET(level, six ? IPV6_UNICAST_HOPS : IP_TTL, ttl);
  }
  if (tos)
    SET(level, six ? IPV6_TCLASS : IP_TOS, tos);
  if (snd)
    SET(SOL_SOCKET, SO_SNDBUF, snd);
  if (df >= 0 && setsockopt(fd, level, six ? IPV6_DONTFRAG : IP_DONTFRAG, &df,
                            sizeof df) < 0)
    return -2;
  if (length && setsockopt(fd, level, IP_OPTIONS, options, length) < 0)
    return -1;
  if (six)
    SET(level, IPV6_RECVHOPLIMIT, on);
  if (!strchr(flags, 'U'))
    SET(SOL_SOCKET, SO_TIMESTAMP, on);
#undef SET
  return fcntl(fd, F_SETFL, O_NONBLOCK);
}
int select_source(int fd, int six, unsigned iface, const uint8_t *dst,
                  unsigned scope, uint8_t *src, int explicit_source, int sticky,
                  int connected) {
  struct sockaddr_storage a, b;
  socklen_t len = address(&a, six, dst, scope);
  if (!explicit_source && (iface || sticky)) {
    // La sélection de route ne transmet aucun datagramme.
    int probe = echo_socket(six);
    if (probe < 0)
      return -1;
    socklen_t n = sizeof b;
    int failed = (iface && setsockopt(probe, six ? IPPROTO_IPV6 : IPPROTO_IP,
                                      six ? IPV6_BOUND_IF : IP_BOUND_IF, &iface,
                                      sizeof iface) < 0) ||
                 connect(probe, (void *)&a, len) < 0 ||
                 getsockname(probe, (void *)&b, &n) < 0;
    int saved = errno;
    close(probe);
    if (failed) {
      errno = saved;
      return -1;
    }
    if (six)
      memcpy(src, &((struct sockaddr_in6 *)(void *)&b)->sin6_addr, 16);
    else
      memcpy(src, &((struct sockaddr_in *)(void *)&b)->sin_addr, 4);
  }
  if (explicit_source || sticky) {
    socklen_t n = address(&b, six, src, six && src[0] == 0xfe ? iface : 0);
    if (bind(fd, (void *)&b, n) < 0)
      return -1;
  }
  return connected ? connect(fd, (void *)&a, len) : 0;
}
ssize_t send_echo(int fd, int six, const uint8_t *dst, unsigned scope,
                  int connected, const uint8_t *data, size_t size) {
  if (connected)
    return send(fd, data, size, 0);
  struct sockaddr_storage a;
  socklen_t len = address(&a, six, dst, scope);
  return sendto(fd, data, size, 0, (void *)&a, len);
}
ssize_t receive_echo(int fd, int six, uint8_t *data, size_t size, int wait,
                     int *ttl, uint8_t *peer, uint64_t *stamp) {
  struct pollfd p = {.fd = fd, .events = POLLIN};
  int ready = poll(&p, 1, wait);
  if (ready < 0 && errno == EINTR)
    return 0;
  if (ready <= 0)
    return ready;
  struct sockaddr_storage from = {0};
  struct iovec vec = {data, size};
  union {
    struct cmsghdr align;
    unsigned char bytes[512];
  } controls;
  struct msghdr m = {.msg_name = &from,
                     .msg_namelen = sizeof from,
                     .msg_iov = &vec,
                     .msg_iovlen = 1,
                     .msg_control = controls.bytes,
                     .msg_controllen = sizeof controls};
  ssize_t n = recvmsg(fd, &m, 0);
  if (n < 0 && (errno == EAGAIN || errno == EINTR))
    return 0;
  if (n <= 0)
    return n;
  if (m.msg_flags & (MSG_TRUNC | MSG_CTRUNC))
    return 0;
  if (six) {
    if (from.ss_family != AF_INET6 ||
        m.msg_namelen < sizeof(struct sockaddr_in6))
      return 0;
    memcpy(peer, &((struct sockaddr_in6 *)(void *)&from)->sin6_addr, 16);
  } else {
    if (from.ss_family != AF_INET || m.msg_namelen < sizeof(struct sockaddr_in))
      return 0;
    memcpy(peer, &((struct sockaddr_in *)(void *)&from)->sin_addr, 4);
  }
  for (struct cmsghdr *c = CMSG_FIRSTHDR(&m); c; c = CMSG_NXTHDR(&m, c)) {
    if (c->cmsg_level == IPPROTO_IPV6 && c->cmsg_type == IPV6_HOPLIMIT &&
        c->cmsg_len >= CMSG_LEN(sizeof *ttl))
      memcpy(ttl, CMSG_DATA(c), sizeof *ttl);
    if (c->cmsg_level == SOL_SOCKET && c->cmsg_type == SCM_TIMESTAMP &&
        c->cmsg_len >= CMSG_LEN(sizeof(struct timeval))) {
      struct timeval t;
      memcpy(&t, CMSG_DATA(c), sizeof t);
      if (t.tv_sec >= 0 && t.tv_usec >= 0 && t.tv_usec < 1000000)
        *stamp = (uint64_t)t.tv_sec * 1000000 + (uint64_t)t.tv_usec;
    }
  }
  return n;
}
