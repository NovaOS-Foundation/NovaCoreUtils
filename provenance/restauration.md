# Consulter CUT et les historiques du lot 01

[English](restoration.md) · [Registre des SHA](branches.md) · [Provenance](README.md)

Les noms du registre restent les clés de `tools/port.py` et de [sources.json](sources.json). Pour retrouver un ancien lien `tree/sources/…`, chercher son suffixe dans le registre. Un ancien favori par nom peut cesser de fonctionner. Les commandes ordinaires de main se construisent sans restaurer les portages.

## Dépendances accessibles sur GitHub

La révision NovaCoreUtils verrouillée par le raccordement NovaOS est [`543aeb997dc2edca011e4ed5123c615a3c9eeb27`](https://github.com/NovaOS-Foundation/NovaCoreUtils/tree/543aeb997dc2edca011e4ed5123c615a3c9eeb27). Elle reste dans l’ascendance de main. Utiliser un dépôt complet ou vérifier la présence de ce commit dans une copie à historique limité.

Pour CUT, exécuter ce contrôle depuis NovaCoreUtils. Le tag d’archive conserve le commit de laboratoire. Il ne valide aucune livraison stable ni exécution ordinaire. En cas d’écart, arrêter sans déplacer le tag.

```sh
set -eu
git fetch --no-tags https://github.com/NovaOS-Foundation/NovaCoreUtils.git \
  refs/tags/archive/cut-main:refs/tags/archive/cut-main
test "$(git rev-parse 'refs/tags/archive/cut-main^{commit}')" = d6f459e64b48bb3dfc6ef068b39308d23c481cfc
test "$(git rev-parse 'd6f459e64b48bb3dfc6ef068b39308d23c481cfc:components/cut')" = 43cc01c042fca5abf1aa357f6407b24eab6c378c
```

Le verrou d’assemblage reste applicable. SHA-256 attendu pour le contenu de `components/cut` selon le vérificateur NovaOS, `692240adcf02be8ce91cb500af14af6fda0058a664275e972a65ccd2056882a5`. Conserver la clé logique `lab/cut-main`.

## Restaurer les 28 projections sources

1. Relever dans le registre la clé, la révision NovaOS et le SHA projeté. Le [détail par commit](history.json) explique les exclusions. Un SHA de provenance seul ne permet pas de télécharger les objets archivés.
2. Demander au dépositaire autorisé la restitution privée du lot 01C. Suivre sa fiche `REPRISE.md` et contrôler les empreintes des trois archives chiffrées. Utiliser `restaurer.py` avec une destination privée neuve. Exiger une vérification Git complète et la correspondance des 75 pointes, 409 commits et 5 848 objets. Garder la clé et les données privées hors des dépôts publiables.
3. Définir `ARCHIVE` comme chemin absolu du dépôt nu `NovaCoreUtils.git` restitué. Dans une copie de travail privée neuve de main, récupérer CUT comme ci-dessus. Importer uniquement les anciennes références de diffusion depuis la photographie `refs/remotes/origin` de la restitution. Ne jamais publier en miroir le dépôt privé.

```sh
set -eu
: "${ARCHIVE:?}"
git fetch --no-tags --no-write-fetch-head "$ARCHIVE" \
  'refs/remotes/origin/sources/*:refs/archive/lot01/sources/*'
python3 - <<'PY'
import json, pathlib, subprocess

def resolve(ref):
    return subprocess.check_output(
        ["git", "rev-parse", "--verify", ref + "^{commit}"], text=True
    ).strip()

for key, row in json.loads(pathlib.Path("provenance/sources.json").read_text()).items():
    if key == "main":
        ref = row["projection"]
    elif key == "lab/cut-main":
        ref = "refs/tags/archive/cut-main"
    else:
        ref = "refs/archive/lot01/" + key
    if resolve(ref) != row["projection"]:
        raise SystemExit(key)
PY
git fsck --full --strict
```

Pour consulter une seule projection, utiliser `git -C "$ARCHIVE" show SHA:chemin` en remplaçant le SHA et le chemin. Les [recettes historiques](../docs/reproduction.md) et `tests/verify_history.py` nécessitent aussi les objets NovaOS d’origine. En l’absence des archives, suspendre ces vérifications. Aucune reprise de portage ni levée du gel OD ne découle de la restauration.
