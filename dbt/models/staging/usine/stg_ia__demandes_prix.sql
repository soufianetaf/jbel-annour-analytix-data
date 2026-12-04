{#
  Grain : une ligne = un article d'une demande d'achat, envoyé par e-mail à un
  fournisseur pour obtenir un prix (application IA de l'usine).
  Source : raw_ia.rfq_orders (sans e-mail ni téléphone du fournisseur).

  statut : PENDING (pas encore envoyée), SENT (envoyée), REPLIED (réponse reçue),
           FLAGGED (signalée)
#}

select
    cast(id as bigint)                                  as id_demande_prix,
    nullif(trim(da), '')                                as numero_da,
    nullif(trim(document), '')                          as document,
    nullif(trim(article), '')                           as code_article,
    nullif(trim(designation), '')                       as designation,
    nullif(trim(marque), '')                            as marque,
    cast(qte_da as numeric(18, 3))                      as quantite,
    nullif(trim(fournisseur_code), '')                  as code_fournisseur,
    nullif(trim(fournisseur_nom), '')                   as nom_fournisseur_saisi,
    cast(date_da as date)                               as date_da,
    upper(nullif(trim(status), ''))                     as statut,
    cast(email_sent_at as timestamp)                    as envoyee_le,
    cast(created_at as timestamp)                       as creee_le,
    _charge_le
from {{ source('ia', 'rfq_orders') }}
