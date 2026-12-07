# NovaCoreUtils

[English](README.en.md) · [Construction et essais](docs/reproduction.md) · [Qualification](qualification/README.md) · [Provenance](provenance/README.md)

Le lot 01 extrait les commandes ordinaires de [NovaOS](https://github.com/NaviStorm/NovaOS/tree/e13e51375bcefc0087fc3c4ce2d5f9cb3c6596d9). La MOE doit encore décider du basculement de la source de référence. Jusque-là, le monorepo reste l’autorité de livraison. Ce dépôt privé ne définit aucune nouvelle version stable.

| Usage ordinaire dans la révision source | Commandes |
|---|---|
| Parcours | `pwd ls` |
| Lecture et comptage | `cat head tail more wc` |
| Modification | `mkdir rmdir touch cp mv rm` |

Les treize cibles Cargo conservent leurs sources Rust et leurs modules communs dans `components/coreutils/`. La sonde historique n’est pas une quatorzième commande. Le numéro 0.20.0 du manifeste reprend celui des composants historiques. Il ne définit ni la version de l’ABI ni celle du SDK.

## Portages

Les [références](provenance/branches.md) séparent les portages de la ligne ordinaire. Chaque branche de sources est une projection historique. Utiliser les outils du présent `main` pour reconstituer les dépendances. Certains portages restent uniquement en garde locale. Aucun statut de production ne découle de l’extraction.

* OD repart du parent du lot partagé gelé. Seuls les correctifs propres aux entrées et sorties Darwin ont été repris séparément. Voir la [séparation des historiques](provenance/README.md).
* CUT conserve sa livraison initiale, les campagnes ARC-027 et l’adaptation du monorepo dans trois références différentes.
* Dans la session ordinaire testée, les deux commandes restent inconnues avec le statut 127. Le banc signé dispose de son propre profil. Aucune capacité, aucun bail et aucun sélecteur n’ont été ajoutés.

## Construction rapide

Avec les dépendances hors ligne installées, définir `OS_SOURCE` sur le monorepo et `WORK` sur un nouveau répertoire de construction sous OS-build/NovaCoreUtils.

```sh
python3 -B tools/prepare.py "$OS_SOURCE" "$WORK"
python3 -B tools/build.py "$WORK" ordinary "$WORK/target"
python3 -B tests/verify_history.py "$OS_SOURCE"
```

La compilation utilise les objets Git verrouillés du monorepo. Le paquet SDK public seul ne suffit pas. Les recettes et rapports datés sous `novaOS/` décrivent leur révision historique. Certaines références y nécessitent l’arbre source complet.

## Droits

[Licence MIT](LICENSE) pour les sources NovaOS concernées. Conserver les [notices tierces](notices/README.md) et les licences propres aux dépendances. NovaFS reste sous MPL-2.0 dans son dépôt source. Les oracles GNU s’exécutent séparément.
