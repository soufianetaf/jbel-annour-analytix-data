# Fiche indicateur : maintenance prédictive (seuils, étagères, travaux)

> **Statut : proposition, à valider par la maintenance et les Méthodes.**

| Élément | Valeur |
|---|---|
| Domaine | Maintenance |
| Sources | Base `maintenance` (checklists d'atelier avec seuils bas et haut, contrôles des étagères), base `methodes` (carnet des travaux), base `gmao` (interventions sur le monobloc) |
| Copie | `ingestion.usine_maintenance` (sans contrôleur, intervenant, technicien, remarque, anomalie, action ni photo) |
| Tables | `marts.agg_equipements_seuils`, `marts.agg_etageres`, `marts.fct_travaux_methodes`, `marts.agg_monobloc_mois` |
| API | `/v1/maintenance/seuils`, `/v1/maintenance/etageres`, `/v1/maintenance/travaux-methodes` |

## Définitions

| Mesure | Définition |
|---|---|
| Hors seuil | Mesure de la checklist sous le seuil bas (lsp) ou au-dessus du seuil haut (hsp) de l'équipement |
| Diagnostic d'un équipement | **Seuil à revoir** : au moins 10 mesures et 90 % ou plus hors seuil (l'équipement ne peut pas être en défaut à chaque contrôle : le seuil saisi est faux). **Dérive à surveiller** : dernière mesure hors seuil, ou 20 % ou plus des mesures des 30 derniers jours. **Dans les seuils** : sinon |
| État d'une étagère | **À réparer** : au dernier contrôle, galet, roulement, axe ou châssis en défaut, ou 3 plateaux défectueux ou plus. **À surveiller** : un défaut au dernier contrôle ou dans les 90 derniers jours. **Bonne** : sinon |
| Travail ouvert | Statut à réaliser ou en cours ; ancienneté = jours depuis la création |

## Constats (04/12/2026)

1. **6 510 mesures** sur 105 équipements depuis février 2026 ; **28 % hors seuil**.
2. **20 équipements ont un seuil à revoir** (toujours hors seuil) : 7 à l'empileuse, 7 à la préparation, 4 au moulage. Tant que ces seuils sont faux, l'application signale des défauts qui n'en sont pas, et masque les vrais.
3. **19 équipements en dérive** : par exemple les pinces de rotation et de séparation de la dépileuse, sous leur seuil bas sur 83 % des mesures des 30 derniers jours (13,5 % pour un seuil à 14 %).
4. **Étagères** : 303 contrôlées ; **7 à réparer**, 187 à surveiller, 109 bonnes. Les plateaux sont l'élément le plus souvent en défaut.
5. **Carnet des Méthodes** : 101 travaux saisis, 97 ouverts dont **69 critiques** (four 17, préparation 15, séchoir 12).
6. **Monobloc (GMAO)** : 257 interventions (243 préventives, 14 correctives). Les durées saisies sont incohérentes (52 h en moyenne par intervention préventive) : seul le nombre d'interventions est utilisé.

## Points à valider

1. Les seuils des 20 équipements « seuil à revoir » (unités %, Hz, kW mélangées dans les checklists).
2. Les règles d'état des étagères (3 plateaux défectueux = à réparer ?).
3. La saisie des heures de début et de fin dans la GMAO du monobloc.
