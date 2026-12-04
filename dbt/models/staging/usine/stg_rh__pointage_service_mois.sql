{#
  Grain : une ligne = un service (libellé harmonisé) × un mois × un motif.
  Source : raw_rh.pointage_service_mois (Sage X3 JBELRH, agrégat).

  jours_personnes = jours de pointage avec ce motif (une personne, un jour)
  personnes       = personnes distinctes concernées
#}

select
    {{ service_rh('service') }}                         as service,
    cast(mois || '-01' as date)                         as mois,
    cast(motif as text)                                 as motif,
    {{ categorie_motif_rh('motif') }}                   as categorie,
    cast(sum(personnes) as integer)                     as personnes,
    cast(sum(jours_personnes) as integer)               as jours_personnes,
    max(_charge_le)                                     as _charge_le
from {{ source('rh', 'pointage_service_mois') }}
group by 1, 2, 3, 4
