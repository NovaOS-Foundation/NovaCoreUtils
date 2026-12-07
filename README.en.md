# NovaCoreUtils

[Français](README.md) · [Build and tests](docs/reproduction.en.md) · [Qualification](qualification/README.en.md) · [Provenance](provenance/README.en.md)

Lot 01 extracts ordinary commands from [NovaOS](https://github.com/NaviStorm/NovaOS/tree/e13e51375bcefc0087fc3c4ce2d5f9cb3c6596d9). The monorepo remains the release authority pending an explicit engineering decision. This private extraction makes no stable release.

| Ordinary use at the source revision | Commands |
|---|---|
| Navigation | `pwd ls` |
| Reading and counting | `cat head tail more wc` |
| Changes | `mkdir rmdir touch cp mv rm` |

The thirteen Cargo targets retain their Rust sources and shared modules in `components/coreutils/`. The historical probe is a test helper. Manifest version 0.20.0 follows the original component package. SDK and ABI versions evolve separately.

## Ports

The [reference index](provenance/branches.md) separates port histories from ordinary delivery. Each source branch is a historical projection. Use the tools on this repository’s main branch to reconstruct dependencies. Some ports remain in local custody. Extraction alone grants no production status.

* OD starts at the parent of the frozen shared change. Only separate Darwin I/O fixes were recovered. See the [history policy](provenance/README.en.md).
* CUT has three distinct references for the original delivery, ARC-027 campaigns and monorepo adaptation.
* Both commands remain unknown with status 127 in the tested ordinary session. The signed laboratory uses a separate profile. No capability, lease or selector was added.

## Quick build

With the offline prerequisites installed, set `OS_SOURCE` to the monorepo and `WORK` to a new directory under OS-build/NovaCoreUtils.

```sh
python3 -B tools/prepare.py "$OS_SOURCE" "$WORK"
python3 -B tools/build.py "$WORK" ordinary "$WORK/target"
python3 -B tests/verify_history.py "$OS_SOURCE"
```

The build requires pinned monorepo objects in addition to the published SDK. Dated material under `novaOS/` describes its historical revision. Some references require the complete source tree.

## Licensing

[MIT](LICENSE) covers the relevant NovaOS sources. Preserve [third-party notices](notices/README.md) and dependency licences. NovaFS stays MPL-2.0 in its source repository. GNU comparison tools run separately.
