{#
  Grain : une ligne = un travail du carnet des Méthodes.

  est_ouvert : à réaliser ou en cours
  age_jours  : jours depuis la création, pour un travail ouvert
#}

select
    cast(id_travail as bigint)                                                  as id_travail,
    cast(zone as text)                                                          as zone,
    cast(equipement as text)                                                    as equipement,
    cast(numero_ot as text)                                                     as numero_ot,
    cast(code_article as text)                                                  as code_article,
    cast(statut as text)                                                        as statut,
    cast(priorite as text)                                                      as priorite,
    cast(type_travail as text)                                                  as type_travail,
    cast(duree_prevue_h as numeric(8, 2))                                       as duree_prevue_h,
    cast(cree_le as date)                                                       as date_creation,
    cast(realise_le as date)                                                    as date_realisation,
    cast(coalesce(statut, '') <> 'cloture' as boolean)                          as est_ouvert,
    cast(case when coalesce(statut, '') <> 'cloture' then current_date - cast(cree_le as date) end as integer)
                                                                                as age_jours
from {{ ref('stg_methodes__travaux') }}
