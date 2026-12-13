# Qualification de ping · iputils 20250605 · macOS ARM64

## Décision de réception du 13 décembre 2026

**Livré pour macOS ARM64. Le seuil de conformité Linux de 100 % reste ouvert.** Les deux commandes finales ont obtenu trois réponses sur trois, sans perte, sans diagnostic, avec statut 0. Le fichier est un exécutable Mach-O arm64 de 462 816 octets. Il s’exécute sous l’UID réel et effectif 501, sans setuid. Vérification de signature locale par `codesign --verify --strict`. Les deux constructions séparées ont produit le même UUID et les mêmes octets. `otool -L` indique uniquement `/usr/lib/libSystem.B.dylib`. Les chemins de sources de la bibliothèque standard Rust dans les chaînes de diagnostic ne sont pas chargés à l’exécution.

- SHA-256 du produit `a01183a34459441436aa026dcaeb9fe979f8191a0a135e4e968347100033a009`.
- Base NovaCoreUtils `7567578be3fe83a901bb76f8bc2b4da7ae563436`. Sources, banc et recettes dans `2287b6fc1a467211ff9fca206fc7dac3047951f9`, branche locale `codex/ping-iputils`.
- macOS 27.2.1, build 26B131, SDK 27.2, rustc 1.100.1, Apple Clang 21.0.0, Python 3.15.3. Compilation séquentielle. Lot `20261213-01`.
- Entrée standard fermée sur le périphérique nul, flux séparés sans terminal, `LC_ALL=C`, `TZ=UTC0`, `PATH=/nonexistent`. Nom d’invocation commun `ping` sauf cas d’alias. Une variante de locale et les variables d’environnement sont précisées par cas. Les deux reprises finales emploient directement le chemin absolu.

## Origine et référence manquante

