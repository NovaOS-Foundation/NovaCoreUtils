# ping · iputils 20250605 · macOS ARM64

Packaged by NovaOS

Copyright (C) 2026 NovaOS

Written by Thierry Andreu-Ascensio with Codex

## Français

Ces trois mentions identifient le paquet et le travail d’adaptation. L’auteur d’origine de ping est Mike Muuss. Le code de Berkeley porte la mention Copyright (c) 1989 The Regents of the University of California. Pedro Roque a adapté ping à IPv6. Le projet iputils maintient la [révision de référence](https://github.com/iputils/iputils/tree/6e1cb146547eb6fbb127ffc8397a9241be0d33c2). Voir les auteurs et avis de chaque fichier dans l’archive correspondante.

Le programme, les adaptations et les recettes de ce répertoire suivent la licence [BSD à trois clauses](upstream/COPYING). Les mentions de copyright, les conditions et le déni de garantie doivent accompagner les redistributions. Respecter la clause relative à l’utilisation des noms. Les autres composants conservent leurs licences, dont la [licence MIT](../../LICENSE).

Les quatre fichiers de données dans `upstream/` sont extraits de la version figée. `options` concatène les littéraux de getopt dans ping/ping.c. `usage` et `node` décodent les textes d’aide de ping/ping_common.c et ping/node_info.c. `queries` reprend les noms des sous-options NI et marque par un signe égal celles qui attendent un argument. Le programme réécrit les règles d’options, le suivi et le rendu en Rust. Les appels Darwin passent par un adaptateur local en C. Le banc extrait séparément les routines C listées dans [oracle.py](tests/oracle.py). Les scripts Meson et le manuel restent des entrées de consultation. Aucun exécutable de tiers n’est embarqué.

## English

The three credits above apply to packaging and adaptation. Mike Muuss wrote the original ping. The Berkeley code is Copyright (c) 1989 The Regents of the University of California. Pedro Roque contributed IPv6 support. The iputils project maintains the [upstream sources](https://github.com/iputils/iputils/tree/6e1cb146547eb6fbb127ffc8397a9241be0d33c2). See individual files for additional notices.

The program, adaptations and recipes here use the [three-clause BSD license](upstream/COPYING). Retain notices, conditions and disclaimer with redistributions and observe the non-endorsement clause. Other components retain their licenses, including the [MIT license](../../LICENSE).

Four data files under `upstream/` come from the pinned release. `options` joins getopt literals from ping/ping.c. `usage` and `node` decode help strings from ping/ping_common.c and ping/node_info.c. `queries` retains NI option names with an equals sign for required values. Rust implements the parser, statistics and rendering, with a local C adapter for Darwin. The test harness extracts upstream C routines separately as specified in [oracle.py](tests/oracle.py). Meson files and the manual serve as references. No third-party executable is bundled.
