# Essai ARM64 avec Tart et disque NovaFS P9

[English](README.en.md)

## Créer un disque depuis le Mac

Depuis la livraison locale sur Mac Apple Silicon, Python 3.11 ou ultérieur et le programme Darwin `novafs` inclus suffisent. Aucun montage Finder, pilote ou accès administrateur. Choisir un nouveau nom à chaque création. Utiliser une image distincte par essai et attendre l'arrêt de la VM avant toute modification.

```sh
python3 -B verifier.py
python3 -B disque.py MonEssai.img elf/cat elf/temoin
```

Remplacer les chemins d'exemple par ceux des exécutables à déposer dans `/bin`. Le script refuse les doublons, les fichiers de destination existants et les formats incompatibles. Le contrôle ELF64 statique AArch64 ne valide ni l'ABI NovaOS ni les droits d'exécution. La taille par défaut est 32 Mio. L'option `--mio` borne ce banc à 1–128 Mio pour limiter les fichiers temporaires. La place utile dépend du format et des métadonnées. Une erreur de création ou de vérification interrompt la préparation.

`disque.py` pilote les commandes NovaFS du projet, crée le volume, le migre vers P9, le vérifie et réextrait chaque fichier depuis la génération la plus récente. Le reçu JSON indique identités, génération, fichiers et empreintes SHA-256. La livraison contient `Transfert-NovaFS.img` et les trois témoins NovaOS `cat`, `temoin` et `prefixe-temoin`. Les fichiers sont vérifiés sur le Mac. Aucun de ces exécutables n'a été lancé sous Tart.

## Importer le prototype

Tart 2.32.1. Utiliser un répertoire neuf et une copie de travail. Cette commande démarre un essai d'amorçage. Aucune invite `nsh` confirmée.

```sh
(
  set -eu
  umask 077
  mkdir essai-tart
  export TART_HOME="$PWD/essai-tart" TART_NO_AUTO_PRUNE=1 DO_NOT_TRACK=1
  tart import NovaOS-CLI.tvm novaos-cli
  cp Transfert-NovaFS.img "$TART_HOME/copie.img"
  tart run novaos-cli --no-clipboard --no-audio --disk "$TART_HOME/copie.img"
)
```

## Vérifications du 13 décembre 2026

NovaOS `a6119d4d`, NovaKernel `1125e002`, NovaFS `f38b6404`. L'assemblage vérifié emploie les neuf fournisseurs verrouillés. `make ARCH=aarch64 build` construit le noyau ordinaire. Exécuter `python3 -B "$OUTILS/esp.py" "$SORTIE/NovaOS-CLI.img"` depuis son dossier `novaOS`, avec les répertoires absolus des scripts et des sorties sous OS-build. Le constructeur FAT32 sélectionne initialement `systeme-gpt`, absent des fonctionnalités du noyau ordinaire. Le script sélectionne désormais `cli` dans le fichier Limine de l'image seule. `verifier.py --esp chemin.img` contrôle les deux GPT, l'ESP et ce choix. Le disque de 64 Mio est identique après export et réimportation de la VM à 2 vCPU et 2 Gio.

Le laboratoire Darwin se construit avec `novaFS/lab/run build --offline --bin novafs` dans l'assemblage. Le verrou initial d'exec-client omettait nova-system. La résolution hors ligne dans une copie jetable a ajouté cette dépendance locale avant compilation des témoins avec `--locked --features guest` et le script de liaison `novaOS/user/novafs/service.ld`. Aucun verrou source modifié.

Un témoin EFI séparé a lu les 32 Mio du disque P9 attaché en lecture seule et rendu le même SHA-256 que macOS. Ce contrôle valide le transport des octets. L'accès NovaFS depuis le noyau reste à établir. La VM annonce GICv3 à `0x10000000` et PCI ECAM à `0x40000000`. Cette construction attend GICv2 à `0x08000000` et ECAM à `0x4010000000`. Voir `kernel/src/arch/aarch64/{timer,gicv2}.rs` et `kernel/src/hardware/block/pci.rs` dans l'assemblage. Le choix du GICv3 de laboratoire seul ne corrige pas ces adresses. L'essai de la VM importée n'a produit aucun octet série en 30 secondes. Le point d'arrêt exact reste inconnu.

La version `cc72ed8b` de ping est un Mach-O macOS ARM64. Rust signale E0463 pour `std` sur `aarch64-unknown-none-softfloat`. Les appels Darwin et le service d'écho ICMP restent à adapter. L'essai de ping sous NovaOS n'a pas eu lieu.
