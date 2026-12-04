# Fiche indicateur : effectifs, présence et recrutement (agrégés)

> **Statut : proposition, à valider par le responsable RH et la direction.**

| Élément | Valeur |
|---|---|
| Domaine | Ressources humaines |
| Responsable métier | Responsable RH |
| Sources qui font foi | Serveur de l'usine : base `RH` (application RH, candidatures) ; base `pointage` (pointeuses) |
| Tables | `marts.fct_effectifs_service` (service), `marts.agg_presence_service_jour` (département × jour), `marts.agg_presence_jour` (jour), `marts.agg_embauches_annee` (année), `marts.agg_recrutement` (poste × mois) |
| Copie | `uv run python -m ingestion.usine_rh` (5 agrégats, totaux rapprochés) |
| Accès | Rôle RH ; la direction voit les agrégats. Jamais le contrôle de gestion ni les autres rôles |

## Règle d'or : aucune donnée individuelle

Les autres copies prennent des tables. **La copie RH, non** : elle exécute sur le serveur source des requêtes d'agrégation (comptages et sommes par service, par jour, par mois). Aucune ligne de salarié ne quitte le serveur : pas de nom, de matricule, d'identifiant, de date de naissance, de téléphone, de taux horaire ni de donnée de candidat.

**Petits groupes** : un groupe de moins de **5 personnes** permettrait de retrouver quelqu'un (« le seul salarié du juridique a pointé 4 h »). Il est fusionné dans « autres (moins de 5 personnes) » avant d'être écrit dans l'entrepôt, et son temps sur site est vidé si le groupe fusionné reste sous 5 personnes. Les totaux sont conservés, et le rapprochement les compare à la source.

Trois contrôles :
- `tests/test_usine_rh.py` : la fusion des petits groupes, et aucune requête ne lit une colonne personnelle (nom, téléphone, CIN, taux horaire, RIB…) ;
- le rapprochement des totaux à chaque copie ;
- le test dbt **bloquant** `assert_rh_aucun_petit_groupe_nomme` : aucune table RH ne nomme un groupe de moins de 5 personnes.

