# Consignes NovaCoreUtils

Lire également les consignes communes de OS-Foundation lorsqu’elles sont présentes. Vérifier les SHA, la branche et les modifications locales avant toute intervention. Conserver les sources historiques, leurs licences et la correspondance de provenance. Ne jamais pousser en masse les branches ou les références de ce dépôt. Des historiques privés coexistent localement avec les projections publiables.

Le monorepo reste la référence jusqu’à décision MOE. Les portages restent suspendus hors mandat explicite. Maintenir le gel de 33bfa7c6. Aucun lancement spécial par commande, aucune extension de droits, aucun changement du noyau ou de l’ABI dans cette migration. Ne pas annoncer OD ou CUT en production.

Utiliser OS-build/NovaCoreUtils pour les assemblages privés et temporaires et OS-archives/NovaCoreUtils pour les preuves durables. Conserver 30 Gio libres. Protéger les clés, journaux privés et états locaux. Ne jamais versionner les dépendances reconstituées, images ou paquets signés du laboratoire.

Pour QEMU, respecter le verrou partagé de OS-worktrees et les règles de la plateforme. Une seule copie inactive par profil et campagne. Vérifier les bases avant et après chaque démarrage, préserver les originaux en lecture seule, arrêter en cas d’écart, retirer les copies et vérifier les originaux. Aucun matériel physique. A8 fermé.

Pour publier, vérifier la destination GitHub privée, toutes les réécritures et références, utiliser un refspec explicite par branche et relire les SHA distants. Documenter en français et en anglais les limites, mesures et résultats applicables. Ne migrer aucun autre composant sans nouvelle décision.
