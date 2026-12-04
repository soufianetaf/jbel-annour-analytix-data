{#
  Grain : une ligne = une carrière × un transporteur × un mois de transport d'argile.

      trajets          = camions arrivés à l'usine
      tonnes           = tonnes transportées (trajets plausibles, 1 à 60 t)
      tonnes_km        = tonnes × distance carrière → usine
      minutes_sur_site = temps moyen d'un camion dans l'usine (entrée → sortie)
#}

select
    cast(date_trunc('month', jour) as date)                                     as mois,
    cast(coalesce(carriere, 'NON RENSEIGNÉE') as text)                          as carriere,
    cast(coalesce(transporteur, 'NON RENSEIGNÉ') as text)                       as transporteur,
    cast(count(*) as integer)                                                   as trajets,
    cast(count(distinct camion) as integer)                                     as camions,
    cast(sum(tonnes) as numeric(14, 2))                                         as tonnes,
    cast(sum(tonnes * distance_km) as numeric(16, 1))                           as tonnes_km,
    cast(avg(distance_km) as numeric(8, 1))                                     as distance_km,
    cast(avg(minutes_sur_site) as numeric(8, 1))                                as minutes_sur_site
from {{ ref('stg_x3__transport_argile') }}
-- Un trajet daté dans le futur est une faute de saisie
where jour is not null and jour <= current_date
group by 1, 2, 3
