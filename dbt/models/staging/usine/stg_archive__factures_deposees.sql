{#
  Grain : une ligne = une facture fournisseur déposée au service des achats,
  avec le montant de son bon de commande (application archive de l'usine).
  Source : raw_archive.depot_facture (sans les PDF).

  Les montants de la source sont en nombres flottants : arrondis au centime.
  La source répète certaines lignes (même identifiant, même facture, jusqu'à
  9 fois) : une ligne par identifiant, la plus récemment déposée
  (contrôle assert_archive_depot_facture_en_double).
#}

select distinct on (id)
    cast(id as bigint)                                  as id_depot,
    nullif(trim(bc), '')                                as numero_commande,
    nullif(trim(bl), '')                                as numero_bl,
    cast(date_bl as date)                               as date_bl,
    nullif(trim(facture_fournisseur), '')               as numero_facture_fournisseur,
    cast(date_facture as date)                          as date_facture,
    cast(date_depot as timestamp)                       as depose_le,
    lower(nullif(trim(type_facture), ''))               as type_facture,
    nullif(trim(ice), '')                               as ice_fournisseur,
    cast(round(cast(montant_ttc_bc as numeric), 2) as numeric(18, 2))       as montant_ttc_commande,
    cast(round(cast(montant_ttc_facture as numeric), 2) as numeric(18, 2))  as montant_ttc_facture,
    cast(round(cast(motant_ht_facture as numeric), 2) as numeric(18, 2))    as montant_ht_facture,
    cast(round(cast(motant_tva_facture as numeric), 2) as numeric(18, 2))   as montant_tva_facture,
    _charge_le
from {{ source('archive', 'depot_facture') }}
order by id, date_depot desc nulls last
