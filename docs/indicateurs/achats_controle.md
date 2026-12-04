# Fiche indicateur : contrôle des achats (factures, demandes de prix, validations)

> **Statut : proposition, à valider par les achats et la comptabilité fournisseurs.**

| Élément | Valeur |
|---|---|
| Domaine | Achats |
| Sources | Applications de l'usine : `archive.depot_facture` (dépôt des factures), `IA.RFQ_Orders` (demandes de prix par e-mail), `espace_magasin.approval_tokens` (validations des demandes d'achat) ; bons de commande Sage X3 (`porder`) pour le fournisseur |
| Copie | `ingestion.usine_achats` (factures, demandes de prix), `ingestion.usine_magasin` (validations) |
| Tables | `marts.fct_factures_deposees`, `marts.agg_demandes_prix_fournisseur`, `marts.agg_validations_da_role` |
| API | `/v1/achats/factures-deposees`, `/v1/achats/demandes-prix`, `/v1/achats/validations-da` |

**Jamais copiés** : e-mails et téléphones des fournisseurs, chemins des PDF, jetons de validation.

## Définitions

| Mesure | Définition |
|---|---|
| Écart TTC | Montant TTC de la facture - montant TTC de son bon de commande |
| Statut de l'écart | conforme (au plus 1 MAD d'écart), au-dessus de la commande, en dessous de la commande (livraison ou facturation partielle, remise), sans commande |
| Fournisseur d'une facture | Celui du bon de commande dans Sage X3 (la table de dépôt n'a que l'ICE) |
| Jours avant dépôt | Date de dépôt - date de la facture |
| Taux de réponse aux demandes de prix | Articles au statut REPLIED / articles envoyés (SENT, REPLIED, FLAGGED) |
| Validation | Un lien envoyé par e-mail à un valideur pour un article d'une DA. Traitée : lien utilisé ; sans réponse : lien expiré sans être utilisé ; taux de réponse = traitées / (traitées + sans réponse) |

## Constats (04/12/2026)

1. **1 493 factures déposées** depuis mai 2026 ; **1 641 sur 1 653 lignes** retrouvent leur bon de commande dans Sage X3.
2. **102 factures au-dessus de leur bon de commande, + 3,8 M MAD** : VERDES MAROC (+ 1,5 M MAD sur 8 factures), BILAL GHEZIEL (+ 1,3 M MAD sur 20). 776 conformes ; 615 en dessous (facturation partielle surtout).
3. Dépôt : **3 jours en médiane** après la date de facture, 25 jours pour les 10 % les plus lentes ; quelques dates incohérentes (dépôt jusqu'à 118 jours AVANT la date de facture).
4. **95 factures enregistrées plusieurs fois** dans l'application archive (jusqu'à 9 fois) : l'entrepôt n'en garde qu'une ; le contrôle `assert_archive_depot_facture_en_double` les signale à la comptabilité fournisseurs.
5. **Demandes de prix : 937 envoyées à 75 fournisseurs, 24 réponses enregistrées (2,6 %)**. Soit les fournisseurs ne répondent pas par ce canal, soit les réponses ne sont pas enregistrées dans l'application : à vérifier avec les achats.
6. **Validations des DA** : le responsable amélioration continue a répondu à **10 sollicitations sur 776 (1,3 %)** ; contrôle de gestion 29 %, méthodes 26 %, PDG 25 %, DGA 71 %. Tous les liens ont une durée de validité limitée : un lien expiré bloque la DA.

## Points à valider

1. La tolérance « conforme » (1 MAD) et le traitement des factures partielles (plusieurs factures pour un bon de commande).
2. Le statut REPLIED : toutes les réponses des fournisseurs sont-elles enregistrées ?
3. La durée de validité des liens de validation, et un rappel automatique avant expiration.
