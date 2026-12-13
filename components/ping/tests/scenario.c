// SPDX-License-Identifier: BSD-3-Clause
static unsigned short sequence;
static void print_seq(uint8_t *packet, int bytes) {
  (void)packet;
  (void)bytes;
  printf(" icmp_seq=%u", sequence);
}
// Arguments communs avec replay.rs. Temps en microsecondes.
int main(int argc, char **argv) {
  if (argc < 5)
    return 99;
  static struct ping_rts r;
  r.tmin = LONG_MAX;
  r.pipesize = -1;
  r.hostname = "127.0.0.1";
  r.datalen = atoi(argv[2]);
  r.timing = r.datalen >= 16;
  r.interval = 1000;
  r.deadline = atoi(argv[3]);
  r.npackets = atol(argv[4]);
  r.ident = -1;
  r.uid = 501;
  r.opt_rtt_precision = strchr(argv[1], '3') != NULL;
  r.opt_quiet = strchr(argv[1], 'q') != NULL;
  r.opt_flood = strchr(argv[1], 'f') != NULL;
  r.opt_adaptive = strchr(argv[1], 'A') != NULL;
  r.opt_verbose = strchr(argv[1], 'v') != NULL;
  if (r.opt_verbose)
    r.ident = htons(42);
  for (int i = 5; i < argc; i++) {
    unsigned long t;
    unsigned seq, len;
    switch (*argv[i]) {
    case 'S':
      t = strtoul(argv[i] + 1, NULL, 10);
      r.cur_time.tv_sec = t / 1000000;
      r.cur_time.tv_nsec = (t % 1000000) * 1000;
      advance_ntransmitted(&r);
      rcvd_clear(&r, r.ntransmitted);
      break;
    case 'E':
      r.nerrors++;
      break;
    case 'Q':
      status(&r);
      break;
    case 'R':
    case 'B': {
      if (sscanf(argv[i] + 1, "%u,%lu,%u", &seq, &t, &len) != 3 ||
          len > sizeof r.outpack)
        return 99;
      sequence = seq;
      struct timeval tv = {.tv_sec = t / 1000000, .tv_usec = t % 1000000};
      int muted =
          gather_statistics(&r, r.outpack, 8, len, seq, 64, *argv[i] == 'B',
                            &tv, "127.0.0.1", print_seq, 0, 0);
      if (!muted && !r.opt_flood)
        putchar('\n');
      break;
    }
    default:
      return 99;
    }
  }
  return finish(&r);
}
