# Client EXEC R2 de NovaAuth

[English](exec-client.en.md) · [Empreintes](exec-client.json)

Ce dépôt reçoit le client EXEC de NovaAuth R2 par décision du 17 décembre 2026. Les sources viennent de [NaviStorm/NovaOS `72279a07`](https://github.com/NaviStorm/NovaOS/tree/72279a07bf5fdd8076cb4f80e356ef5e2e24b500/components/exec-client), branche `codex/novaauth-administration-0240-phase1`. Elles ajoutent `admin*.rs` et les commandes `useradd`, `usermod`, `groupadd`, `groups`, `id`, `whoami` et `admin-sonde`. Elles modifient `lib.rs`, `Cargo.toml` et `README.md` par rapport à la base `5c7f1bfa`.

`tools/prepare.py` vérifie que le client figé à `e13e5137` est identique à cette base. Il le remplace ensuite dans l'assemblage par la version de ce dépôt, contrôlée par empreinte. Seule adaptation : `Cargo.lock` déclare le paquet local `nova-system`, que requiert `nova-cli` à `e13e5137`. Aucune crate externe n'est ajoutée.

Les commandes d'administration exigent les fonctions `guest` et `administration-qemu`. Elles restent des outils de laboratoire. Aucune qualification invitée, matérielle ou de production n'est revendiquée.
