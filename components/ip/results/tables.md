# Résultats par famille

| Famille | Prévus | Exécutés | Identiques | Divergents | Non comparables | Bloqués | Non exécutés |
|---|---:|---:|---:|---:|---:|---:|---:|
| darwin | 34 | 34 | 0 | 0 | 34 | 0 | 0 |
| view | 4 | 4 | 0 | 0 | 4 | 0 | 0 |
| model | 60 | 60 | 0 | 0 | 60 | 0 | 0 |
| object-prefix | 145 | 145 | 145 | 0 | 0 | 0 | 0 |
| command-prefix | 1085 | 1085 | 0 | 0 | 1085 | 0 | 0 |
| fixture | 8 | 8 | 8 | 0 | 0 | 0 | 0 |
| frontend | 308 | 308 | 228 | 80 | 0 | 0 | 0 |
| invocation | 8 | 8 | 0 | 0 | 8 | 0 | 0 |
| object | 296 | 296 | 0 | 0 | 296 | 0 | 0 |
| model-refusal | 60 | 60 | 0 | 0 | 60 | 0 | 0 |
| refusal | 27 | 27 | 0 | 0 | 27 | 0 | 0 |
| batch | 9 | 9 | 0 | 0 | 9 | 0 | 0 |
| signal | 2 | 2 | 0 | 0 | 2 | 0 | 0 |
| Total local | 2046 | 2046 | 381 | 80 | 1585 | 0 | 0 |
| Paires Linux, axe séparé | 744 | 0 | 0 | 0 | 0 | 744 | 0 |

Les blocages sont disjoints des autres non-exécutions. Le plan de paires compte les invocations du produit, reprises comprises. Le total local compte les assertions par famille. Les couples objet-verbe sans paramètres exercent la sélection et le refus. Ils ne mesurent pas la couverture de tous les attributs.

## Détail de la famille object

| Nom | Prévus | Exécutés | Identiques | Divergents | Non comparables | Bloqués | Non exécutés |
|---|---:|---:|---:|---:|---:|---:|---:|
| address | 14 | 14 | 0 | 0 | 14 | 0 | 0 |
| addrlabel | 8 | 8 | 0 | 0 | 8 | 0 | 0 |
| maddress | 7 | 7 | 0 | 0 | 7 | 0 | 0 |
| route | 18 | 18 | 0 | 0 | 18 | 0 | 0 |
| rule | 10 | 10 | 0 | 0 | 10 | 0 | 0 |
| neighbor | 12 | 12 | 0 | 0 | 12 | 0 | 0 |
| neighbour | 12 | 12 | 0 | 0 | 12 | 0 | 0 |
| ntable | 7 | 7 | 0 | 0 | 7 | 0 | 0 |
| ntbl | 7 | 7 | 0 | 0 | 7 | 0 | 0 |
| link | 13 | 13 | 0 | 0 | 13 | 0 | 0 |
| l2tp | 8 | 8 | 0 | 0 | 8 | 0 | 0 |
| fou | 5 | 5 | 0 | 0 | 5 | 0 | 0 |
| ila | 7 | 7 | 0 | 0 | 7 | 0 | 0 |
| macsec | 7 | 7 | 0 | 0 | 7 | 0 | 0 |
| tunnel | 10 | 10 | 0 | 0 | 10 | 0 | 0 |
| tunl | 10 | 10 | 0 | 0 | 10 | 0 | 0 |
| tuntap | 7 | 7 | 0 | 0 | 7 | 0 | 0 |
| tap | 7 | 7 | 0 | 0 | 7 | 0 | 0 |
| token | 9 | 9 | 0 | 0 | 9 | 0 | 0 |
| tcpmetrics | 8 | 8 | 0 | 0 | 8 | 0 | 0 |
| tcp_metrics | 8 | 8 | 0 | 0 | 8 | 0 | 0 |
| monitor | 20 | 20 | 0 | 0 | 20 | 0 | 0 |
| xfrm | 7 | 7 | 0 | 0 | 7 | 0 | 0 |
| mroute | 5 | 5 | 0 | 0 | 5 | 0 | 0 |
| mrule | 10 | 10 | 0 | 0 | 10 | 0 | 0 |
| netns | 14 | 14 | 0 | 0 | 14 | 0 | 0 |
| netconf | 5 | 5 | 0 | 0 | 5 | 0 | 0 |
| vrf | 8 | 8 | 0 | 0 | 8 | 0 | 0 |
| sr | 5 | 5 | 0 | 0 | 5 | 0 | 0 |
| nexthop | 11 | 11 | 0 | 0 | 11 | 0 | 0 |
| mptcp | 6 | 6 | 0 | 0 | 6 | 0 | 0 |
| ioam | 6 | 6 | 0 | 0 | 6 | 0 | 0 |
| help | 1 | 1 | 0 | 0 | 1 | 0 | 0 |
| stats | 4 | 4 | 0 | 0 | 4 | 0 | 0 |

