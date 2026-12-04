{#
  Grain : une ligne = un jour × un motif du pointage (tout le site).
  Source : raw_rh.pointage_motif_jour (agrégat calculé sur Sage X3 JBELRH,
  accord de la direction et des RH du 27/11/2026). Un motif de moins de
  5 personnes un jour donné est fusionné dans « autres (moins de 5 personnes) ».
#}

select
    cast(jour as date)                                  as jour,
    cast(motif as text)                                 as motif,
    {{ categorie_motif_rh('motif') }}                   as categorie,
    cast(personnes as integer)                          as personnes,
    cast(lignes as integer)                             as lignes,
    _charge_le
from {{ source('rh', 'pointage_motif_jour') }}
