{#
  Grain : une ligne = un service (libellé harmonisé) × un jour.
  Source : raw_rh.pointage_heures_service_jour (fiches de pointage Sage X3
  JBELRH, restreintes aux personnes et jours du pointage).

  minutes_travaillees : vide pour un petit groupe fusionné resté sous 5 personnes
#}

select
    {{ service_rh('service') }}                         as service,
    cast(jour as date)                                  as jour,
    cast(sum(personnes) as integer)                     as personnes,
    cast(sum(personnes_travaillees) as integer)         as personnes_travaillees,
    cast(sum(minutes_travaillees) as bigint)            as minutes_travaillees,
    max(_charge_le)                                     as _charge_le
from {{ source('rh', 'pointage_heures_service_jour') }}
group by 1, 2
