# [ip macOS ARM64](/Users/thierry/SynologyDrive/Personnel/StudioProjects/OS-build/NovaCoreUtils/ip-iproute2/mac20261213/livraison/ip)

[`/Users/thierry/SynologyDrive/Personnel/StudioProjects/OS-build/NovaCoreUtils/ip-iproute2/mac20261213/livraison/ip`](/Users/thierry/SynologyDrive/Personnel/StudioProjects/OS-build/NovaCoreUtils/ip-iproute2/mac20261213/livraison/ip)

**SHA-256** `e7d3e601dc536158cdcd3032b37c6b8b974f4d0667cb6b5b2a16f6b40a531958`

```sh
/Users/thierry/SynologyDrive/Personnel/StudioProjects/OS-build/NovaCoreUtils/ip-iproute2/mac20261213/livraison/ip link show dev lo0
/Users/thierry/SynologyDrive/Personnel/StudioProjects/OS-build/NovaCoreUtils/ip-iproute2/mac20261213/livraison/ip -4 address show dev lo0
/Users/thierry/SynologyDrive/Personnel/StudioProjects/OS-build/NovaCoreUtils/ip-iproute2/mac20261213/livraison/ip -6 address show dev lo0
/Users/thierry/SynologyDrive/Personnel/StudioProjects/OS-build/NovaCoreUtils/ip-iproute2/mac20261213/livraison/ip -j address show dev lo0
/Users/thierry/SynologyDrive/Personnel/StudioProjects/OS-build/NovaCoreUtils/ip-iproute2/mac20261213/livraison/ip -br link show dev lo0
```

**13 décembre 2026 · Phase 1 livrée · Seuil de 100 % non atteint.** Les cinq commandes ont rendu des données réelles avec statut 0 et stderr vide. Les 34 consultations ont réussi avant nettoyage puis de nouveau sur le fichier livré. La parité Linux reste ouverte.

## Recette et dénominateurs

[Tableaux par famille et par objet](results/tables.md) · [Matrice des noms](results/matrix.json) · [Opérations et lacunes](results/coverage.json) · [Verdicts individuels](results/cases.jsonl) · [Effets fictifs](results/model.json)

| Axe | Prévus | Exécutés | Identiques | Divergents | Non comparables | Bloqués | Non exécutés |
|---|---:|---:|---:|---:|---:|---:|---:|
| Frontal face aux extraits C | 308 | 308 | 228 | 80 | 0 | 0 | 0 |
| Préfixes des objets, décision C | 145 | 145 | 145 | 0 | 0 | 0 | 0 |
| Préfixes des sous-commandes, index source | 1 085 | 1 085 | 0 | 0 | 1 085 | 0 | 0 |
| Sélection de voisins et JSON instrumentés | 8 | 8 | 8 | 0 | 0 | 0 | 0 |
| Lectures réelles Darwin | 34 | 34 | 0 | 0 | 34 | 0 | 0 |
| Entrées par objet et formes implicites | 296 | 296 | 0 | 0 | 296 | 0 | 0 |
| Modèle, vues et événements compris | 64 | 64 | 0 | 0 | 64 | 0 | 0 |
| Refus du produit, dont les 60 actions du modèle | 87 | 87 | 0 | 0 | 87 | 0 | 0 |
| Noms d’invocation, lots et signaux | 19 | 19 | 0 | 0 | 19 | 0 | 0 |
| **Total des contrôles locaux** | **2 046** | **2 046** | **381** | **80** | **1 585** | **0** | **0** |
| Axe séparé des paires intactes Linux | 744 | 0 | 0 | 0 | 0 | 744 | 0 |
| Axe séparé des formes intégralement qualifiées | 247 | 0 | 0 | 0 | 0 | 247 | 0 |

Les identités de préfixes portent uniquement sur la sélection. Les huit contrôles de rendu portent sur les octets et les types du schéma commun. Les autres identités portent sur les flux et statuts du frontal instrumenté. Les contrôles sans oracle comparable sont notés NC, même quand les assertions locales réussissent. Les blocages et les autres non-exécutions sont disjoints. Les 744 paires reprennent les invocations du produit dans les familles locales. Les lectures finales, tests unitaires et témoins négatifs restent hors de ce total. Une reprise avec le même texte et un contexte différent reste une invocation. Les colonnes ne mesurent aucun pourcentage global de conformité.

