# Lire la correspondance

[English](README.en.md)

Le dépôt source est NaviStorm/NovaOS. [sources.json](sources.json) fixe le SHA initial, le nom historique, la pointe de la projection avant ajout des outils de migration et les nombres de chemins retenus ou conservés ailleurs à cette pointe. Pour chaque clé historique, [history.json](history.json) donne chaque SHA de son ascendance source et le couple SHA projeté ou nul, motif. La même révision peut avoir plusieurs projections. Le commit de livraison qui ajoute les outils n’a pas de prédécesseur équivalent dans le monorepo.

| Motif | Interprétation |
|---|---|
| projected | Arbre limité au composant. Les parents sont projetés dans leur ordre, avec contraction des parents identiques ou déjà ancêtres. |
| unchanged | La sélection complète locale reste inchangée. Réutilisation de la pointe projetée. |
| outside | Aucun historique du composant à cette étape. |
| host-only | Correction OD limitée aux fichiers Darwin identifiés ci-dessous. |
| frozen | Commit partagé explicitement exclu. |
| external-evidence-or-dependency | Preuve ou dépendance restée à sa référence historique. |

Les auteurs, responsables de commit, dates, fuseaux et messages des commits conservés sont repris octet par octet. L’identifiant d’un commit change avec l’arbre ou les parents. Une éventuelle signature de l’objet initial ne se transfère pas. La vérifier sur l’original. Le contenu des fichiers conservés est identique, avec déplacement de `components/LICENSE` vers la racine. Les révisions de portage incluent le socle commun pertinent à leur date.

Le filtre de diffusion écarte notamment les fichiers binaires, chemins personnels et relevés privés. Un commit déjà retenu dans la projection complète peut ainsi ne plus changer de fichier dans la projection de diffusion. Certains scripts historiques appellent des pièces restées dans la livraison d’origine. Les reconstruire à partir de la référence verrouillée. Ne pas utiliser les anciens chemins absolus. Les correspondances complètes des travaux strictement locaux restent dans l’archive privée.

## OD

Base de séparation `4b648031698f6855ee6caa88458ef1f2d27b9ed5`. La modification partagée `33bfa7c67cc805b56ccb81619774ee54005b2fcb` reste gelée. La projection reprend seulement les versions de host.rs et platform.rs des corrections 4879391f, f822baba et c8957b28, dans cet ordre. Le dernier commit change seulement host.rs. Les autres fichiers, dont args.rs, engine.rs et float.rs, restent au parent. Les trois SHA complets figurent dans la correspondance. Les huit témoins E/S séparés et leur provenance figurent dans [tests/od-io](../tests/od-io/sources.json). Aucun de ces huit chemins n’a été modifié par le lot gelé.

La pointe historique dd1591fe conserve les rapports postérieurs. Les anciens paquets signés et leurs mesures ne qualifient pas le nouvel ELF. L’archive privée d’origine a été contrôlée sur 14 empreintes. Les tests signés de cette extraction réutilisent uniquement une genèse fictive et le noyau du banc historique. Ils ne changent aucun droit ordinaire.

## CUT

Les deux premiers liens identifient les projections archivées. Le troisième ouvre l’arbre exact conservé par le tag d’archive. Voir la [procédure de restauration](restauration.md).

[sources/cut](https://github.com/NovaOS-Foundation/NovaCoreUtils/blob/543aeb997dc2edca011e4ed5123c615a3c9eeb27/provenance/sources.json#L44-L50) conserve la projection initiale. [sources/cut-bancs-v0300](https://github.com/NovaOS-Foundation/NovaCoreUtils/blob/543aeb997dc2edca011e4ed5123c615a3c9eeb27/provenance/sources.json#L51-L57) conserve celle des campagnes ARC-027. Les deux manifestes d’origine ont été vérifiés sur 72 puis 138 entrées. Leurs empreintes sont dans [cut.json](cut.json). [lab/cut-main](https://github.com/NovaOS-Foundation/NovaCoreUtils/tree/d6f459e64b48bb3dfc6ef068b39308d23c481cfc) isole l’adaptation de main. Le verrou de cette dernière ne mentionnait plus toutes ses dépendances. La recette place le verrou résolu hors ligne uniquement dans la copie de construction. Aucun des trois états ne vaut admission ordinaire.

## Retour arrière

Suspendre l’usage du dépôt extrait. Reprendre le monorepo et ses références inchangées. Vérifier les SHA attendus et les états locaux avant toute reprise. Ne pas réécrire les références ni réinjecter les index sauvegardés en place. Les preuves privées et le guide de restauration indépendant restent hors GitHub. La migration suivante et le changement d’autorité attendent la MOE.
