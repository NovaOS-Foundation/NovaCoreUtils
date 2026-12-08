# Rejouer le lot 01

[English](reproduction.en.md) · [Résultats](../qualification/README.md)

Exécuter depuis une copie privée de main de NovaCoreUtils. Pour le contrôle historique complet, [récupérer le tag CUT et restaurer les projections archivées](../provenance/restauration.md) au préalable. Conserver les clés historiques dans les commandes ci-dessous. Le répertoire de préparation doit être neuf. Aucun checkout du monorepo n’est nécessaire. Les chemins d’assemblage doivent être dépourvus d’espace et de virgule pour les outils historiques. Utiliser Python 3.14 ou ultérieur avec les assertions actives, le cache Cargo verrouillé, Rust stable pour Darwin ARM64, les deux cibles bare metal et aarch64-unknown-uefi, les outils LLVM, GNU sed, GNU Coreutils 9.12, make, QEMU, xorriso, OpenSSL et les dépendances du banc. Voir les [mesures](../qualification/results.json) pour les versions exercées.

| Variable | Valeur |
|---|---|
| OS_SOURCE | Dépôt historique complet en lecture seule, objets des branches de portage inclus |
| B | Nouveau répertoire sous OS-build/NovaCoreUtils |
| TREES | OS-worktrees partagé, pour le verrou exclusif |
| FW | Répertoire des firmwares EDK II installés en lecture seule |
| PYLAB | Python du banc avec virt.firmware et pyfatfs |
| LIMINE_TAR | Sources Limine 10.8.5 conservées en archive, empreinte imposée par loader.py |

Vérifier la disponibilité de 30 Gio libres en plus du pic de construction. Interdire les campagnes concurrentes. Prévoir les outils Homebrew sous /opt/homebrew. Les scripts refusent un SHA de chargeur inattendu. Les volumes P9 sont des fichiers jetables. Les trois étapes Darwin distinguent l’échec de l’ancien prédicat d’aide, sa vérification stricte et la comparaison du nouveau texte. Conserver la sortie initiale.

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

La commande de déplacement ci-dessus concerne exclusivement le répertoire temporaire créé par prepare.py. Pour conserver la construction autonome utilisable, remettre bridge à sa place après les essais. Pour la référence de performance, exporter les mêmes répertoires directement depuis le SHA du monorepo dans une autre racine de construction, compiler et lancer la matrice en indiquant `--fixtures "$B/lab"` pendant la préparation. Réutiliser les mêmes paramètres et vérifier les empreintes des quatre volumes initiaux. Le mode interactif facultatif permet de reprendre une assertion invitée sous le même verrou. Une anomalie de confiance arrête la campagne.

## Banc signé OD

Réservé au détenteur autorisé du banc fictif. HISTORY désigne les preuves historiques du lanceur, LAB_KEY la clé de laboratoire déjà gardée sur place, OPENSSL l’outil de signature. Ne jamais transférer cette clé ou utiliser une autorité de production. Les deux ELF doivent être identiques entre constructions et correspondre exactement aux empreintes admises. En cas de différence de chemin, de compilateur ou de sortie, conserver le refus et soumettre les nouveaux binaires à une vérification distincte. Ne pas modifier la liste pour forcer la signature.

```sh
CARGO_TARGET_DIR="$B/od-fixture" rustup run stable cargo build --offline --locked --release --manifest-path "$B/od-a/livraison-od-0240/lab/Cargo.toml"
python3 -B tests/od_fixture.py "$B/od-a" "$B/od-lab" "$HISTORY" "$LAB_KEY" "$OPENSSL"
"$PYLAB" -B tests/integration.py "$B/a/novaOS" "$B/loader" "$B/od-lab" "$TREES" "$FW" --od "$B/od-a" --prepare
"$PYLAB" -B tests/integration.py "$B/a/novaOS" "$B/loader" "$B/od-lab" "$TREES" "$FW" --od "$B/od-a"
```

Le banc contrôle les ISO historiques, extrait leur noyau sans le modifier et construit un support temporaire avec le chargeur de laboratoire qui évite l’écriture persistante de Limine. La clé publique fictive doit correspondre. Le provisionneur prépare des identités de test, une copie d’autorité et un volume de travail en lecture seule pour le programme. Les journaux privés restent hors dépôt. Les empreintes, résultats et limites suffisent au rapport publiable.

## Dépendances transitoires

Les commandes utilisent nova-cli, ses bibliothèques, nova-system, les contrats et le script de liaison du monorepo. Le profil invité ajoute noyau, services, shell, NovaFS et banc. Le profil signé requiert aussi les témoins privés, le client d’exécution et la politique du laboratoire. Les outils de préparation exportent les objets aux SHA exacts et superposent les fichiers extraits contrôlés. Ils ne copient aucune modification personnelle. L’assemblage historique reste la référence d’intégration. La compilation autonome permet le contrôle séparé des cibles.

Au transfert du SDK, remplacer ces entrées par des révisions et contrats exacts, comparer les interfaces, ELF, droits et résultats sur les deux ISA avant changement de référence. Pour une branche de portage, `tools/port.py` reconstitue les sources principales et les pièces de livraison sélectionnées. Un banc ancien peut encore nécessiter d’autres témoins à sa révision source. Ne pas lancer automatiquement une recette archivée.

Après contrôle des preuves, retirer uniquement les intermédiaires de sa propre campagne. Conserver les originaux, les états suspendus et les témoins non reproductibles.
