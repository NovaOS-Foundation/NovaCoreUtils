# GNU find 4.11.0 pour macOS ARM64

[English](README.en.md) · [Droits et sources](NOTICE.md) · [Formes](results/inventory.tsv) · [Cas](results/cases.tsv) · [Familles](results/profiles.tsv)

**Seuil strict non atteint le 13 décembre 2026.** Sur 2 186 paires, 2 184 ont toutes leurs observations identiques. Deux diagnostics comportent des PID distincts. Aucune normalisation. Les 334 entrées recensées sont exercées et 330 ont tous leurs cas strictement identiques. L'inventaire inclut les refus, les alias, les directives et les formes implicites. Il ne démontre pas l'équivalence sur toute entrée possible.

## Construction et essai

Base NovaCoreUtils 7567578be3fe83a901bb76f8bc2b4da7ae563436. Code et banc 36bae1b34b3cd6583ccb6af9b7d9f387f92f1f2e. Le profil utilisé comporte macOS 27.2.1 arm64, Apple Clang 21, Make, Python 3.15, Homebrew avec sa formule locale Findutils et GnuPG. Les [empreintes](inputs.json) fixent la recette, l'oracle, l'archive et sa signature. Vérifier la clé de James Youngman avec le trousseau GNU. Le paquet local est construit par la méthode install de la formule Homebrew. package.rb limite les écritures au préfixe privé et la compilation à un travail. Aucun changement de bannière. Configuration et journaux sont conservés séparément.

Depuis components/find, utiliser un nom de lot alphanumérique neuf et un volume de travail avec au moins 34 Gio libres. Les 4 Gio de marge de la recette s'ajoutent à la réserve de 30 Gio. Les chemins des lots se trouvent respectivement sous OS-build et OS-archives dans NovaCoreUtils/find-gnu. Le lot livré porte le nom mac20261213. Pour reconstruire hors ligne, placer l'archive, sa signature .sig et gnu-keyring.gpg dans le sous-répertoire inputs du nouveau lot d'archives et omettre --fetch.

~~~sh
export STUDIO=/Users/thierry/SynologyDrive/Personnel/StudioProjects
export LOT=macRejeu01
export PYTHONDONTWRITEBYTECODE=1
python3 -B build.py --fetch
F="$STUDIO/OS-build/NovaCoreUtils/find-gnu/$LOT/livraison/find"
"$F" --version
"$F" "$(dirname "$F")" -maxdepth 1 -type f -name find -print
python3 -B compare.py final
python3 -B verify.py final
python3 -B upstream.py gnu
~~~

Exécuter séparément les deux dernières commandes même si l'une échoue. verify.py relit le plan, les entrées, les flux hexadécimaux, les statuts, les signaux et les effets et écrit les trois index sous final/report. Un succès strict du corpus renvoie 0, un écart ou un défaut de contrôle 1, une donnée non comparable sans autre écart 2. Un répertoire de résultats neuf est requis. upstream.py restitue le code Make. Ne pas utiliser les index historiques comme oracle. L'exécutable livré est un fichier Mach-O ordinaire de 336 472 octets, lié à libSystem.B.dylib uniquement, SHA-256 d6e1a7e1e59b7d49b4766c91ba97edfcba9b8cd552e25499995d2e87c25d10c0. Deux constructions dans deux lots ont donné cette empreinte sur cet hôte.

## Méthode et réserves

- Le banc utilise /opt/homebrew/bin/gfind (341c60fcf26de436113d1a068ddf5b64bda09c7e1ad7d088f644a5211b18f22c) pour les verdicts. Le chemin de lancement et argv[0] portent le même nom des deux côtés. Changer argv[0] seul laisse le préfixe gfind dans certains diagnostics Darwin. Le PATH du banc est vide de commandes, sauf essai délibéré du refus de chemin relatif. Les actions utilisent un auxiliaire privé ou une commande absente. La commande Apple est exclue.
- corpus.py lit les tables GNU, les options initiales, les dialectes, le formatage et le manuel. La colonne upstream_mentions signale des occurrences textuelles dans les sources des tests, sans prétendre à leur exécution. Le lien entre inventory.tsv et cases.tsv est l'identifiant du cas. raw_line donne la ligne de final/raw.jsonl.gz dans le lot privé. Chaque ligne conserve les deux observations et les paramètres, sans tri des flux. L'index de profil classe les cas non comparables à part.
- Les lectures partagent un arbre à identifiants stables, avec liens, cycle, profondeur 72, largeur 720, FIFO, socket et tailles jusqu'à 4 Gio + 1 octet clairsemés. Les actions mutables recréent un second arbre avant chaque passage. Le banc contrôle son contenu, les modes, les liens, les sorties vers fichiers et les appels enfants. Il conserve les diagnostics d'accès, les refus et les effets de suppressions concurrentes contrôlées. La cible de montage est un lien vers /dev/null, limité à ses métadonnées. Aucun montage créé. Le volume refuse le nom contenant FF (errno 92). Le banc exerce cet octet dans argv, sur stdin et en sortie.
- UTC0, locale C et variantes UTF-8 indiquées par le cas. Les fichiers de comparaison de dates gardent les mêmes nanosecondes. Les paires sensibles à l'heure observée sont bornées à la même seconde. L'horloge système reste réelle. Les captures PTY sont lues en parallèle du producteur, car le tampon plein bloquait -ls. Les essais de fermeture utilisent une limite de taille nulle dans le seul enfant. Quatre essais de tube fermé ont produit le même signal des deux côtés. Les 503 statuts non nuls ont tous concordé.
- stdout, statuts, signaux, fichiers, arbre et appels concordent sur 2 186/2 186. stderr concorde sur 2 184/2 186. Premier cas i0064, puis réduction i2019 avec -D exec t/a -exec AUX 0 et le terminateur point-virgule. find/exec.c inscrit le PID renvoyé par fork. Les PID sont relevés indépendamment dans child.c. Le témoin final/gnu-vs-gnu.json reproduit la différence entre deux exécutions de la seule référence. Les quatre entrées affectées sont -type, -exec, -D et -D exec par association à ces cas. Modifier ou effacer un PID invaliderait le verdict.
- Essais directs complémentaires sous tests/find, 11 réussites sur 12 scripts sélectionnés. newer.sh attend uniquement file3 alors que le ctime de file2 peut dépasser son mtime ou son atime de quelques microsecondes. Même échec avec la référence. La partie qui utilise stat -c est omise par le script sur Darwin. Les 12 contrôles c2031 à c2042 comparent séparément l'ordre et les dates mesurées à la nanoseconde. La suite shell complète et DejaGNU ne sont pas déclarées exécutées. Les scénarios nécessitant des montages, des privilèges, d'autres volumes, de lourdes pressions mémoire, des chemins extérieurs ou des auxiliaires non maîtrisés sont exclus du rejeu direct. Les adaptations ne valident pas ces environnements. Temps et mémoire non mesurés.
