# Fiche indicateur : planning des livraisons et transport de l'argile

> **Statut : proposition, à valider par l'ADV, la logistique et les achats.**

| Élément | Valeur |
|---|---|
| Domaines | Ventes (planning des livraisons), Achats (transport de l'argile) |
| Sources | Application de l'ADV (`adv.livraisons`) ; Sage X3 `XTRARH` (bons de transport : carrière, transporteur, distance) et `XTRARD` (trajets des camions) |
| Copie | `ingestion.usine_adv` (sans le prénom du commercial ni les observations) ; `ingestion.x3_achats` (sans CIN du chauffeur, magasinier ni observation) |
| Tables | `marts.fct_livraisons_planifiees`, `marts.agg_transport_argile_mois` |
| API | `/v1/ventes/livraisons-planifiees` (rien pour un représentant : le planning n'indique pas le représentant), `/v1/achats/transport-argile` |

## Définitions

| Mesure | Définition |
|---|---|
| Statut d'une livraison | livrée (tous les voyages prévus livrés), partielle, non livrée |
| En retard | Date prévue passée et voyages restants ; retard = jours depuis la date prévue |
| Taux de livraison | Voyages livrés / voyages prévus, pour les livraisons dont la date est passée |
| Date prévue | Vide si hors de 2020-2035 (faute de saisie, contrôle `assert_adv_date_livraison_plausible`) |
| Trajet d'argile | Une ligne de `XTRARD` : un camion de la carrière à l'usine. Date du trajet, à défaut celle du bon |
| Tonnes | Quantité du trajet, gardée entre 1 et 60 t (un camion ne porte pas plus) |
| Carrière | Écritures harmonisées (« BENI YAKHLAF » → « BENI YAKHLEF ») |

**Non utilisés** : le compteur kilométrique du camion (`XKM`, ce n'est pas la distance du trajet : la distance vient du bon) ; les heures d'entrée et de sortie (`XHENT`, `XHSOR`) donnent 5 minutes en moyenne, sans doute le passage à la bascule : à confirmer avant de s'en servir.

## Constats (04/12/2026)

1. **Planning de l'ADV** (depuis octobre 2026) : pour les livraisons dont la date est passée, **491 voyages livrés sur 742 prévus (66 %)**.
2. **86 commandes en retard, 251 voyages à livrer**, surtout vers Casablanca (106), Marrakech (46) et Témara (17) ; le plus ancien retard : 51 jours.
3. 4 livraisons ont une date prévue aberrante (par exemple l'an 26 pour 2026).
4. **Transport de l'argile** : environ 1 000 trajets et 30 000 t par mois en 2026. En novembre : **Gara 18 620 t (542 trajets), Tnine Toualaa 12 442 t (524 trajets)**. Les mêmes argiles que dans les recettes de la préparation (`docs/indicateurs/preparation.md`).
5. Un transporteur, AGLO SABLE, porte la plus grande part des tonnes en 2026.

## Points à valider

1. Le sens des heures d'entrée et de sortie des camions (bascule ou chargement ?).
2. Le planning de l'ADV : toutes les livraisons y sont-elles saisies ? Le lien avec les livraisons Sage X3 (`num_bc` n'est rempli que pour 69 lignes sur 371).
3. Faut-il suivre le taux de livraison par commercial ? Il faudrait alors le code Sage X3 du représentant dans le planning, pas son prénom.
