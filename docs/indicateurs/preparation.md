# Fiche indicateur : préparation de l'argile et recettes

> **Statut : proposition, à valider par la production (préparation).**

| Élément | Valeur |
|---|---|
| Domaine | Production |
| Sources | Application de la préparation (`Preparation_prod`) : 6 doseurs d'argile, 3 doseurs d'additifs (charbon, coke brut, biomasse), consommations (`consomation_additifs`), production et heures (`prod_vs1_2_c3`) |
| Copie | `ingestion.usine_preparation` (sans le nom de l'opérateur) |
| Table | `marts.agg_preparation_jour` (un jour) |
| API | `/v1/production/preparation-mois`, `/v1/production/preparation-recettes` |

## Définitions

| Mesure | Définition |
|---|---|
| Recette d'un relevé | Débit de chaque matière sur le convoyeur C3 (kg par mètre), somme des doseurs qui la portent ; 0 pour un doseur à l'arrêt. Relevés en fin de poste (7 h 30, 15 h 30, 23 h 58) |
| Recette du jour | Moyenne des relevés du jour |
| Part d'une argile | Débit de cette argile / débit total d'argile. Argiles : Toualaa, El Gara, Ben Slimane ; recyclés = casse cuite + rebuts courts et casse sèche |
| Additifs pour 100 kg | (Coke + biomasse + charbon) / argile × 100, en débit |
| Argile préparée, coke consommé, tonnage, heures | Relevés **cumulés depuis le début de la journée** (le relevé de 7 h 30 vaut environ un tiers de celui de 23 h 58) : le total du jour est le dernier relevé. Journée complète : dernier relevé après 22 h |
| Heures à vide | Heures de marche à vide des deux broyeurs (et des deux mélangeurs) |
| Résultats | kWh et coke par tonne cuite (`agg_energie_jour`), pertes de poids (`agg_pertes_poids_jour`), le même jour |

**Lecture des résultats** : une brique préparée sèche, puis cuit les jours suivants. Les comparaisons se font sur des semaines ou des groupes de jours, jamais sur un jour seul ; un écart entre deux recettes est une piste à tester, pas une preuve (la saison et la cadence jouent aussi).

## Constats (04/12/2026)

1. **La recette a beaucoup changé en 2026** : la Toualaa passe de 14 % de l'argile (mai) à 51 % (décembre) ; la Ben Slimane n'est plus utilisée depuis août ; les recyclés vont de 0 % (février-mars) à 29 % (août). Additifs : 3,1 à 6,5 kg pour 100 kg d'argile selon le mois.
2. **Recyclés et électricité** (12 mois, jours mesurés) : **37,8 kWh/t sans recyclés, 35,6 avec moins de 15 %, 33,9 avec 15 % ou plus** ; coke du four 30,3 kg/t sans recyclés, 26,9 avec 15 % ou plus. À tester sur quelques semaines avec une part de recyclés stable.
3. Environ **1 040 à 1 170 unités d'argile préparée par jour** (tonnes, à confirmer) et 8 de coke.
4. **Broyeurs à vide : 0,5 à 1,2 h par jour** selon le mois.

## Points à valider

1. L'unité des quantités de `consomation_additifs` et `prod_vs1_2_c3` (tonnes ?).
2. Le délai entre la préparation et la cuisson, pour rapprocher une recette des résultats de SES briques.
3. La correspondance entre les argiles A à F des consommations et les doseurs.
