# Lot 01 · Qualification on 7–8 December 2026

[Français](README.md) · [Measurements](../benchmarks/README.md) · [Procedure](../docs/reproduction.en.md) · [Mapping](../provenance/README.en.md)

## Verified scope

NovaOS input `e13e51375bcefc0087fc3c4ce2d5f9cb3c6596d9`. The extraction separates thirteen ordinary commands from ports. The monorepo remains authoritative pending engineering approval. No other component migrated.

| Check | Result and scope |
|---|---|
| Publication history | 30 projections, 191 distinct projected commits before delivery tooling. Per-branch traversal checked 1,042 commit metadata records and 37,087 file entries. Shared ancestors count more than once in those totals. |
| Reconstruction | All 29 secondary projections reassembled in disposable directories. This verifies selected files. Other ports remain unqualified by this check. |
| Guest integration | Q35 x86_64 and ArmVirt AArch64 GICv2 under TCG, P9 sectors 512 and 4,096. All thirteen commands passed on all four profiles. Includes existing-directory rejection, read after copy and move, session shutdown and independent host P9 verification including recovery of a content fixture. |
| Ordinary admission | All four sessions reported unknown OD and CUT with status 127. No EXEC_TICKET, new role or delegation change. |
| Contracts | 48 selectors. Generator checked at build time. ABI, kernel, shell and nova-system files compared against the source pin. No capability expansion introduced. This check does not exercise each syscall. |
| Darwin ARM64 | Extracted OD matched GNU 9.12 on 1,621 differential cases. Separate fault tests below. |
| Initial CUT | 1,998/1,998 on Darwin with the initial harness. Both delivery manifests checked. No fresh signed native CUT execution. |
| Adapted CUT | 1,992/1,998 with the historical predicate. Six differences concern the missing literal “Syntaxe” in the revised French layout, across two options and three locales. Help remains in French. Exact main text across two builds, six locales and two options matched 24/24. The original failure remains recorded. |
| Signed OD | 338 successful executions. All 110 cases passed on x86_64/P9-512, x86_64/P9-4096 and AArch64/P9-512. Eight targeted cases passed on AArch64/P9-4096 after checking identical ARM kernel, ISO and packet hashes. The remaining 102 cases were not rerun on that geometry. |
| Laboratory firmware | Exclusive lock. One temporary inactive copy per architecture per campaign. PK, KEK, db and dbx checked around each boot, variable journal checked, copies removed and originals compared. No writes to original stores. |

### Issues encountered

The first Q35 check expected 127 in the immediate nsh response. The shell prints a diagnostic and preserves status in `$?`. The harness now reads it before any other operation and requires both observations. The first attempt remains recorded as a harness failure. The retry used the same controlled copy.

Cargo detected nested workspace roots. The standalone manifest excludes the historical workspaces under the temporary bridge. The historical adapted CUT lock omits nova-system. The offline replacement is confined to the recipe. Original sources and locks remain unchanged.

### Reproducibility and limits

[builds.json](builds.json) records digests by architecture. All thirteen standalone ELFs match across four builds. The two tested assembly kernels and their commands matched repeat builds at the same path. A second fixed-path pair confirms that property. Moving the build can change historical assembly and port bytes. Arbitrary paths and toolchains are outside this guarantee.

The `kernels` array lists tested assembly, monorepo reference and two fixed-path rebuilds. Each `variants` array lists the compared pair and a replay at another location. `integrated` identifies guest ELFs, `reference` the control and `fixed` the second pair. Only 7 standalone AArch64 ELFs and 3 standalone x86_64 ELFs are identical to the corresponding tested assembly files. Guest results cover the extracted sources assembled with the historical builder. Distinct standalone binaries have no individual execution claim.

The five Darwin suites retain three historical differences from GNU 9.12. Those differential assertions still fail. Nova preserves all initialised data with closed descriptor masks 1 and 5. With -j1 on a directory followed by a file both tools return 1 with identical diagnostics. An independent check decodes every octal word and verifies all 32,768 bytes and addresses from Nova. GNU terminates early. See the [earlier report](https://github.com/NaviStorm/NovaOS/blob/dd1591fe696f7f68246691c384fd21c1930c29ca/livraison-od-0240/DIVERGENCE-LECTURE.en.md) and [independent check](../tests/check_io.py). Parentheses count observations for od-close-faults (6), od-io (114), od-options (114), od-read-faults (3), od-regressions (86). See [host.json](host.json) for descriptive observations without a verdict. Fault injection is limited to test processes.

On the last ARM profile, one-based cases 1, 6, 9, 11, 12, 79, 80 and 82 exercise file input, a pipe, zero length, verbose format, overskip, a two-file boundary, invalid arguments and version. Geometry-independent conversions are not repeated. Fault coverage is bounded.

[Structured results](results.json) include firmware checks, hashes and observations. Each OD test gives the expected status and hexadecimal outputs. Success requires exact status and complete bounded stdout and stderr. The version case checks NovaOS identity. Timing includes laboratory operations. Keys, synthetic packages and private traces are excluded from publication.

Neither OD nor CUT is production-qualified. No physical, UTM or Rosetta tests. No change to kernel, ABI, signature policy or leases. A8 stays closed. Suspended ports stay suspended. Authority transfer, migration of NovaFS and ordinary executable admission require separate decisions.
