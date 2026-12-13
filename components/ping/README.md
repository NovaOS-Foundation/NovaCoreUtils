# ping pour macOS ARM64

[Guide anglais](README.en.md) · [Qualification](QUALIFICATION.md) · [Licences et origines](NOTICE.md) · [Inventaire](results/options.json)

Exécutable local autonome pour Apple Silicon. Depuis le répertoire de livraison, sous un compte ordinaire, sans modifier le shell, lancer l’une de ces commandes.

```sh
./ping -4 -n -c 3 127.0.0.1
./ping -6 -n -c 3 ::1
```

`-c` fixe le compte demandé. Sans compte ni échéance, Ctrl+C termine la mesure et imprime les statistiques. Ctrl+\ demande un état intermédiaire. `-i` fixe l’intervalle en secondes, `-w` l’échéance entière, `-W` l’attente après le dernier envoi sans réponse. Une attente nulle peut être illimitée. `-q` garde le bilan, `-3` conserve les millièmes de milliseconde, `-D` ajoute l’heure et `-n` désactive la recherche inverse. Pour une charge de moins de 16 octets, il n’y a pas de mesure RTT. Le statut vaut 0 avec une réponse suffisante, 1 sans réponse ou avec un compte insuffisant à l’échéance et 2 pour les erreurs d’utilisation générales. Certaines erreurs numériques valent 1. Voir aussi les limites de [qualification](QUALIFICATION.md) avant d’interpréter l’aide héritée.

## Reconstruction

Depuis `components/ping`, choisir un répertoire de lot neuf sous le répertoire de construction du projet. Les variables de ces exemples sont locales au terminal. Le compilateur Rust, Clang et les outils Apple déjà présents suffisent à construire le produit. Pas de dépendance Cargo. La construction de référence utilise la cible aarch64-apple-darwin, un seul travail simultané et des répertoires séparés.

```sh
umask 077
ROOT="$HOME/SynologyDrive/Personnel/StudioProjects"
LOT="rejeu-$(date -u +%Y%m%dT%H%M%SZ)"
export B="$ROOT/OS-build/NovaCoreUtils/ping-iputils/$LOT"
export A="$ROOT/OS-archives/NovaCoreUtils/ping-iputils/$LOT"
export REF="$ROOT/OS-archives/NovaCoreUtils/ping-iputils/20261213-01/ref"
export TMPDIR="$B/tmp" CLANG_MODULE_CACHE_PATH="$B/cache" PYTHONDONTWRITEBYTECODE=1 LC_ALL=C
mkdir -p "$B" "$A"
mkdir "$TMPDIR" "$CLANG_MODULE_CACHE_PATH"
sh tests/build_pair.sh
```

Le banc privé utilise en plus Python 3, GnuPG et les entrées [verrouillées](inputs.json). Il ne contacte aucun service distant. Exécuter le bloc suivant seulement sur le Mac du laboratoire réservé à ces essais. Les seules destinations du banc sont les deux littéraux de boucle locale. Le programme livré peut résoudre d’autres noms lorsqu’on lui en fournit.

```sh
mkdir "$B/up"
tar -xzf "$REF/upstream.tar.gz" --strip-components=1 -C "$B/up"
python3 tests/provenance.py
nice -n 10 sh build.sh tests
"$B/tests/unit" --test-threads=1
nice -n 10 python3 tests/oracle.py
nice -n 10 python3 tests/run.py
python3 tests/verify.py "$A/qualification" "$B/livraison/ping"
```

Le vérificateur indépendant fonctionne encore après retrait des intermédiaires. Le paramètre facultatif `--export` réécrit les trois fichiers sous `results/`. Pour relire séparément un flux brut ou refaire les essais de fin sur un nouveau lot après nettoyage, utiliser les commandes ci-dessous. Le dernier script réserve un dossier neuf `final` dans l’archive.

```sh
python3 tests/show.py "$A/qualification" opt-84-missing candidate stderr
python3 tests/show.py "$A/qualification" opt-84-missing reference stderr
python3 tests/final.py
```

## Découpage et limites

- [Analyseur](src/options.rs), [moteur et rendu](src/engine.rs), [ordonnancement et résolution](src/darwin.rs), [sockets et signaux](src/darwin.c). Les scénarios contrôlés résident uniquement dans [tests](tests).
- Les identifiants et séquences ICMP font 16 bits. Le suivi croît à la demande jusqu’aux 65 536 séquences et remplace la génération précédente à chaque tour. Les réponses horodatées doivent répéter l’horodatage envoyé. Une charge courte ne permet pas de distinguer deux générations de même séquence et identifiant.
- Le plafond protocolaire est de 65 507 octets pour la charge IPv4 sans option, 65 467 avec la réserve amont de 40 octets et 65 527 en IPv6. Le système peut refuser des tailles inférieures. Les contrôles précèdent l’allocation. L’épuisement du tableau de suivi est signalé, une panne globale d’allocation de la bibliothèque standard peut interrompre le processus.
- Les limites de 2 ms et de 3 paquets préchargés reprennent le profil utilisateur ordinaire amont. L’intervalle est stocké en millisecondes et l’attente en microsecondes. L’interrogation des signaux attend au plus 100 ms entre deux contrôles dans la boucle ICMP. Cette granularité interne ne constitue pas un délai garanti de résolution DNS.
- Le travail futur sous NovaOS dépendra d’interfaces NovaNet pour les échos non privilégiés, les erreurs associées, le TTL, les options IP, la résolution et les portées. Il faudra aussi qualifier horloges, attente interruptible, signaux, console et distribution. Cette phase s’arrête à macOS.
