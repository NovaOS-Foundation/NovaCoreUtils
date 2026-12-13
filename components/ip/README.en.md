# ip for Apple Silicon macOS

[Local executable](/Users/thierry/SynologyDrive/Personnel/StudioProjects/OS-build/NovaCoreUtils/ip-iproute2/mac20261213/livraison/ip) · [French report](QUALIFICATION.md) · [Notices](NOTICE.md)

```sh
/Users/thierry/SynologyDrive/Personnel/StudioProjects/OS-build/NovaCoreUtils/ip-iproute2/mac20261213/livraison/ip link show dev lo0
/Users/thierry/SynologyDrive/Personnel/StudioProjects/OS-build/NovaCoreUtils/ip-iproute2/mac20261213/livraison/ip -4 address show dev lo0
/Users/thierry/SynologyDrive/Personnel/StudioProjects/OS-build/NovaCoreUtils/ip-iproute2/mac20261213/livraison/ip -6 address show dev lo0
/Users/thierry/SynologyDrive/Personnel/StudioProjects/OS-build/NovaCoreUtils/ip-iproute2/mac20261213/livraison/ip -j address show dev lo0
/Users/thierry/SynologyDrive/Personnel/StudioProjects/OS-build/NovaCoreUtils/ip-iproute2/mac20261213/livraison/ip -br link show dev lo0
```

Use the absolute path to avoid conflicts with an existing command. No installation, privileges, external executables or DNS are needed. The global usage string lists upstream syntax, including unavailable operations. Help exits with 255. Version output identifies the read-only Darwin profile.

The six partial read handlers are link, address, route, neighbor, maddress and stats. Use the actual interface name or ifN for index N. Use `link sh` for show. The shorter `link s` selects set and is rejected. Options include -4, -6, -j, -p, -o, -br, -d, -s, -h, -iec, -N and -color. Fields depend on the object and mode. Numeric CIDR filters include address to, route root, match and exact. Routes default to IPv4. Use `-6 route show` or `route show table all` as appropriate. Neighbor get filters the existing cache and requires a device. Only 127.0.0.1 and ::1 are accepted for route get. All equal longest matching usable loopback paths are retained with a snapshot label.

Darwin getifaddrs provides names, indexes, flags, MTU in bytes, actual link addresses, IPv4/IPv6, peer or broadcast and masks in bits. Brief UP reflects the administrative flag. Scope is inferred from address classes or routing flags. NET_RT_IFLIST2 provides unsigned 64-bit byte, packet, error, drop, collision and multicast counters. NET_RT_DUMP provides destinations, masks, gateway flags, route MTU and LLINFO records. Group memberships come from getifmaddrs. No Linux lifetimes, table numbers, weights or NUD states are invented. Missing fields are omitted. An empty compact JSON result is [] with status 0. A failed read returns a diagnostic and nonzero status. Independent snapshots may race.

Use `-batch -` or a private regular file. Each line contains an object and arguments. Line continuations, comments and quoted words are accepted. Each successful JSON command emits a separate array. The -force flag continues past command refusals with a failing final status. Malformed input stops processing. Limits are 511 words per command, 1 MiB per logical line and three attempts for a growing sysctl table. Allocation failures are checked for native snapshots. Process-wide allocation failure during formatting can still abort.

Follow the build and replay commands in [README.md](README.md) with fresh private directories. The build uses clang and rustc with one code generation unit. The test bench separately needs Python, GnuPG, xz and Apple reference utilities. The upstream test scripts are never executed. [linux-reference.sh](tests/linux-reference.sh) is for an already authorized isolated Linux lab with the verified tarball and a fresh output directory. Never pass the candidate refusal corpus to upstream ip.

Both native builds had SHA-256 `e7d3e601dc536158cdcd3032b37c6b8b974f4d0667cb6b5b2a16f6b40a531958`. The 34 real read cases passed before and after cleanup. Of 247 canonical top-level entries, 24 provide partial reads, one is help and 222 are declined. The offline model exercised 60 transitions including 17 errors. The candidate rejected all 60. The instrumented frontend differed on 80 of 308 probes. There was no intact Linux reference, leaving 744 paired runs blocked. Full parity remains unverified. See [matrix](results/matrix.json), [coverage](results/coverage.json) and [verdicts](results/cases.jsonl).
