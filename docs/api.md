# API de Jbel Annour Analytix

L'interface web (dépôt séparé) et les autres clients ne lisent **jamais** l'entrepôt directement : ils passent par cette API, qui applique les rôles côté serveur et journalise chaque accès. Le contrat entre les deux dépôts est le schéma **OpenAPI** publié par l'API.

## Lancer l'API en développement

```powershell
uv run uvicorn api.main:app --reload
```

- Documentation interactive : http://localhost:8000/docs
- Schéma OpenAPI (pour l'interface React) : http://localhost:8000/openapi.json
- Variables du `.env` : `DW_HOST`, `DW_PORT`, `DW_DATABASE`, `API_DB_USER`, `API_DB_PASSWORD`, `API_SECRET_KEY` (32 caractères aléatoires au moins), `API_DUREE_JETON_MINUTES`, `API_CORS_ORIGINS`.

## Se connecter avec son compte de l'usine (annuaire gestionUsers)

Les responsables et la direction se connectent avec **le même identifiant et le même mot de passe que dans les applications de l'usine** (annuaire `gestionUsers`, `api/annuaire.py`). Décision du 04/12/2026.

- **Mot de passe vérifié en direct** contre l'empreinte bcrypt de l'annuaire : l'empreinte n'est jamais copiée dans l'entrepôt ni écrite dans un journal.
- **Qui entre** : les niveaux responsable, Responsable Adjoint, DG, Directeur et `res_…`. Un « Utilisateur », un « demandeur » ou un chef d'équipe est refusé (même message qu'un mauvais mot de passe). 54 comptes sur 412 actifs le 04/12/2026.
- **Droits** : chaque département du compte (table `departement_roles`) donne un rôle Analytix ; un responsable de plusieurs départements les cumule. DG, Directeur, `res_pdg` et `res_dga` ont la vue de la direction.

| Départements de l'annuaire | Rôle Analytix |
|---|---|
| Achats, Magasin (admin, usine, gasoil) | achats |
| Maintenance, TPM, Méthodes | maintenance |
| Production, Amélioration continue, Qualité, QHSE | production |
| Commercial, Administration des ventes, Logistique | commercial |
| Contrôle de gestion, Comptabilité, Recouvrement, Gestion, Finance | finance |
| Ressources humaines, Recrutement, Développement RH, Administratif et organisationnel | rh |
| Direction, PDG | direction |

Un département absent de ce tableau (Juridique, Archives, Sécurité…) n'ouvre aucun tableau de bord : l'ajouter dans `DEPARTEMENTS` (`api/annuaire.py`).

