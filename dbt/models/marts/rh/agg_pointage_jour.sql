{#
  Grain : une ligne = un jour, pour tout le site.
  Source : le pointage complet de Sage X3 JBELRH (agrégats, accord du 27/11/2026).

      jours_attendus     = présents + congés + maladie + absences (le repos n'est pas attendu)
      taux_presence      = présents / attendus
      taux_absenteisme   = (maladie + absences justifiées ou non) / attendus
                           (les congés planifiés n'en font pas partie)
      heures_par_presence = minutes travaillées / personnes ayant travaillé, en heures
                            (sans les petits groupes dont les minutes ont été vidées)

  Jour ouvré : au moins la moitié des personnes pointées sont attendues. Un jour
  férié ou un dimanche (presque tout le monde en repos) n'a pas de taux : les
  quelques absents y feraient 100 % d'absentéisme. Pour un mois, calculer les
  taux sur les totaux du mois (somme des présents / somme des attendus).
#}

with motifs as (

    select
        jour,
        sum(personnes)                                                          as personnes_pointees,
        sum(personnes) filter (where categorie = 'present')                     as presents,
        sum(personnes) filter (where categorie = 'repos')                       as repos,
        sum(personnes) filter (where categorie = 'conge')                       as conges,
        sum(personnes) filter (where categorie = 'maladie')                     as maladie,
        sum(personnes) filter (where categorie = 'absence_injustifiee')         as absences_injustifiees,
        sum(personnes) filter (where categorie = 'absence_justifiee')           as absences_justifiees,
        sum(personnes) filter (where categorie in ('non_renseigne', 'autre', 'sortie'))
                                                                                as non_classes
    from {{ ref('stg_rh__pointage_motif_jour') }}
    group by jour

),

heures as (

    select
        jour,
        sum(minutes_travaillees)                                                as minutes,
        sum(personnes_travaillees) filter (where minutes_travaillees is not null)
                                                                                as personnes_avec_minutes
    from {{ ref('stg_rh__pointage_heures_service_jour') }}
    group by jour

),

calcul as (

    select
        m.*,
        coalesce(m.presents, 0) + coalesce(m.conges, 0) + coalesce(m.maladie, 0)
            + coalesce(m.absences_injustifiees, 0) + coalesce(m.absences_justifiees, 0)
                                                                                as attendus,
        h.minutes,
        h.personnes_avec_minutes
    from motifs as m
    left join heures as h on h.jour = m.jour

)

select
    cast(jour as date)                                                          as jour,
    cast(extract(isodow from jour) as integer)                                  as jour_semaine,
    cast(personnes_pointees as integer)                                         as personnes_pointees,
    cast(attendus as integer)                                                   as jours_attendus,
    cast(coalesce(presents, 0) as integer)                                      as presents,
    cast(coalesce(repos, 0) as integer)                                         as repos,
    cast(coalesce(conges, 0) as integer)                                        as conges,
    cast(coalesce(maladie, 0) as integer)                                       as maladie,
    cast(coalesce(absences_injustifiees, 0) as integer)                         as absences_injustifiees,
    cast(coalesce(absences_justifiees, 0) as integer)                           as absences_justifiees,
    cast(coalesce(non_classes, 0) as integer)                                   as non_classes,
    cast(attendus >= 0.5 * personnes_pointees as boolean)                       as jour_ouvre,
    cast(case when attendus >= 0.5 * personnes_pointees
              then coalesce(presents, 0)::numeric / nullif(attendus, 0) end as numeric(6, 4))
                                                                                as taux_presence,
    cast(case when attendus >= 0.5 * personnes_pointees
              then (coalesce(maladie, 0) + coalesce(absences_injustifiees, 0) + coalesce(absences_justifiees, 0))::numeric
                   / nullif(attendus, 0) end as numeric(6, 4))                  as taux_absenteisme,
    cast(minutes / 60.0 / nullif(personnes_avec_minutes, 0) as numeric(6, 2))   as heures_par_presence
from calcul
