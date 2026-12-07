# Lot 01 · Qualification des 7 et 8 décembre 2026

[English](README.en.md) · [Mesures](../benchmarks/README.md) · [Recette](../docs/reproduction.md) · [Correspondance](../provenance/README.md)

## Périmètre vérifié

Source NovaOS `e13e51375bcefc0087fc3c4ce2d5f9cb3c6596d9`. Le dépôt extrait contient les treize commandes ordinaires et sépare les portages. Le monorepo reste la référence jusqu’à décision MOE. Aucun autre composant n’a été migré.

| Contrôle | Résultat et portée |
|---|---|
| Historique de diffusion | 30 projections, 191 commits projetés distincts avant le commit de livraison. Sur les parcours par branche, 1 042 comparaisons de métadonnées et 37 087 entrées de fichiers contrôlées. Les totaux par branche comptent les ancêtres communs plusieurs fois. |
| Reconstitution | 29 projections secondaires reconstituées dans des dossiers jetables. Ce contrôle vérifie les fichiers sélectionnés. Il ne qualifie pas les autres portages. |
| Assemblage invité | Q35 x86_64 et ArmVirt AArch64 GICv2 sous TCG, P9 en secteurs 512 et 4 096. Les treize commandes passent dans les quatre profils. Création existante refusée, lecture après copie et déplacement, fermeture de session et vérification P9 hors invité, dont récupération du témoin de contenu. |
| Admission ordinaire | Dans les quatre sessions, OD et CUT restent inconnues et renvoient 127. Aucun EXEC_TICKET, nouveau rôle ou changement de délégation. |
| Contrats | 48 sélecteurs. Contrôle du générateur à la compilation. Comparaison au SHA source des fichiers ABI, noyau, shell et nova-system. Aucun élargissement de capacités introduit. Ce contrôle ne réexerce pas chaque appel système. |
| Darwin ARM64 | OD extrait, 1 621 comparaisons avec GNU 9.12 sans divergence sur ce corpus. Voir les injections séparées ci-dessous. |
| CUT initial | 1 998/1 998 sur Darwin avec le banc initial. Contrôle des deux manifestes de livraison. Aucun nouveau rejeu natif signé de CUT. |
| CUT adapté | 1 992/1 998 avec le prédicat initial. Les six écarts portent sur le mot « Syntaxe » absent du nouveau format français, pour deux options et trois locales. L’aide demeure en français. Comparaison intégrale du format de main sur deux constructions, six locales et deux options, 24/24. Le test initial conserve son résultat négatif. |
| OD signé | 338 exécutions réussies. Les 110 cas complets passent sur x86_64/P9-512, x86_64/P9-4096 et AArch64/P9-512. Sur AArch64/P9-4096, huit cas ciblés passent après vérification des empreintes identiques du noyau, de l’ISO et du paquet ARM. Les 102 autres cas n’ont pas été rejoués sur cette géométrie. |
| Firmware du laboratoire | Verrou exclusif. Une copie inactive par architecture et campagne. Vérification de PK, KEK, db et dbx avant et après chaque démarrage, contrôle du journal de variables, suppression des copies et comparaison des originaux. Aucune écriture sur un magasin d’origine. |

### Écarts rencontrés

Au premier démarrage Q35, le test attendait le nombre 127 dans la réponse spontanée de nsh. Le shell affiche le diagnostic et conserve le statut dans `$?`. La recette interroge maintenant ce statut avant toute autre commande et exige les deux observations. La première tentative reste inscrite comme échec du banc. Le rejeu a utilisé la même copie contrôlée.

Cargo détectait deux racines de workspace imbriquées. Le manifeste autonome exclut les workspaces historiques du pont temporaire. Le verrou d’origine de CUT adapté omet nova-system. Son complément hors ligne reste isolé dans la recette. Ni la source ni le verrou historique n’ont été réécrits.

### Reproductibilité et limites

[builds.json](builds.json) donne les SHA par architecture. Les treize ELF autonomes sont identiques dans les quatre constructions comparées. Les deux noyaux de l’assemblage effectivement testé et leurs commandes ont été reconstruits à l’identique au même chemin. Une seconde paire à chemin fixe confirme cette propriété. L’emplacement de construction peut changer les octets des assemblages historiques et des portages. Il n’y a pas de garantie de reproductibilité entre chemins ou chaînes d’outils quelconques.

Dans le fichier, `kernels` suit l’ordre assemblage testé, témoin du monorepo, deux reconstructions à chemin fixe. `variants` donne les deux constructions comparées puis le rejeu dans une autre arborescence. `integrated` désigne les ELF du profil invité, `reference` le témoin et `fixed` la seconde paire. Seuls 7 ELF autonomes AArch64 et 3 x86_64 sont identiques aux ELF de l’assemblage testé. Les verdicts invités s’appliquent à cet assemblage des sources extraites via le constructeur historique. Ils ne valent pas exécution de chaque binaire autonome différent.

Les cinq suites Darwin conservent trois divergences historiques avec GNU 9.12. Les tests différentiels concernés restent en échec. Pour deux fermetures de descripteurs (masques 1 et 5), Nova restitue intégralement les données initialisées. Après -j1 sur un répertoire suivi du fichier, le statut vaut 1 de part et d’autre et les diagnostics sont identiques. Le contrôle indépendant décode les mots octaux et retrouve les 32 768 octets et leurs adresses chez Nova. GNU s’arrête prématurément. Voir le [constat antérieur](https://github.com/NaviStorm/NovaOS/blob/dd1591fe696f7f68246691c384fd21c1930c29ca/livraison-od-0240/DIVERGENCE-LECTURE.md) et [le contrôle](../tests/check_io.py). Les nombres entre parenthèses comptent les observations de od-close-faults (6), od-io (114), od-options (114), od-read-faults (3), od-regressions (86). Les observations descriptives sans verdict sont identifiées dans [host.json](host.json). Les injections restent limitées aux processus de test.

Sur le dernier profil ARM, les cas 1, 6, 9, 11, 12, 79, 80 et 82 de la liste numérotée à partir de 1 exercent fichier, tube, longueur nulle, format détaillé, dépassement, jonction de deux fichiers, argument invalide et version. Ce ciblage évite de répéter les conversions indépendantes de la géométrie. La campagne ne couvre pas tous les cas possibles de panne.

Les [résultats structurés](results.json) donnent les contrôles des magasins, les empreintes et les observations. Dans les cas OD, le statut et les deux sorties hexadécimales indiqués sont les valeurs attendues. Le banc marque le cas réussi seulement après comparaison exacte des deux flux complets bornés et du statut. Le cas de version vérifie l’identité NovaOS. Les temps incluent les opérations du banc. Les clés, paquets fictifs et traces privées sont exclus de la diffusion.

Aucune qualification de production d’OD ou CUT. Aucun essai matériel, UTM ou Rosetta. Aucun changement du noyau, de l’ABI, de la politique de signatures ou des baux. A8 reste fermé. Les portages suspendus restent suspendus. La bascule de référence, la poursuite vers NovaFS et toute admission ordinaire relèvent de décisions distinctes.
