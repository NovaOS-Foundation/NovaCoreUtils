# Mesures du lot 01 / Lot 01 measurements

Une session par profil et par ensemble de sources. Temps muraux côté hôte, en millisecondes. La somme couvre les quinze opérations réussies, dont les deux lectures cat. Elle exclut le refus mkdir et les deux recherches de commande. La mesure va de la soumission au retour de l’invite et inclut la console série et les diagnostics de test. Le RSS est celui du processus QEMU après les commandes, en Kio. Il ne mesure pas la mémoire propre des utilitaires.

One session per profile and source set. Host wall times in milliseconds. The sum covers successful operations, including both cat reads. It excludes the rejected mkdir and two command lookups. Each sample spans submission through the prompt, including serial output and test diagnostics. RSS is the QEMU process after the commands, in KiB. It does not measure per-command memory.

| ISA | P9 | Invite source / Source prompt | Invite lot / Lot prompt | Somme source / Source sum | Somme lot / Lot sum | RSS lot |
|---|---:|---:|---:|---:|---:|---:|
| x86_64 | 512 | 2032.34 | 1741.67 | 600.495 | 549.661 | 246128 |
| x86_64 | 4096 | 1768.77 | 1743.45 | 583.477 | 565.203 | 243952 |
| aarch64 | 512 | 5756.43 | 5766.37 | 610.022 | 585.197 | 358976 |
| aarch64 | 4096 | 5729.89 | 5712.51 | 618.941 | 586.815 | 325776 |

## OD

La durée inclut la réauthentification, le lancement signé, le transport série et la récupération des résultats. Les requêtes et les octets attendus figurent dans [results.json](../qualification/results.json).

Duration includes reauthentication, signed launch, serial transport and result retrieval. See [results.json](../qualification/results.json) for requests and expected bytes.

| ISA | P9 | Cas / Cases | Médiane / Median (ms) |
|---|---:|---:|---:|
| x86_64 | 512 | 110 | 19736.399 |
| x86_64 | 4096 | 110 | 13869.203 |
| aarch64 | 512 | 110 | 19840.742 |
| aarch64 | 4096 | 8 | 13718.389 |

Contrôle indicatif sous TCG, 384 Mio. Un seul vCPU pour la session ordinaire, deux pour OD. Même géométrie et mêmes volumes initiaux pour la comparaison ordinaire. Les sessions sont espacées dans le temps et les charges de l’hôte peuvent varier. Aucune conclusion statistique sur une accélération ou une absence de régression de performance. Aucun objectif de production certifié.

Indicative TCG checks at 384 MiB. One vCPU for ordinary sessions and two for OD. Matching geometry and initial ordinary volumes. Sessions took place at different times with possible host load variation. These samples establish neither a statistically significant speedup nor performance equivalence. No production target is certified.

Recettes / Recipes · [FR](../docs/reproduction.md) · [EN](../docs/reproduction.en.md). Les bancs historiques restent aux révisions du [registre](../provenance/branches.md). Historical benchmarks remain pinned there.