- **Compte désactivé** dans l'annuaire, ou plus responsable : il perd l'accès en **5 minutes** au plus (le compte est gardé 5 minutes en mémoire, pour ne pas interroger le serveur de l'usine à chaque clic).
- **Serveur de l'usine injoignable** : la connexion répond 503 « réessayer dans un instant » ; les comptes locaux restent utilisables.
- **Compte SQL** : celui de la copie (`USINE_…`), « sa » accepté par dérogation (décision de l'utilisateur du 04/12/2026). La connexion est ouverte en lecture seule ; deux requêtes `SELECT`, sur `users` et `departement_roles`. `API_ANNUAIRE=false` débranche l'annuaire.
- **Comptes locaux** (ci-dessous) : toujours prioritaires ; pour l'administrateur et les représentants (filtrés sur leur code Sage X3).

## Créer les comptes

Les comptes sont dans la table `api.utilisateurs` de l'entrepôt (créée par `infra.postgres.initialiser_entrepot`). Le mot de passe est demandé au clavier, deux fois, 12 caractères au moins ; seule son **empreinte Argon2** est écrite, jamais le mot de passe.

```powershell
uv run python -m api.comptes creer s.alami --role direction
```

```powershell
uv run python -m api.comptes creer r.bennani --role representant --representant R012
```

```powershell
uv run python -m api.comptes lister
```

Autres actions : `mot-de-passe IDENTIFIANT`, `desactiver IDENTIFIANT`, `activer IDENTIFIANT`. Un compte désactivé perd ses droits **à la requête suivante**, sans attendre la fin de son jeton.

## Se connecter

1. `POST /v1/auth/jeton` (formulaire `username`, `password`) → un jeton, valable 8 heures.
2. Chaque requête porte l'en-tête `Authorization: Bearer <jeton>`.
3. `GET /v1/auth/moi` : mon identifiant, mon rôle, les domaines auxquels j'ai droit.

Même réponse (« Identifiant ou mot de passe incorrect ») si l'identifiant n'existe pas, si le mot de passe est faux ou si le compte est désactivé : on ne devine pas quels comptes existent.

## État de l'API (`/v1/sante`)

Seule route sans connexion. Elle ne renvoie aucune donnée métier :

```json
{"api": "ok", "entrepot": "ok", "dernier_chargement": "2026-11-27T14:00:00Z"}
```

`dernier_chargement` est l'heure de la copie **la moins récente** parmi Sage X3 (écritures, stock) et l'usine (production, automates, magasin) : toutes les données affichées sont au moins aussi fraîches. L'interface l'affiche sous le titre de chaque page, en orange au-delà de 4 heures. Les tables à sécurité par ligne (ventes, livraisons, commandes) ne servent pas au calcul : sans utilisateur, elles ne montrent aucune ligne. `entrepot: "indisponible"` et pas d'heure si l'entrepôt ne répond pas.

## Droits par rôle

La **seule** table des droits est `api/roles.py`. Chaque route déclare son domaine ; un rôle absent du domaine reçoit 403. Un test vérifie toute la matrice, rôle par rôle et route par route.

| Domaine | Rôles | Routes |
|---|---|---|
| ventes | direction, commercial, finance, représentant (**ses ventes seulement**) | `/v1/ventes/ca-mensuel`, `/v1/ventes/clients`, `/v1/ventes/cycle-mois`, `/v1/ventes/livre-non-facture`, `/v1/ventes/livre-non-facture/resume`, `/v1/ventes/livraisons-planifiees` (rien pour un représentant : le planning n'indique pas le représentant) |
| finance | direction, finance | `/v1/finance/compte-de-resultat`, `/v1/finance/creances`, `/v1/finance/tresorerie` |
| achats | direction, achats, finance | `/v1/achats/mois`, `/v1/achats/fournisseurs`, `/v1/achats/factures-deposees`, `/v1/achats/demandes-prix`, `/v1/achats/validations-da`, `/v1/achats/transport-argile`, `/v1/stock/sites`, `/v1/stock/articles`, `/v1/stock/equilibre-briques` |
| production | direction, production, maintenance | `/v1/production/postes`, `/v1/machines/jour`, `/v1/machines/performance`, `/v1/energie/jour`, `/v1/energie/machines`, `/v1/energie/compteurs-mois`, `/v1/energie/prix`, `/v1/production/preparation-mois`, `/v1/production/preparation-recettes`, `/v1/qualite/chariots`, `/v1/qualite/pertes-poids` |
| maintenance | direction, maintenance, production | `/v1/maintenance/zones`, `/v1/maintenance/interventions`, `/v1/maintenance/fiabilite`, `/v1/maintenance/equipements`, `/v1/maintenance/types-panne`, `/v1/maintenance/seuils`, `/v1/maintenance/etageres`, `/v1/maintenance/travaux-methodes` |
| cout_revient | direction, finance | `/v1/cout-revient/mois`, `/v1/cout-revient/marges` |
| direction | direction, finance | `/v1/direction/mois`, `/v1/direction/alertes` |
| rh | direction, rh | `/v1/rh/effectifs`, `/v1/rh/presence`, `/v1/rh/pointage-jour`, `/v1/rh/pointage-services` |
| qualite_donnees | tous, administrateur compris (comptages seulement) | `/v1/qualite-donnees` |

Chaque route lit une table de synthèse de `marts`, déjà rapprochée de sa source ; les définitions sont dans `docs/indicateurs/`. Les listes ont une limite (`limite`, 200 ou 500 au plus).

- **Représentant** : le filtre sur son code Sage X3 est dans la requête SQL, pas dans l'écran. Un compte représentant sans code ne voit rien.
- **Administrateur** : gère les comptes, ne voit aucune donnée métier.
- **Ajouter une route** : la déclarer dans un module de `api/routes/` avec `exiger_domaine("…")`, et ajouter le module à `ROUTEURS` dans `api/main.py`. Les tests la retrouvent seuls et vérifient ses droits pour chaque rôle.

Paramètres de période : `debut` et `fin` (AAAA-MM-JJ, inclus), un an par défaut, dix ans au plus.

## Alertes de la direction (`/v1/direction/alertes`)

Seules les alertes qui ont lieu d'être sont renvoyées, de la plus grave à la moins grave (liste vide : rien à signaler). Chacune a un service, un titre, un détail, une valeur et la page de l'interface où agir.

| Alerte | Niveau | Seuil |
|---|---|---|
| Automate sans heures (moulage, empileuse, dépileuse) | critique | Aucune heure de marche sur 7 jours |
| Livré non facturé | information jusqu'à 30 jours, attention au-delà, critique après 45 jours | Ancienneté de la plus vieille livraison validée non facturée (la facturation est mensuelle) |
| Commandes soldées sans livraison | attention | Au moins une sur 12 mois |
| cos φ d'un transformateur | attention | tan φ > 0,75 (cos φ < 0,80) sur 30 jours |
| Qualité des données | information | Au moins une ligne à corriger |

## Sécurité

### Sécurité par ligne dans PostgreSQL

Le filtre du représentant est appliqué **deux fois** : dans la requête SQL de l'API, et par PostgreSQL lui-même.

- Avant chaque lecture, l'API déclare à PostgreSQL le périmètre de l'utilisateur (variable `analytix.perimetre`, valable pour la seule transaction) : `*` pour les rôles qui voient tout, le code Sage X3 pour un représentant.
- Les tables qui ont un représentant (`fct_ventes`, `fct_livraisons`, `fct_commandes`) portent une politique de sécurité par ligne (macro dbt `securite_par_ligne`, réappliquée à chaque construction) : pour le compte de l'API, seulement les lignes du périmètre ; **aucune ligne si le périmètre n'est pas déclaré**. Si l'API oubliait un jour de déclarer le périmètre, un représentant ne verrait rien, plutôt que tout.
- dbt (propriétaire des tables) n'est jamais filtré : les agrégats restent complets. Les autres lecteurs (groupe de lecture de `marts`, Power BI) voient toutes les lignes : la sécurité par ligne de Power BI se règle dans Power BI (rôles).

Vérifié sur l'entrepôt (26/11/2026) : sans périmètre 0 ligne de `fct_ventes`, `*` 72 231 lignes, un représentant ses 24 393 lignes, un code inconnu 0.

### Connexion

| Protection | Réglage |
|---|---|
| Tentatives échouées | 5 par compte et 20 par adresse, sur 15 minutes : au-delà, refus 429 avec `Retry-After`, **même avec le bon mot de passe**. Une connexion réussie remet le compteur du compte à zéro. Jamais de verrouillage définitif (sinon n'importe qui bloquerait le compte d'un autre) |
| Jetons | Signés HS256, avec émetteur (`jbel-annour-analytix`) et destinataire (`analytix-api`) vérifiés : un jeton d'une autre application est refusé |

Les compteurs de tentatives sont en mémoire, par processus de l'API : avec plusieurs processus ou serveurs, il faudra un stockage partagé.

### En-têtes HTTP et documentation

Chaque réponse porte `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer`, `Cache-Control: no-store` et, sauf la page `/docs`, `Content-Security-Policy: default-src 'none'`. La documentation interactive (`/docs`, `/redoc`, `/openapi.json`) est **fermée en production** (`ANALYTIX_ENV=prod`), sauf `API_DOCS=true`.

### Protections de l'entrepôt

| Protection | Où |
|---|---|
| L'API ne peut rien écrire dans l'entrepôt : compte `analytix_api` sans droit d'écriture, lecture seule forcée par le serveur et redemandée à chaque connexion | `infra/postgres/initialiser_entrepot.py`, `api/base.py` |
| L'API ne lit que `marts` et `api.utilisateurs` ; jamais `staging`, `raw_*`, ni le détail des erreurs de données | droits PostgreSQL, tests `-m entrepot` |
| Requêtes SQL avec paramètres, jamais de texte de l'utilisateur collé dans le SQL | `api/routes/*` |
| Requête interrompue au-delà de 30 secondes | rôle `analytix_api` |
| Jetons signés (HS256) par `API_SECRET_KEY`, expiration, compte relu à chaque requête | `api/securite.py` |
| CORS limité à l'adresse de l'interface | `API_CORS_ORIGINS` |

## Journal des accès

Une ligne JSON par requête (journal `analytix.acces`, sur la sortie de l'API) : date, utilisateur, rôle, méthode, chemin, filtres, statut, durée, adresse du client. Jamais de mot de passe ni de jeton.

```json
{"le": "2026-11-26T10:12:03+00:00", "utilisateur": "s.alami", "role": "direction", "methode": "GET", "chemin": "/v1/direction/mois", "filtres": {"debut": "2026-01-01"}, "statut": 200, "duree_ms": 41.2, "client": "<adresse du poste>"}
```

## À venir

1. Les routes que l'interface demandera (détail par client, par article, par machine…), au fil de son développement.
2. Connexion par l'annuaire de l'entreprise (Active Directory) quand il sera disponible : seule la vérification du mot de passe changera.
3. Stockage partagé des compteurs de tentatives, si l'API tourne sur plusieurs processus ou serveurs.
4. Rôles de sécurité par ligne dans Power BI, à l'étape Power BI.
5. HTTPS : l'API sera servie derrière un serveur web (proxy) qui chiffre les échanges ; jamais en HTTP simple en production.