- **Inventaire.** 34 noms sur 34 dans l’ordre réel, 29 gestionnaires dont l’aide, cinq alias. Les 30 entrées d’option comprennent le séparateur, les deux graphies statistiques et la couleur. [Extraction](tests/inventory.py), [table d’appel](upstream/dispatch.json), [index des comparaisons, conditions, aides, sorties, configurations et refus](upstream/evidence.jsonl). Les coordonnées sont relatives à la source décompressée. Les 11 tests amont repérés ont été lus ou indexés, jamais lancés. Les scénarios lien virtuel, voisin et route par défaut ont été adaptés. Les 22 manuels et 49 identifiants de profil de lien indexés ne constituent aucune preuve d’exécution.
- **Syntaxe.** Le banc vérifie les préfixes avec première correspondance, les collisions, mots exacts, casse, un ou deux tirets, répétitions, fin d’options, paramètres manquants et noms d’invocation. Le contrôle des verbes réutilise la table source. Les conditions imbriquées, tables indirectes, modes de compilation, syntaxes de fournisseurs et contraintes de tous les attributs ne sont pas exhaustivement interprétés. Il n’existe pas de dénominateur démontré pour toutes leurs combinaisons.
- **Fonctions.** Les 247 entrées sont les couples gestionnaire et mot de premier niveau, défaut compris, dédupliqués par gestionnaire. Sont conservés les mots de sélection du moniteur, sous-objets, aides et synonymes de verbes. 24 entrées offrent une lecture partielle, une correspond à l’aide centrale, 222 sont refusées. Six gestionnaires de lecture sur 28 hors aide, sept noms en comptant neighbour. Un succès de sélection ou de refus ne valide aucun effet. Les 247 restent ouverts pour la qualification complète.
- **Modèle.** 60 opérations dont 43 transitions et 17 erreurs sans changement, sur 24 familles avec au moins une transition. 33 entrées de premier niveau ont un exemple de transition. Trois vues fictives complètent les familles mroute, netconf et vrf. Le moniteur rejoue une séquence de changements avec limite de trois événements, interruption au deuxième et délai nul. Les 60 opérations aboutissent à un refus sur le produit. Aucune commande d’administration Linux n’a été exécutée.
- **Équivalence fonctionnelle Darwin.** Les six familles ont des témoins réels. La portée est limitée aux champs documentés dans le [guide](README.md). Aucune équivalence fonctionnelle de gestionnaire complet n’est établie. Les 22 autres gestionnaires hors aide restent indisponibles. La liste par entrée, y compris le premier exemple manquant et la cause, est conservée dans coverage.json.

## Origine et indépendance

La base `main` est `7567578be3fe83a901bb76f8bc2b4da7ae563436`. Branche locale `codex/ip-iproute2`. Le lot et les preuves portent le nom `mac20261213`. L’[identité verrouillée](inputs.json) reprend le tag annoté `ec088debc4a68edf88a895592c5d8f3475a587c8`, son commit `19d1276f766daa458fb55096edb38818a7d19606` et l’arbre `2f5a704298337269ebfcf280af82c5972586eb32`. Les références ont été relues sur le dépôt officiel en HTTPS. Le tag ne contient pas de signature. Le tar.xz a pour SHA-256 `5c1789d290bba048a6135ed1ab81b0402dd0fb528d1f1421765c42b1fc3d6289`, conforme au mandat et à la somme publiée.

