{#
  Grain : une ligne = un service × un mois.
  Source : le pointage complet de Sage X3 JBELRH (agrégats, accord du 27/11/2026).

  Les jours sont des jours-personnes (une personne, un jour). Mêmes définitions
  que agg_pointage_jour : le repos n'est pas attendu, les congés planifiés ne
  comptent pas dans l'absentéisme. Les services de moins de 5 personnes un mois
  donné sont fusionnés dans « autres (moins de 5 personnes) ».
#}

with motifs as (

    select
        service,
        mois,
        sum(jours_personnes) filter (where categorie = 'present')               as jours_presents,
        sum(jours_personnes) filter (where categorie = 'conge')                 as jours_conges,
        sum(jours_personnes) filter (where categorie = 'maladie')               as jours_maladie,
        sum(jours_personnes) filter (where categorie = 'absence_injustifiee')   as jours_absences_injustifiees,
        sum(jours_personnes) filter (where categorie = 'absence_justifiee')     as jours_absences_justifiees
    from {{ ref('stg_rh__pointage_service_mois') }}
    group by service, mois

),

heures as (

    select
        service,
        cast(date_trunc('month', jour) as date)                                 as mois,
        sum(minutes_travaillees)                                                as minutes,
        sum(personnes_travaillees) filter (where minutes_travaillees is not null)
                                                                                as jours_avec_minutes,
        max(personnes)                                                          as personnes_max_jour
    from {{ ref('stg_rh__pointage_heures_service_jour') }}
    group by service, cast(date_trunc('month', jour) as date)

),

calcul as (

    select
        m.*,
        coalesce(m.jours_presents, 0) + coalesce(m.jours_conges, 0) + coalesce(m.jours_maladie, 0)
            + coalesce(m.jours_absences_injustifiees, 0) + coalesce(m.jours_absences_justifiees, 0)
                                                                                as jours_attendus,
        h.minutes,
        h.jours_avec_minutes,
        h.personnes_max_jour
    from motifs as m
    left join heures as h on h.service = m.service and h.mois = m.mois

)

select
    cast(service as text)                                                       as service,
    cast(mois as date)                                                          as mois,
    cast(personnes_max_jour as integer)                                         as effectif_pointe,
    cast(jours_attendus as integer)                                             as jours_attendus,
    cast(coalesce(jours_presents, 0) as integer)                                as jours_presents,
    cast(coalesce(jours_conges, 0) as integer)                                  as jours_conges,
    cast(coalesce(jours_maladie, 0) as integer)                                 as jours_maladie,
    cast(coalesce(jours_absences_injustifiees, 0) as integer)                   as jours_absences_injustifiees,
    cast(coalesce(jours_absences_justifiees, 0) as integer)                     as jours_absences_justifiees,
    cast(coalesce(jours_presents, 0)::numeric / nullif(jours_attendus, 0) as numeric(6, 4))
                                                                                as taux_presence,
    cast((coalesce(jours_maladie, 0) + coalesce(jours_absences_injustifiees, 0) + coalesce(jours_absences_justifiees, 0))::numeric
         / nullif(jours_attendus, 0) as numeric(6, 4))                          as taux_absenteisme,
    cast(minutes / 60.0 as numeric(12, 1))                                      as heures_travaillees,
    cast(minutes / 60.0 / nullif(jours_avec_minutes, 0) as numeric(6, 2))       as heures_par_presence
from calcul
