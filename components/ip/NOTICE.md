# Notices · ip macOS ARM64

Packaged by NovaOS
Copyright (C) 2026 NovaOS
Written by Thierry Andreu-Ascensio with Codex

Ces mentions concernent le code original, les adaptateurs, les tests et la documentation de ce portage. Elles ne changent aucune attribution amont. Les contributions propres à ce composant sont proposées sous GPL-2.0-or-later. Voir [COPYING](COPYING). Les utilitaires MIT voisins restent séparés.

## Provenance et adaptations

- [iproute2 v7.3.0](https://git.kernel.org/pub/scm/network/iproute2/iproute2.git/tree/?id=19d1276f766daa458fb55096edb38818a7d19606), frontal ip/ip.c, Alexey Kuznetsov, GPL-2.0-or-later. L’aide globale est extraite dans upstream/usage.txt. Les noms, comparateurs et ordres du frontal et des gestionnaires sont transcrits automatiquement dans upstream/dispatch.rs et dispatch.json. La sélection, le filtre d’admission, la lecture Darwin, le modèle et le rendu Rust sont spécifiques à ce projet.
- L’index [files.json](upstream/files.json) associe chaque fichier aux empreintes et indications SPDX trouvées. L’absence de marque est signalée par review-before-reuse. Les localisations, mots de grammaire et références des manuels sont des données de travail. Aucune autorisation de réutilisation générale des fichiers non examinés n’est présumée.
- Banc C éphémère, distinct du produit. Le générateur tests/oracle.py extrait ip/ip.c et lib/utils.c (Alexey Kuznetsov, GPL-2.0-or-later), matches_color de lib/color.c (GPL-2.0), le numéro dans include/version.h et lib/json_writer.c avec include/json_writer.h (Stephen Hemminger, GPL-2.0 ou BSD-2-Clause). Les mentions originales restent dans l’archive complète. Pour l’assemblage du banc retenir GPL version 2. Les points d’entrée noyau et de changement de contexte sont neutralisés, les gestionnaires remplacés par leurs noms, les en-têtes adaptés à Darwin et les enregistrements JSON alimentés par le banc. Aucun objet du banc n’entre dans la livraison.
- [Archive source complète](https://cdn.kernel.org/pub/linux/utils/net/iproute2/iproute2-7.3.0.tar.xz), [signature](https://cdn.kernel.org/pub/linux/utils/net/iproute2/iproute2-7.3.0.tar.sign), [sommes](https://cdn.kernel.org/pub/linux/utils/net/iproute2/sha256sums.asc), [clés publiques](https://git.kernel.org/pub/scm/docs/kernel/pgpkeys.git/tree/?id=0870076e5050b2ca0c4fe3d69ffb6a3c3fc0c53d). L’archive correspondante est conservée en privé avec les clés publiques et les objets de contrôle. Le répertoire components/ip contient les sources nécessaires à la reconstruction du produit, les recettes et les changements locaux. Il n’y a eu aucune redistribution.

## English

The packaging credits apply to NovaOS contributions only. Original code is under GPL-2.0-or-later. The global usage text and ordered dispatch vocabulary originate from iproute2 7.3.0, including Alexey Kuznetsov’s ip/ip.c. The temporary, test-only C instrument also uses lib/utils.c, lib/color.c and Stephen Hemminger’s JSON writer. Use GPL version 2 for that combined instrument. No test object is linked into the product. The URLs above identify the corresponding full source and signature material. The locked archive retains original notices. Unmarked files require review before reuse. No neighboring MIT component has been relicensed.