GnuPG a validé séparément le tar décompressé et le relevé de sommes. La clé de signature du tar est la sous-clé `110B8614708F62B83DD19F23F028172EC6AEB2B3` de Stephen Hemminger. La somme relève de `B8868C80BA62A1FFFAF5FDA9632D3A06589DA6B1`. Les clés publiques proviennent de l’annuaire officiel à sa révision enregistrée. Ce contrôle ne crée aucune confiance locale permanente. [Procédure kernel.org](https://www.kernel.org/signature.html) et [relecture hors ligne](tests/provenance.py). Les 712 chemins et modes concordent avec Git, y compris include/version.h déjà présent. Aucune régénération de la version amont. Les fichiers de upstream/ ont été régénérés à l’identique. Voir [avis et sources](NOTICE.md).

L’hôte est Darwin 27.2.0 arm64. La recherche dans les lots accessibles n’a révélé aucun laboratoire Linux autorisé pour cet exécutable. Le programme homonyme installé est un script exclu. Aucun contact avec Docker, QEMU ou UTM. Noyau Linux, ISA, libc, compilateur, configuration, correctifs, modules, libbpf, tables de noms, privilèges, binaire, version et aide brutes sont inconnus. La [recette Linux](tests/linux-reference.sh) est préparée et sa syntaxe shell vérifiée. Elle reçoit le tar.xz puis un répertoire neuf et requiert un laboratoire autorisé. Elle construit à partir des sources, sans installation, et restreint ses sondes à une liste passive. Un futur essai devra consigner les écarts de distribution et les effets avant et après. Une topologie différente exclura une identité stricte d’état réel. Ne pas transférer la liste de refus à la référence.

Les deux exécutables du banc Darwin utilisent argv[0] contrôlé, LC_ALL=C, TZ=UTC0, PATH=/nonexistent, canaux non TTY, même utilisateur et délais de cinq secondes. Le [générateur C](tests/oracle.py) conserve l’analyse principale, matches, do_cmd, les chemins d’erreur et l’aide. L’accès rtnetlink est neutralisé, netns_switch échoue, libbpf est absente et les gestionnaires sont remplacés par leurs noms. Les préfixes d’objet sont comparés à la trace Rust. Les 8 relectures de voisins croisent quatre longueurs de préfixe et deux rendus. Les mêmes lignes synthétiques entrent dans inet_addr_match et json_writer avec des champs communs imposés par le banc. Cette adaptation ne reproduit ni ipneigh complet ni l’interprétation du noyau. Aucun tri, remplacement, retrait de diagnostic ou reformatage des flux comparés. Aucun signal sur les comparaisons du frontal.

## Premiers écarts et reproductions

Exemples relatifs au chemin IP du guide. Les refus utilisent stderr et terminent la ligne par LF. [cases.jsonl](results/cases.jsonl) donne chaque diagnostic des deux séries de refus et des lots, les statuts et les empreintes des flux divergents. Le lot privé conserve les octets.

| Première commande | Observation et cause |
|---|---|
| `ip -V` | Statut 0, suffixe `(NovaOS macOS arm64, read-only)` ajouté à la version. 14 graphies diffèrent par la bannière. |
| `ip -n` | Statut 255, `Command line is not complete. Try option "help"`. Le substitut netns_switch échoue sans diagnostic. Dix différences de flux dépendent de cette adaptation. Le vrai résultat Linux est inconnu. |
| `ip -r` | Statut 1, `Name resolution is disabled`. Les extraits C sans objet finissent sur l’aide avec 255. |
| `ip -M`, `ip -B` | Statut 1, `Unsupported protocol family on Darwin`. Les familles MPLS et bridge ne sont pas projetées. |
| `ip -a`, `ip -echo`, `ip -t`, `ip -ts` | Statut 1, options all, echo, timestamp et tshort indisponibles. Pas de flux temps réel. |
| `ip -rc 5`, `ip -loops 3` | Statut 1. Le produit ne règle aucune socket et ne purge rien. Avec les trois lignes précédentes, 56 cas donnent 1 face à 255. |
| `ip link s dev mock0 up` | Statut 1, `ip link set: unavailable (read-only Darwin)`. L’ordre amont sélectionne set avant show. |
| `ip a flush dev mock0` | Statut 1, `ip address flush: unavailable (read-only Darwin)`. |
| `ip route restore` | Statut 1, `ip route restore: unavailable (read-only Darwin)`. |
| `ip route show table 42` | Statut 1, `Linux routing table unavailable`. Pas de table numérotée, de politique Linux, de poids ni de décision complète du noyau. |
| `ip neigh show nud reachable` | Statut 1, `Neighbor state unavailable on Darwin`. L’absence de diagnostic NUD ne prouve aucun état. |
| `ip monitor`, `ip vrf exec mock false` | Statut 1, objet indisponible. Aucun flux réel, aucune exécution. |

Les 80 divergences du frontal n’incluent pas les lacunes fonctionnelles sans oracle. `-h` sélectionne human-readable. Sans objet, il rejoint l’aide. `-help`, `--help` et `help` renvoient 255. `--version` en minuscules donne 255 pour option inconnue. `-N` est Numeric. Les cas d’option seule ne démontrent pas le rendu de chaque combinaison. Aides par objet, texte bref, ponctuation, couleurs et palettes, drapeaux et statistiques, modes combinés, groupes multicast, filtres avancés et formats binaires restent partiels. Le test de lot forcé refuse les lignes 4 et 5, rend les deux lectures admises et sort avec 1. Sans force, arrêt à la ligne 4.

## État réel, robustesse et autonomie

Les contrôles numériques du banc utilisent ifconfig, if_nameindex, netstat et arp, indépendamment de la lecture du candidat. Les noms et index, MTU, adresses et destinations des deux routes de boucle ont été rapprochés. Les relevés avant et après des cinq vues sont restés identiques pendant les deux séries. Aucune modification attribuable au candidat n’a été observée. Les compteurs peuvent évoluer entre deux lectures. Les destinations IPv4 abrégées par netstat ne permettent pas une comparaison textuelle complète. La vérification complémentaire de présence des destinations ne qualifie ni toutes les passerelles, ni les associations de voisinage, ni les secrets de protocole. Aucun témoin IPv4 de voisin comparable dans la série principale. Les destinations du cache observé figuraient dans les relevés de routage. Aucun voisin synthétique ajouté aux résultats réels.

**Anomalie corrigée avant le premier commit.** Le premier candidat écartait toutes les routes RTF_LLINFO et classait ::1 parmi les voisins. Le relevé indépendant montrait une route locale. La vue des routes conserve maintenant ces entrées et celle des voisins filtre la boucle et les destinations locales. Les régressions [decoder.c](tests/decoder.c) et [offline.rs](tests/offline.rs) couvrent le décodage et la sélection. L’autre correction porte sur les espaces des tableaux JSON indentés, auparavant traités comme des objets. Les huit sorties instrumentées et le tableau vide le contrôlent.

Le banc C vérifie les coupures de message, les longueurs, le masque discontinu, les trois échecs ENOMEM et la séparation route/cache. Les quatre tests Rust couvrent notamment les index discontinus et réutilisés, les disparitions, pairs, noms avec caractères spéciaux, compteurs u64, préfixes extrêmes, sélections vides et chemins ex æquo. Le [modèle](tests/simulation.py) contrôle état avant et après, dépendances, conflits et lots partiels. Les événements y sont déterministes, sans horloge système. Les sept témoins négatifs du [vérificateur](tests/verify.py) ont été détectés. La fermeture de stdout et SIGTERM ont été exercés séparément. Les processus enfants ont été attendus.

Les longueurs des adresses, index et messages relèvent des champs du SDK. Alignement de routage de quatre octets, présence de chaque champ contrôlée, préfixes limités par IPv4 et IPv6, taille des instantanés fournie par sysctl. Les trois tentatives en cas de croissance sont une limite de disponibilité, puis retour EAGAIN. Le banc de lots reprend les 511 arguments utiles de MAX_ARGS. Un plafond d’implémentation de 1 Mio par ligne logique borne la mémoire d’entrée, sans limiter le nombre de commandes. Ces deux bornes internes sont fixes pour ce profil. Les revoir avec mesures de contention et politique de quotas avant élargissement. Les réservations des enregistrements sont contrôlées. L’épuisement global pendant le rendu Rust, les écritures longues interrompues, les locales non UTF-8 et les variations extrêmes de topologie restent non qualifiés. Le modèle copie un état de test par transition. Aucun engagement d’atomicité Linux.

[Construction](build.sh) deux fois, rustc 1.100.1, Apple clang 21.0.0, SDK 27.2, cible arm64, minimum demandé 13.0 sans qualification des versions antérieures. `cmp` et SHA-256 concordants. Mach-O de 443 936 octets, mode 0700, UID réel et effectif identiques non privilégiés, signature locale vérifiée avec codesign. Seule liaison dynamique libSystem.B.dylib. La revue des imports et de [darwin.c](src/darwin.c) retrouve getifaddrs, getifmaddrs et sysctl avec pointeur d’écriture nul. Aucun appel de résolution, émission, commande externe ou chargement de module dans l’adaptateur. Les cinq premières durées de processus vont de 2,19 à 2,42 ms. Une mesure séparée avec time -l et env sur la commande JSON indique un maximum résident de 2 277 376 octets et une durée sous la résolution affichée de 0,01 s.

## Clôture et suites hors mandat

Dépôt NovaCoreUtils seul, cinq branches locales avec main, quatre branches de travaux parallèles et cinq espaces dont le dépôt principal. Un seul chantier actif créé ici. Les trois espaces curl-macos, find-gnu et ping-iputils sont conservés sans changement avec leurs livraisons locales. L’écart à la cible de trois branches hors main résulte de ces travaux parallèles conservés. Une référence distante suivie localement, origin/main. Le nombre de branches GitHub en ligne n’a pas été vérifié, les accès externes étant limités aux sources officielles. Aucun push ni fusion. L’espace ip reste rattaché. Le dépôt historique est resté sur accf28479ba381577ac6ab9e572b28e95fdbc26c avec ses changements préexistants.

Priorité à CodexDev. Une compilation ou campagne à la fois, nice 15 sur les constructions retenues. Un premier contrôle de compilation en bac restreint n’a pas pu appliquer nice et a échoué avant livraison. Les contrôles ponctuels n’ont révélé aucun compilateur concurrent imposant une suspension. Aucun verrou déplacé ni pris, aucune VM sollicitée. L’état d’avancement Ethernet n’est pas évalué.

Lot neuf à 0 Kio, 404 000 000 Kio disponibles initialement. Pic prévu inférieur à 1 Gio. Maximum échantillonné de 29 520 Kio de construction et 21 248 Kio de preuves avant réduction, hors instantanés transitoires du compilateur. Les relevés sont restés au-dessus de 30 Gio. Avant retrait, 405 705 232 Kio disponibles, puis 405 761 060 Kio. Les variations du volume ne mesurent pas le gain propre au lot. Après relecture, 405 760 332 Kio disponibles et 436 Kio dans le lot de construction. Intermédiaires retirés après contrôle des lecteurs, y compris sources décompressées, Git temporaires, trousseaux publics temporaires, essais et doubles de compilation. L’exécutable livré est le seul fichier conservé sous le lot de construction.

Archive privée restreinte `/Users/thierry/SynologyDrive/Personnel/StudioProjects/OS-archives/NovaCoreUtils/ip-iproute2/mac20261213`. Le fichier qualification.tar.gz contient les 3 639 pièces vérifiées par relecture et a pour SHA-256 `78ba9559b57b620a5fc34001ac33ea22fb659628c6dfb58327e142405443f564`. L’archive contient aussi les entrées, traces, témoins de construction, mesures et relectures finales. La [recette](tests/replay.sh) se lance selon le guide. Le script complet a été vérifié syntaxiquement, ses étapes ont été exercées séparément.

Un éventuel portage supposerait des instantanés NovaNet cohérents et versionnés avec index et générations, des droits distincts de consultation et d’administration, un mécanisme d’événements avec détection des pertes, des types et erreurs SDK communs et des flux stdout/stderr gérant les interruptions. Ces dépendances restent à définir sous mandat distinct. Aucun changement NovaOS, de ses composants, des images ou du réseau du Mac.
