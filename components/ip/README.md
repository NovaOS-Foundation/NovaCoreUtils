# ip sur macOS Apple Silicon

[Exécutable local](/Users/thierry/SynologyDrive/Personnel/StudioProjects/OS-build/NovaCoreUtils/ip-iproute2/mac20261213/livraison/ip) · [Qualification](QUALIFICATION.md) · [English](README.en.md) · [Licences](NOTICE.md)

```sh
/Users/thierry/SynologyDrive/Personnel/StudioProjects/OS-build/NovaCoreUtils/ip-iproute2/mac20261213/livraison/ip link show dev lo0
/Users/thierry/SynologyDrive/Personnel/StudioProjects/OS-build/NovaCoreUtils/ip-iproute2/mac20261213/livraison/ip -4 address show dev lo0
/Users/thierry/SynologyDrive/Personnel/StudioProjects/OS-build/NovaCoreUtils/ip-iproute2/mac20261213/livraison/ip -6 address show dev lo0
/Users/thierry/SynologyDrive/Personnel/StudioProjects/OS-build/NovaCoreUtils/ip-iproute2/mac20261213/livraison/ip -j address show dev lo0
/Users/thierry/SynologyDrive/Personnel/StudioProjects/OS-build/NovaCoreUtils/ip-iproute2/mac20261213/livraison/ip -br link show dev lo0
```

SHA-256 du binaire livré `e7d3e601dc536158cdcd3032b37c6b8b974f4d0667cb6b5b2a16f6b40a531958`

Le chemin complet évite les collisions avec un autre programme nommé `ip`. Aucune installation ni configuration. L’aide globale énumère la grammaire de référence. Elle comprend des fonctions indisponibles. L’aide seule renvoie 255. La version porte une mention de lecture seule.

Pour les exemples suivants, définir une variable de travail dans le terminal courant.

```sh
IP=/Users/thierry/SynologyDrive/Personnel/StudioProjects/OS-build/NovaCoreUtils/ip-iproute2/mac20261213/livraison/ip
"$IP" -s -s -d link show dev lo0
"$IP" -j -p addr show scope host dev lo0
"$IP" -4 route show default
"$IP" -6 route show
"$IP" -j route show table all
"$IP" route get 127.0.0.1
"$IP" route get ::1
"$IP" -j neighbor show
"$IP" -6 neighbour show
"$IP" -j maddress show
"$IP" -j stats show dev lo0
printf '%s\n' 'link show dev lo0' 'addr show dev lo0' | "$IP" -batch -
```

## Interpréter les résultats

| Champ | Source Darwin et limite |
|---|---|
| ifname, ifindex | Nom UTF-8 et index AF_LINK dans getifaddrs. Le vrai nom prime sur le repli ifN. Un index absent ou une incohérence entraîne une erreur. |
| flags, mtu, link_type, address | IFF et if_data.ifi_mtu en octets, type et adresse de sockaddr_dl. UP dans la vue brève indique le drapeau administratif. RUNNING ne démontre aucune connectivité. Type IFT inconnu conservé sous forme numérique en détail. |
| addr_info | AF_INET ou AF_INET6, adresse numérique, longueur du masque contigu en bits, destinataire point à point ou diffusion si disponible. Zone IPv6 portée par l’interface. Aucun nom résolu. |
| scope | Projection par classe d’adresse, host pour la boucle, link pour le lien local, global sinon. La projection ne présume ni routabilité publique ni portée Linux attribuée. -N traduit ces trois valeurs en 254, 253 et 0. |
| stats64 | NET_RT_IFLIST2 et if_data64. Octets, paquets, erreurs, pertes à la réception, collisions à l’émission. Le second -s ou -d avec -s ajoute les compteurs multicast. -h et -iec changent l’unité du texte, les entiers JSON gardent leur précision. |
| dst, gateway, dev, mtu | NET_RT_DUMP, RTAX_DST/GATEWAY/NETMASK, rtm_index, rmx_mtu non nul en octets. La passerelle requiert RTF_GATEWAY et une adresse de même famille. Une longueur inconnue est omise. Aucun poids de route Linux. |
| table local, derived_scope, lookup | Filtres dérivés de RTF_LOCAL ou boucle et des drapeaux de passerelle. Longest prefix sur routes utilisables de boucle, conservation des égalités. `lookup snapshot` signale le calcul local. Aucune consultation active du noyau. |
| lladdr | Entrée RTF_LLINFO et passerelle AF_LINK de la table existante. Exclusion des adresses propres sur l’interface, de la boucle, du multicast et des drapeaux local ou diffusion. Champ absent si l’adresse de lien manque. Aucun état NUD déduit. |
| maddress | getifmaddrs, groupes de lien et IP actuellement inscrits. La présentation est plate. |

