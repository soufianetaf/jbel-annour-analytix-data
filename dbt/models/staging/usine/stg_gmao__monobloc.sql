{#
  Grain : une ligne = une intervention sur une machine du monobloc (GMAO).
  Source : raw_gmao.monobloc (sans technicien ni photos).

  duree_h : fin - début ; vide si la fin manque ou précède le début
#}

with interventions as (

    select
        cast(id as bigint)                                                  as id_intervention,
        lower(nullif(trim(machine), ''))                                    as machine,
        lower(nullif(trim(type_intervention), ''))                          as type_intervention,
        nullif(trim(equipe), '')                                            as equipe,
        cast(date_depart as date) + cast(heure_depart as time)              as debut,
        cast(date_fin as date) + cast(heure_fin as time)                    as fin,
        cast(qte_changee as integer)                                        as quantite_changee,
        _charge_le
    from {{ source('gmao', 'monobloc') }}

)

select
    *,
    cast(debut as date)                                                     as jour,
    cast(case when fin > debut then extract(epoch from fin - debut) / 3600 end as numeric(8, 2))
                                                                            as duree_h
from interventions