## Capacités par nom

| Nom | Fonction | Lecture Darwin | Cas de lecture réussis | Effets simulés | Première sonde |
|---|---|---|---:|---:|---|
| address | do_ipaddr | partial | 4 | 3 | `ip address show` |
| addrlabel | do_ipaddrlabel | unavailable | 0 | 1 | `ip addrlabel show` |
| maddress | do_multiaddr | partial | 4 | 1 | `ip maddress show` |
| route | do_iproute | partial | 4 | 4 | `ip route show` |
| rule | do_iprule | unavailable | 0 | 1 | `ip rule show` |
| neighbor | do_ipneigh | partial | 4 | 3 | `ip neighbor show` |
| neighbour | do_ipneigh | partial | 4 | 3 | `ip neighbour show` |
| ntable | do_ipntable | unavailable | 0 | 1 | `ip ntable show` |
| ntbl | do_ipntable | unavailable | 0 | 1 | `ip ntbl show` |
| link | do_iplink | partial | 4 | 8 | `ip link show` |
| l2tp | do_ipl2tp | unavailable | 0 | 1 | `ip l2tp show` |
| fou | do_ipfou | unavailable | 0 | 2 | `ip fou show` |
| ila | do_ipila | unavailable | 0 | 1 | `ip ila show` |
| macsec | do_ipmacsec | unavailable | 0 | 3 | `ip macsec show` |
| tunnel | do_iptunnel | unavailable | 0 | 1 | `ip tunnel show` |
| tunl | do_iptunnel | unavailable | 0 | 1 | `ip tunl show` |
| tuntap | do_iptuntap | unavailable | 0 | 1 | `ip tuntap show` |
| tap | do_iptuntap | unavailable | 0 | 1 | `ip tap show` |
| token | do_iptoken | unavailable | 0 | 1 | `ip token show` |
| tcpmetrics | do_tcp_metrics | unavailable | 0 | 1 | `ip tcpmetrics show` |
| tcp_metrics | do_tcp_metrics | unavailable | 0 | 1 | `ip tcp_metrics show` |
| monitor | do_ipmonitor | unavailable | 0 | 0 | `ip monitor` |
| xfrm | do_xfrm | unavailable | 0 | 2 | `ip xfrm` |
| mroute | do_multiroute | unavailable | 0 | 0 | `ip mroute show` |
| mrule | do_multirule | unavailable | 0 | 1 | `ip mrule show` |
| netns | do_netns | unavailable | 0 | 2 | `ip netns show` |
| netconf | do_ipnetconf | unavailable | 0 | 0 | `ip netconf show` |
| vrf | do_ipvrf | unavailable | 0 | 0 | `ip vrf show` |
| sr | do_seg6 | unavailable | 0 | 1 | `ip sr tunsrc show` |
| nexthop | do_ipnh | unavailable | 0 | 1 | `ip nexthop show` |
| mptcp | do_mptcp | unavailable | 0 | 1 | `ip mptcp endpoint show` |
| ioam | do_ioam6 | unavailable | 0 | 1 | `ip ioam namespace show` |
| help | do_help | usage | 0 | 0 | `ip help` |
| stats | do_ipstats | partial | 2 | 1 | `ip stats show` |

Les alias réutilisent les effets du gestionnaire canonique. Les lectures avec paramètres, les événements et les refus sur données fictives figurent dans les autres familles. Les indices du modèle commencent à zéro.