Un zéro observé dans un compteur est un entier. Un champ inconnu reste absent. Une sélection vide donne `[]` en JSON compact et le statut 0. Un échec de lecture produit un diagnostic et un statut non nul. Les lectures successives peuvent varier. Deux relevés d’identité encadrent les lectures complémentaires. Un changement transitoire entre eux peut échapper au contrôle.

## Syntaxe prise en charge

Les préfixes sont sensibles à la casse. `a` sélectionne address, `r` route, `n` neighbor et `link s` sélectionne set et échoue. Utiliser `link sh` ou `link show`. Le sélecteur d’interface accepte le nom ou `ifN` pour l’index décimal N. `-4`, `-6`, `-0`, `-family`, `-o`, `-br`, `-j`, `-p`, `-d`, `-s`, `-h`, `-iec`, `-N`, `-color=auto|always|never` sont partiels selon l’objet. La couleur est réservée au texte. Les chemins de rendu sont détaillés dans [render.rs](src/render.rs).

Les filtres d’adresse incluent `dev`, `to PREFIX`, `up`, `down`, `type` et `scope`. Les routes utilisent IPv4 par défaut. `table all` admet les deux familles. `default`, `exact`, `root`, `match`, `via`, `dev`, `oif`, `scope` et `table local` ont une interprétation locale. Le voisinage accepte `to`, `dev`, `proxy` et `nud all`. La recherche de voisin exige une adresse et un périphérique et filtre le cache lu.

Un lot contient une commande par ligne sans le nom ip. Le dièse commence un commentaire et une barre oblique inverse devant LF prolonge la ligne. Les guillemets simples ou doubles peuvent entourer un mot. `-force` poursuit après le refus d’une commande et conserve le statut global d’échec. Les erreurs lexicales arrêtent la lecture. Chaque commande relit son propre instantané. Le mode JSON produit un tableau indépendant par commande réussie.

## Reconstruire et contrôler

Depuis ce dossier, avec les outils déjà disponibles et un répertoire parent de lot privé neuf sous OS-build/NovaCoreUtils/ip-iproute2. Le script requiert un Mac arm64, clang, le SDK et rustc. Aucune dépendance Cargo. Ne pas réutiliser un dossier de livraison existant.

```sh
ROOT=/Users/thierry/SynologyDrive/Personnel/StudioProjects
B="$ROOT/OS-build/NovaCoreUtils/ip-iproute2"
A="$ROOT/OS-archives/NovaCoreUtils/ip-iproute2"
mkdir -m 700 "$B/construction-neuve"
./build.sh "$B/construction-neuve/livraison"
./tests/replay.sh "$B/rejeu-neuf" "$A/rejeu-neuf" "$A/mac20261213/inputs"
```

Le rejeu requiert aussi Python 3, xz, GnuPG et les outils numériques Apple du banc. Les entrées signées et les objets de provenance résident dans le lot privé. La recette vérifie ces entrées, régénère l’inventaire, compile en série, vérifie les refus et écrit les flux privés dans le nouveau lot. Contrôler les lecteurs avant de nettoyer ce rejeu. Ne jamais exécuter les suites réseau amont. La recette Linux séparée est limitée à un futur laboratoire Linux isolé et autorisé. Voir les [résultats par objet](results/tables.md).
