# Reproducing lot 01

[Français](reproduction.md) · [Results](../qualification/README.en.md)

Run from a private working copy of NovaCoreUtils main. First [fetch the pinned CUT tag and restore the archived projections](../provenance/restoration.md) for the full historical checks. Keep the original keys in the commands below. Use a fresh scratch directory. No monorepo checkout is required. Historical utilities require scratch paths without spaces or commas. Use Python 3.14 or later with assertions enabled, the locked Cargo cache, stable Rust for Darwin ARM64, both bare-metal targets and aarch64-unknown-uefi, LLVM, GNU sed, GNU Coreutils 9.12, make, QEMU, xorriso, OpenSSL and the laboratory dependencies. See [measurements](../qualification/results.json) for tested versions.

| Variable | Value |
|---|---|
| OS_SOURCE | Complete read-only historical repository including port objects |
| B | New directory under OS-build/NovaCoreUtils |
| TREES | Shared OS-worktrees for the exclusive lock |
| FW | Installed read-only EDK II directory |
| PYLAB | Lab Python with virt.firmware and pyfatfs |
| LIMINE_TAR | Archived Limine 10.8.5 source with digest pinned by loader.py |

Allow 30 GiB free beyond the peak build footprint. Avoid competing campaigns. The recipes assume Homebrew under /opt/homebrew. Unexpected loader hashes fail closed. P9 volumes are disposable files. Darwin steps distinguish the old help predicate failure, its exact scope and the comparison of current text. Retain the initial result.

```sh
set -eu
export PYTHONDONTWRITEBYTECODE=1 GIT_OPTIONAL_LOCKS=0 CARGO_NET_OFFLINE=true CARGO_INCREMENTAL=0
export RUSTC="$(rustup which --toolchain stable rustc)"
mkdir -p "$B/tmp" "$B/lab" "$B/od-lab"
export TMPDIR="$B/tmp/" NOVAOS_TMPDIR="$B/tmp"
python3 -B tests/verify_history.py "$OS_SOURCE"
python3 -B tools/prepare.py "$OS_SOURCE" "$B/assembly"
python3 -B tools/build.py "$B/assembly" ordinary "$B/standalone"
mv "$B/assembly/bridge" "$B/a"
for arch in aarch64 x86_64
do
  make -C "$B/a/novaOS" ARCH="$arch" kernel
done
(cd "$B/a/novaFS" && NOVAFS_TARGET=aarch64-apple-darwin ./lab/run build --offline --bin novafs)
python3 -B tests/loader.py "$B/a/novaOS" "$B/loader" "$LIMINE_TAR"
"$PYLAB" -B tests/integration.py "$B/a/novaOS" "$B/loader" "$B/lab" "$TREES" "$FW" --prepare
"$PYLAB" -B tests/integration.py "$B/a/novaOS" "$B/loader" "$B/lab" "$TREES" "$FW"
python3 -B tools/port.py "$OS_SOURCE" sources/od "$B/od-a"
python3 -B tools/port.py "$OS_SOURCE" sources/od "$B/od-b"
python3 -B tools/port.py "$OS_SOURCE" lab/cut-main "$B/cut"
python3 -B tools/build.py "$B/od-a" od "$B/stable-a-od"
python3 -B tools/build.py "$B/od-b" od "$B/stable-b-od"
python3 -B tools/build.py "$B/cut" cut "$B/a-cut-target"
python3 -B tools/build.py "$B/cut" cut "$B/b-cut-target"
ln -s stable-a-od "$B/a-od-target"
ln -s stable-b-od "$B/b-od-target"
python3 -B tests/darwin.py "$OS_SOURCE" "$B" || python3 -B tests/check_delta.py "$B"
python3 -B tests/cut_versions.py "$OS_SOURCE" "$B"
"$PYLAB" -B tests/od_io.py "$B" "$TREES" || python3 -B tests/check_io.py "$B"
```

The move affects only the temporary bridge created by prepare.py. Return it to its original location after testing to use the standalone build again. For a performance reference export the same directories directly from the monorepo pin into a separate assembly, build and run the matrix with `--fixtures "$B/lab"` during preparation. Match parameters and the four input volume digests. Optional interactive retries retain the same lock and bank. Trust failures terminate the campaign.

## Signed OD laboratory

Only the authorised synthetic lab custodian can reproduce this step. HISTORY points to historical launcher evidence, LAB_KEY to its existing locally held lab key, OPENSSL to the signing tool. Never transfer the key or use production authority. Both builds must agree and match the exact admitted ELF hashes. If paths, compiler or output differ, retain the refusal and review the binaries separately. Never change the list merely to sign them.

```sh
CARGO_TARGET_DIR="$B/od-fixture" rustup run stable cargo build --offline --locked --release --manifest-path "$B/od-a/livraison-od-0240/lab/Cargo.toml"
python3 -B tests/od_fixture.py "$B/od-a" "$B/od-lab" "$HISTORY" "$LAB_KEY" "$OPENSSL"
"$PYLAB" -B tests/integration.py "$B/a/novaOS" "$B/loader" "$B/od-lab" "$TREES" "$FW" --od "$B/od-a" --prepare
"$PYLAB" -B tests/integration.py "$B/a/novaOS" "$B/loader" "$B/od-lab" "$TREES" "$FW" --od "$B/od-a"
```

The harness checks historical ISOs, extracts unchanged kernels and assembles disposable media with the lab loader avoiding persistent Limine writes. The synthetic public key must match. Provisioning uses test identities, a disposable authority copy and read-only application access to its working directory. Keep private logs outside Git. Publish only scoped results, digests and limitations.

## Transitional dependencies

Commands depend on nova-cli, shared libraries, nova-system, contracts and the monorepo linker script. Guest integration adds the kernel, services, shell, NovaFS and test bench. The signed profile also needs private fixtures, the execution client and laboratory policy. Preparation exports pinned objects and overlays verified extracted files. No personal working changes are included. The historical assembly remains the integration reference. Standalone builds provide a separate target check.

At SDK migration, substitute exact revisions and contracts, then compare interfaces, ELF files, rights and results on both ISAs before switching authority. For a port, `tools/port.py` restores the principal sources and selected delivery material. Older benches may require further fixtures from the source revision. Avoid automatic execution of archived recipes.

After checking evidence, remove only your own campaign intermediates. Keep originals, suspended states and irreplaceable fixtures.
