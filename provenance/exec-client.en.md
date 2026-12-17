# NovaAuth R2 EXEC client

[Français](exec-client.md) · [Digests](exec-client.json)

This repository receives the NovaAuth R2 EXEC client by decision of 17 December 2026. Sources come from [NaviStorm/NovaOS `72279a07`](https://github.com/NaviStorm/NovaOS/tree/72279a07bf5fdd8076cb4f80e356ef5e2e24b500/components/exec-client), branch `codex/novaauth-administration-0240-phase1`. They add `admin*.rs` and the `useradd`, `usermod`, `groupadd`, `groups`, `id`, `whoami` and `admin-sonde` commands. They change `lib.rs`, `Cargo.toml` and `README.md` relative to base `5c7f1bfa`.

`tools/prepare.py` checks that the client pinned at `e13e5137` equals that base. It then replaces it in the assembly with this repository's digest-checked version. Only adaptation: `Cargo.lock` lists the local `nova-system` package required by `nova-cli` at `e13e5137`. No external crate is added.

Administration commands require the `guest` and `administration-qemu` features. They remain lab tools. No guest, hardware or production qualification is claimed.
