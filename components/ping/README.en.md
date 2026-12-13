# ping for Apple Silicon macOS

[French guide and complete commands](README.md) · [Evidence](QUALIFICATION.md) · [Credits and license](NOTICE.md) · [Cases](results/cases.tsv)

Run from the delivery directory as a regular user.

```sh
./ping -4 -n -c 3 127.0.0.1
./ping -6 -n -c 3 ::1
```

Use Ctrl+C for a final report and Ctrl+\ for a snapshot. `-c` sets the count, `-i` the interval, `-w` the integer deadline and `-W` the wait when there have been no replies. Zero wait may be unlimited. `-n` disables reverse lookup. `-3` retains microseconds. Payloads below 16 bytes have no RTT. Success returns 0. No replies or an unmet deadline count returns 1. General usage errors return 2. Some numeric errors return 1. Help describes the pinned reference and includes unsupported features.

## Rebuild and check

Use an empty lot and the shell environment in [Reconstruction](README.md#reconstruction). From this directory run `sh tests/build_pair.sh` with Apple Clang and rustc on ARM64. The build is sequential and has no Cargo downloads. It checks both binaries, dynamic libraries, UUIDs and startup. The private laboratory steps in the French guide use Python 3, GnuPG and the pinned inputs. They require no external network. The only live test destinations are 127.0.0.1 and ::1. The delivered program can resolve names.

Use `python3 tests/verify.py "$A/qualification" "$B/livraison/ping"` to check the retained evidence. The index maps each case to raw stream digests. Use `python3 tests/show.py "$A/qualification" live-0 candidate stdout` to read a stream. The verifier checks negative controls including a missing option, a changed status, a lost byte and an incorrect statistic.

## Scope of the December 13, 2026 run

The binary was built twice with SHA-256 `a01183a34459441436aa026dcaeb9fe979f8191a0a135e4e968347100033a009`. The two builds were identical. The inventory includes all 40 declared option characters and 780 unordered pairs tested without a destination. Of 1,142 planned scenarios, 1,130 ran. Instrumented upstream C on Darwin matched in 1,024 of 1,050 comparisons, including all 57 deterministic engine cases. The 26 differences affected stderr from argument parsing and range errors. Another 80 cases had no comparable reference and 12 live modes were excluded. The isolated Linux reference was unavailable. No strict Linux parity claim is supported.

There were 38 successful live checks out of 41. The kernel refused three IPv6 DONTFRAG requests. Linux marks, flow label management, NI queries, raw identifier zero, source routing and some MTU policies are unavailable. Route and timestamp formatting, DNS, send errors, partial packets, locale effects and advanced modes have limited coverage. The 16-bit sequence window grows to 65,536 entries. Short payloads cannot disambiguate generations on wrap. IPv4 and IPv6 payload limits follow the upstream header budgets. Peak resident memory for a single loopback echo was 2,211,840 bytes per process. A future NovaOS port would require a separately approved NovaNet socket, resolver, control-message, clock and signal interface. No such integration is included.
