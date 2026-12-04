{#
  Grain : une ligne = une machine du monobloc × un type d'intervention × un mois (GMAO).
#}

select
    cast(date_trunc('month', jour) as date)                                     as mois,
    cast(coalesce(machine, 'non renseignée') as text)                           as machine,
    cast(coalesce(type_intervention, 'non renseigné') as text)                  as type_intervention,
    cast(count(*) as integer)                                                   as interventions,
    cast(sum(duree_h) as numeric(10, 2))                                        as heures,
    cast(sum(quantite_changee) as integer)                                      as quantite_changee
from {{ ref('stg_gmao__monobloc') }}
where jour is not null
group by 1, 2, 3
