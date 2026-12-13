# ARM64 Tart experiment and NovaFS P9 transfer disk

[Français](README.md)

From the private delivery folder on Apple Silicon, use Python 3.11 or newer and the supplied Darwin `novafs` executable. No Finder mount or administrator rights are needed. Use a fresh name and a separate image for each test. Stop the VM before changing a disk.

```sh
python3 -B verifier.py
python3 -B disque.py MyTest.img elf/cat elf/temoin
```

Replace the example paths with static AArch64 ELF64 programs to place in `/bin`. The host tool creates the filesystem, migrates it to P9, verifies it and extracts each file from the latest generation for SHA-256 comparison. See the JSON receipt. Duplicate names, existing destinations and incompatible formats are rejected. ELF checks cannot establish NovaOS ABI or execution rights. The 32 MiB default and 1–128 MiB `--mio` test range limit temporary storage. Filesystem overhead reduces usable capacity.

For a boot experiment use a new directory and a working copy. A shell has yet to be demonstrated.

```sh
(
  set -eu
  umask 077
  mkdir tart-test
  export TART_HOME="$PWD/tart-test" TART_NO_AUTO_PRUNE=1 DO_NOT_TRACK=1
  tart import NovaOS-CLI.tvm novaos-cli
  cp Transfert-NovaFS.img "$TART_HOME/copy.img"
  tart run novaos-cli --no-clipboard --no-audio --disk "$TART_HOME/copy.img"
)
```

## Results on 13 December 2026

Verified assembly of NovaOS `a6119d4d`, NovaKernel `1125e002` and NovaFS `f38b6404`. Run `make ARCH=aarch64 build` then `python3 -B "$TOOLS/esp.py" "$OUT/NovaOS-CLI.img"` in the assembled novaOS folder. Set absolute tool and output directories. The original FAT32 template specified `systeme-gpt`, unavailable in the default kernel. Only the image now selects `cli`. Run `verifier.py --esp path.img` with the delivery files to check both GPTs, the ESP and this selection. The 64 MiB disk matched after export and reimport under Tart 2.32.1 with two vCPUs and 2 GiB.

Build the Darwin tool with `novaFS/lab/run build --offline --bin novafs`. The original exec-client lock lacked nova-system. Offline resolution in a disposable copy added the local package. The three guest samples were linked using `--locked --features guest` and `novaOS/user/novafs/service.ld`. All three matched after extraction on macOS. No source lock was changed.

A separate EFI test read all 32 MiB from the read-only disk and returned the same SHA-256 as the host. A guest NovaFS mount remains unverified. Firmware reported GICv3 at `0x10000000` and PCI ECAM at `0x40000000`. This kernel expects GICv2 at `0x08000000` and ECAM at `0x4010000000`. Selecting the lab GICv3 feature alone cannot fix both addresses. The imported VM produced no serial bytes in 30 seconds. The exact stopping point remains unknown.

The ping build at `cc72ed8b` is macOS ARM64 Mach-O. Rust reports E0463 for `std` on `aarch64-unknown-none-softfloat`. Darwin calls and ICMP echo need a native implementation. Neither ping nor the three ELF programs ran under NovaOS in this experiment.