[Publication iputils 20250605](https://github.com/iputils/iputils/releases/tag/20250605) · [Sources figées](https://github.com/iputils/iputils/tree/6e1cb146547eb6fbb127ffc8397a9241be0d33c2) · [Empreintes des entrées](inputs.json) · [Vérification hors ligne](tests/provenance.py)

Le tag annoté `4b9da8dbf980bac86e2b831668a3aeba9aefdd68` désigne le commit `6e1cb146547eb6fbb127ffc8397a9241be0d33c2`. L’arbre recalculé est `cd75b6ad4c024c142bedf5a0e094207cf3c2cfb1`. L’archive officielle codeload a pour SHA-256 `2ee5f961d36289150dfee8f419084a7fa7742adbc8fa02c5ee0495b2f56fb545`. Les deux signatures OpenPGP sont valides avec la clé `2016FEA4858B1C36B32E833AC0DEC2EE72F33A5F`. Le trousseau provient de cette archive. L’identité de la clé n’a pas été établie par un canal indépendant. Le premier essai gpgv a refusé le trousseau ASCII. La conversion locale de l’armure a permis les deux vérifications.

Aucune référence Linux exécutable de cette révision n’a été trouvée dans le laboratoire disponible. Après contrôle hors bac à sable, le client Docker sur le contexte desktop-linux a répondu `Cannot connect to the Docker daemon at unix:///Users/thierry/.docker/run/docker.sock. Is the docker daemon running?`. Aucune VM lancée ou créée. Aucun outil ping Apple, BusyBox ou Inetutils utilisé. Système Linux, ISA, libc, compilateur, configuration de liaison et de droits, empreinte, aide et version brutes du binaire Linux restent inconnus. Les sorties de l’instrument C ont leur propre provenance.

**Parité stricte des binaires intacts** — zéro paire exécutée. Les 1 073 scénarios de processus exécutés sur Darwin attendent la référence Linux. Les 57 scénarios de moteur sont intrinsèquement instrumentés. Les 12 scénarios exclus restent dans le dénominateur. Le champ `linux=blocked` du relevé signifie qu’aucun verdict de parité Linux ne peut être rendu, y compris pour le moteur. Aucun taux de succès Linux ne se déduit de ces chiffres.

## Résultats par famille

Les colonnes « identiques » et « divergents » comparent le candidat avec les extraits C amont sur Darwin. Les essais locaux sans oracle ont un verdict non comparable. La dernière colonne donne séparément les verdicts Linux indisponibles parmi les cas exécutés et ne s’additionne pas aux autres.

| Famille | Prévus | Exécutés | Identiques | Divergents | Non comparables | Non exécutés | Bloqués Linux |
|---|---:|---:|---:|---:|---:|---:|---:|
| Invocation | 41 | 41 | 33 | 4 | 4 | 0 | 41 |
| Adresses et familles IP | 32 | 32 | 12 | 1 | 19 | 0 | 32 |
| Délais et comptage | 82 | 82 | 62 | 10 | 10 | 0 | 82 |
| Messages et réponses | 42 | 42 | 35 | 3 | 4 | 0 | 42 |
| Présentation | 50 | 50 | 46 | 0 | 4 | 0 | 50 |
| Fonctions système | 109 | 97 | 56 | 8 | 33 | 12 | 97 |
| Fin et signaux | 6 | 6 | 0 | 0 | 6 | 0 | 6 |
| Paires d’options | 780 | 780 | 780 | 0 | 0 | 0 | 780 |
| **Total** | **1 142** | **1 130** | **1 024** | **26** | **80** | **12** | **1 130** |

[Résumé JSON](results/summary.json) · [Cas, arguments, statuts et SHA-256 des flux](results/cases.tsv) · [Options](results/options.json) · [Construction et reproduction](README.md#reconstruction)

### Comparaisons contrôlées

1. L’extraction vérifie les 40 caractères de getopt, y compris les deux renvois à l’aide, les 17 arguments obligatoires, les formes jointes et séparées, les suffixes 4 et 6, les types NI, les alternatives et les contrôles de plages, avec renvois à l’aide, au manuel et aux tests amont. L’aide omet `-?`. L’inventaire intégral privé conserve aussi les branches C et les contextes des refus. Les 780 paires représentent une combinaison par paire sans destination, dans un seul ordre, avec quelques permutations supplémentaires. Un arrêt anticipé peut empêcher le traitement du second caractère. Aucune équivalence fonctionnelle de tous les modes n’est déduite de leur acceptation.
2. Sur 993 appels d’analyse, 967 coïncident et 26 diffèrent. Le banc extrait le corps d’analyse et les conversions de ping.c, les aides et fonctions communes. Il conserve le getopt, les erreurs et la libc de Darwin. Il remplace la gestion des capacités par l’UID local et s’arrête avant l’ouverture réseau. Le module NI est limité aux branches d’aide et d’erreur dans l’oracle. Les autres formes NI ont uniquement un contrôle de reconnaissance ou de refus. `-V` décrit le profil sans libcap, IDN, NLS, error.h, getrandom et __fpending. Les mentions NovaOS restent dans le manifeste et les notices.
3. Les 57 relectures de moteur coïncident intégralement. Le banc C utilise notamment `gather_statistics`, `finish` et `status` de ping_common.c, avec temps, numéros, longueurs, erreurs et compteurs contrôlés. Le moteur Rust reçoit le même scénario. Les seuils 999, 1 000, 9 995 et 99 950 µs, `-3`, variance, EWMA, retard, perte, doublon, désordre, corruption, troncature et fin anticipée sont représentés. Les erreurs injectées au niveau compteur ne valident pas la réception d’erreurs ICMP du noyau.
4. Sur les 1 050 comparaisons, `stdout`, statut et signal sont identiques 1 050 fois, `stderr` 1 024 fois. Le banc compare les flux bruts séparément, sans transformation. Il ne garantit pas la chronologie relative entre deux descripteurs. L’autre ensemble de 80 cas comprend 37 contrôles locaux sans équivalent exécutable, 41 essais réseau ou de signaux et deux fermetures de tube. Les statuts observés, scénarios instrumentés compris, sont 129 fins à 0, 34 à 1, 965 à 2 et deux SIGPIPE.
5. Les 13 tests unitaires sont passés. Ils vérifient notamment le calcul de somme, l’identification des paquets, les citations ICMPv4/6, les longueurs, la rotation de séquence, la sélection d’adresses locales fictives, les options IP hors ligne et les dépassements. Les témoins négatifs détectent la suppression d’une option, une erreur de statut, un caractère perdu, une statistique modifiée, un mauvais signal et un diagnostic ajouté.

### Premiers contre-exemples et limites

| Cas et reproduction avec le nom ping | Constat et cause |
|---|---|
| `opt-84-missing` · `ping -T` | Premier écart. `option requires an argument -- 'T'` dans le candidat et `option requires an argument -- T` dans getopt Darwin. Même cause pour les 17 arguments manquants. Statut 2. |
| `unknown-0` · `ping --help` | Le candidat produit `invalid option -- '-'`, Darwin `illegal option -- -`. Même famille pour `--version`, `-j` et `-:`. Les deux formes longues écrivent ensuite l’aide sur stderr et terminent à 2. `-h` et `-?` donnent directement cette aide à 2. `-V` écrit la version sur stdout à 0. |
| `opt-99-8` · `ping -c 9223372036854775808` | `Numerical result out of range` dans le candidat et `Result too large` pour ERANGE sur le Mac. Même écart avec `-i nan`, `-i inf`, `-W inf`, `-W nan`. Le premier statut vaut 1, les quatre suivants 2. Les textes attendus sous Linux restent à vérifier. |
| `live-21` · `ping -6n -t64 -S16384 -Q16 -Mdont -c1 ::1` | Statut 2. `setsockopt(IPV6_DONTFRAG): Operation not permitted`. Même refus isolé sur `-Mdont` et `-Mdo`. Les trois autres options réussissent isolément. La lecture de cette option sur le socket ordinaire a également retourné EPERM. |
| `refusal-12` à `refusal-18` | Les politiques `-M want` et `-M probe`, `-F`, `-m`, les requêtes `-N`, `-e 0` et le routage IPv4 par destinations intermédiaires sont refusés explicitement. Les options de la famille opposée et les sources incompatibles peuvent aussi produire des refus différents de Linux. Voir les arguments et flux de chaque cas. |

Les 12 scénarios réels exclus concernent diffusion, socket brut, émission rapide, préchargement, débogage privilégié, routage direct, multidiffusion, requêtes NI, enregistrement de route, horodatage IP, requêtes PTR et découverte effective du MTU. Les opérations sur les sockets et les modes synthétiques n’établissent pas l’effet sur le réseau. Les protocoles sans écho ordinaire, le rendu des options IP, les erreurs asynchrones Linux, la résolution DNS externe, les noms non UTF-8 et les locales traduites restent partiels ou non qualifiés. Les portées et la sélection de noms sont testées sur des données locales contrôlées.

### Exécution et ressources

Sur les 41 scénarios réels, 38 ont produit 46 réponses conformes aux contrôles locaux, dont les interruptions, instantanés et échéances. Trois réglages ont été refusés avant émission. Les reprises après nettoyage sont comptées séparément. IPv4 donne 3/3 en 2 003 ms, IPv6 3/3 en 2 004 ms selon le bilan. Les durées de processus sont respectivement 2 007 148 292 et 2 011 989 500 ns. Les mesures réelles varient. Il n’existe aucun verdict chronométrique strict face à Linux.

Les mesures complémentaires `/usr/bin/time -l` donnent un maximum résident de 2 129 920 octets pour `-V` et 2 211 840 octets pour chacun des essais à un écho. Le temps affiché à cette résolution vaut 0,00 s. Ces échantillons ne bornent pas l’usage mémoire à long terme.

Le retrait initial de LC_UUID empêchait dyld de charger le fichier. La recette conserve désormais l’UUID et vérifie le démarrage des deux constructions. Le banc rejetait à tort les deux cas avec motif parce qu’il attendait immédiatement l’en-tête. Il vérifie désormais la ligne PATTERN exacte avant l’en-tête. Les contrôles de liaison distinguent les chemins de diagnostic de Rust des bibliothèques chargées. Ces anomalies ont été détectées avant le premier commit du composant.

Le volume de travail disposait de 404 000 000 Kio au départ. Le lot de construction a atteint 8 464 Kio observés avant retrait, avec une réserve de plus de 30 Gio. Les essais, caches, intermédiaires, bibliothèques de test et l’arbre extrait ont été retirés après contrôle des processus, dépendances et empreintes. L’archive officielle et les preuves restent dans le lot privé. La livraison occupe 468 Kio au contrôle après nettoyage. Aucun lien avec les travaux de CodexDev, aucune intervention QEMU, aucune édition d’un autre composant, aucune publication. Les quatre branches et espaces locaux correspondent à main, find, curl et ping. Seule la référence de suivi origin/main est visible localement. Aucun décompte GitHub en ligne n’a été demandé au serveur.

Les étapes de vérification, les limites d’allocation et les dépendances d’une phase NovaOS ultérieure sont dans le [guide](README.md).
