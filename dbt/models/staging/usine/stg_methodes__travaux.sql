{#
  Grain : une ligne = un travail du carnet des Méthodes.
  Source : raw_methodes.travaux (sans anomalie, action, rapport ni intervenant).

  statut   : a_realiser, en_cours, cloture
  priorite : critique, standard
  duree_prevue_h : durée prévue saisie en texte (« 1 », « 0.5 ») → heures
#}

select
    cast(id as bigint)                                                      as id_travail,
    {{ zone_usine('zone') }}                                                as zone,
    nullif(trim(equipement), '')                                            as equipement,
    nullif(trim(numero_ot), '')                                             as numero_ot,
    nullif(trim(code_article), '')                                          as code_article,
    cast(quantite as numeric(12, 3))                                        as quantite,
    lower(nullif(trim(statut), ''))                                         as statut,
    lower(nullif(trim(priorite), ''))                                       as priorite,
    lower(nullif(trim(type), ''))                                           as type_travail,
    case when replace(trim(duree_prevue), ',', '.') ~ '^[0-9]+(\.[0-9]+)?$'
         then cast(replace(trim(duree_prevue), ',', '.') as numeric(8, 2)) end
                                                                            as duree_prevue_h,
    cast(coalesce(date_creation_intervention, created_at) as timestamp)     as cree_le,
    cast(date_intervention as timestamp)                                    as intervention_le,
    cast(date_realisation as timestamp)                                     as realise_le,
    _charge_le
from {{ source('methodes', 'travaux') }}