**Pointage complet : Sage X3 JBELRH** (depuis le 27/11/2026, avec l'accord écrit de la direction et des RH). La vue `YPOINTAGEDET` donne, pour chaque salarié et chaque jour, le motif (Présent, Repos, Congé payé, Congé maladie, AT…) ; les fiches `XPTGD` / `XPTGE` donnent les minutes travaillées. Le service vient de la table des salariés `XSAL`, dont **seules deux colonnes sont lues** : le matricule (pour la jointure, sur le serveur) et le service. Trois agrégats sont copiés : motifs par jour pour le site, motifs par service et par mois, heures travaillées par service et par jour. Le matricule ne sort jamais du serveur.

**Pas copiés** : la paie de JBELRH (salaires, primes, livre de paie, RIB), qui demande un autre accord ; les retards (champ non saisi : 1 personne en retard sur toute la période). Pas copiées non plus : les bases `pointage_1`, `pointage_2`, `wdms` (installations de pointeuses presque vides, en double) et le résumé calculé par le logiciel de pointage (`att_day_summary`).

## Définitions

**Service** : libellé harmonisé (accents retirés ; « DIRECTION GENERAL » → « DIRECTION GENERALE », « ACHAT » → « ACHATS »…). Les deux applications ne découpent pas l'entreprise de la même façon : « USINE » n'existe que dans la pointeuse ; les deux effectifs sont mis côte à côte, jamais additionnés.

**Effectif RH** : salariés non supprimés de l'application RH, sans date de sortie (la source écrit 1753 pour « pas de sortie »).

**Présence** (d'après les pointages bruts) :

```
présent                = au moins un pointage ce jour-là
temps sur site         = dernier pointage - premier pointage du jour (au moins deux pointages)
taux de présence       = personnes présentes / effectif enregistré dans la pointeuse
heures moyennes sur site = temps sur site / personnes avec une entrée et une sortie
part de pointage unique  = personnes avec un seul pointage / personnes présentes
```

Le jour est le jour calendaire : un poste de nuit (23h-7h) compte sur deux jours. Le temps sur site comprend les pauses.

### Présence et absentéisme (pointage Sage X3, `agg_pointage_jour`, `agg_pointage_service_mois`)

| Mesure | Définition |
|---|---|
| Catégorie d'un motif | Macro `categorie_motif_rh` : présent (Présent, Déplacement, Travail à distance), repos (Repos, Repos samedi, Jour férié, Récupération), congé (payé, naissance, mariage, décès, non payé), maladie (Congé maladie, AT, AT non déclaré), absence non justifiée (dont demi-journée non payée, mise à pied), absence justifiée. Un motif inconnu est signalé par `assert_rh_motif_pointage_connu` |
| Jours attendus | Présents + congés + maladie + absences : le repos n'est pas attendu |
| Taux de présence | Présents / attendus |
| Taux d'absentéisme | (Maladie + absences justifiées ou non) / attendus : les congés planifiés n'en font pas partie |
| Jour ouvré | Au moins la moitié des personnes pointées sont attendues. Un jour férié ou un dimanche n'a pas de taux ; pour un mois, les taux se calculent sur les totaux des jours ouvrés |
| Heures par jour travaillé | Minutes travaillées des fiches / personnes ayant travaillé |

## Constats (26/11/2026)

1. **615 salariés actifs** dans l'application RH, **558** dans la pointeuse. **191 salariés sans service** dans l'application RH (31 %).
2. **La pointeuse n'est déployée que depuis septembre 2026** : 1 % à 3 % des inscrits pointent d'avril à juillet, 21 % en septembre, **47 % en octobre** (262 personnes par jour ouvré). Le taux de présence mesure donc encore le **déploiement des pointeuses**, pas l'absentéisme. À ne pas présenter comme un taux d'absence.
3. Octobre, jours ouvrés : de 34 % (direction) à 85 % (amélioration continue) de présence mesurée ; **10 h sur site en moyenne**, 11 h à la production, à la logistique et à la TPM. 13 % à 32 % des présents n'ont qu'un pointage (entrée ou sortie oubliée).
4. **Embauches** : 207 en 2025, 124 en 2023 ; 44 sur les 12 derniers mois. Les dates d'embauche de la pointeuse sont inutilisables (555 sur 558 en 1970) : celles de l'application RH sont retenues.
5. **Le pointage s'est presque arrêté le 30/10/2026** (constat du 27/11/2026) : de près de 300 personnes par jour ouvré à une cinquantaine. Sur le serveur de l'usine, `att_punches` (base `pointage`) passe de 451 personnes en octobre à 72 en novembre, le résumé journalier `att_day_summary` de 61 à 15 ; aucune autre base du serveur ne contient de pointages (`pointage_1`, `pointage_2`, `wdms` sont presque vides). Les pointages de novembre ne sont donc pas dans ce serveur : terminaux non synchronisés, ou autre base. Le contrôle `assert_rh_pointage_continu` le signale au service RH, et l'interface affiche « taux de présence inconnu » au lieu d'un faux taux.
6. **Recrutement** : 292 candidatures, presque toutes en novembre 2026 (142 chauffeurs de camion, 127 consultants RPA).
7. **Pointage Sage X3 (28/11/2026)** : 521 personnes pointées en novembre 2026, 509 en octobre, en hausse régulière depuis janvier 2025 (238). Octobre 2026, jours ouvrés : **94,2 % de présence**, **1,3 % d'absentéisme** (105 jours de maladie ou d'accident du travail, 11 absences non justifiées), **9,1 h par jour travaillé**. La Production a le plus fort absentéisme des services identifiés (2,5 %).
8. **44 % des jours attendus n'ont pas de service** : le champ service (`YSERVICES`) est vide dans la fiche salarié de Sage X3 pour 764 matricules sur 1 452. Ces personnes ne comptent dans aucun service ; à renseigner par les RH.

## Points à valider

1. Le seuil de 5 personnes et les agrégats autorisés (cahier des charges, question 8).
2. L'accord écrit pour une masse salariale par service, depuis JBELRH.
3. Quand le pointage sera généralisé : quel effectif de référence pour l'absentéisme (pointeuse ou application RH) ? Les congés et absences justifiées sont-ils saisis quelque part ?
4. Compléter le service des 191 salariés qui n'en ont pas.
