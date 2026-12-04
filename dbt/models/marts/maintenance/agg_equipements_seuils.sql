{#
  Grain : une ligne = un équipement mesuré par les checklists d'atelier (zone × équipement).

  diagnostic :
    « seuil à revoir »       au moins 10 mesures et 90 % ou plus hors seuil : l'équipement
                              ne peut pas être hors service à chaque contrôle, c'est le
                              seuil saisi dans l'application qui est faux
    « dérive à surveiller »  la dernière mesure est hors seuil, ou 20 % ou plus des mesures
                              des 30 derniers jours : l'équipement sort de sa plage
    « dans les seuils »      sinon
#}

with mesures as (

    select * from {{ ref('stg_maintenance__mesures_seuils') }}
    where equipement is not null and zone is not null

),

derniere as (

    select distinct on (zone, equipement)
        zone, equipement, jour, valeur, seuil_bas, seuil_haut, unite, hors_seuil, sens
    from mesures
    order by zone, equipement, jour desc, id_mesure desc

),

totaux as (

    select
        zone,
        equipement,
        count(*)                                                                as mesures,
        count(*) filter (where hors_seuil)                                      as hors_seuil,
        count(*) filter (where jour > current_date - 30)                        as mesures_30j,
        count(*) filter (where jour > current_date - 30 and hors_seuil)         as hors_seuil_30j
    from mesures
    group by zone, equipement

)

select
    cast(t.zone as text)                                                        as zone,
    cast(t.equipement as text)                                                  as equipement,
    cast(t.mesures as integer)                                                  as mesures,
    cast(t.hors_seuil as integer)                                               as mesures_hors_seuil,
    cast(t.hors_seuil::numeric / nullif(t.mesures, 0) as numeric(6, 4))         as part_hors_seuil,
    cast(t.mesures_30j as integer)                                              as mesures_30j,
    cast(t.hors_seuil_30j::numeric / nullif(t.mesures_30j, 0) as numeric(6, 4)) as part_hors_seuil_30j,
    cast(d.jour as date)                                                        as derniere_mesure,
    cast(d.valeur as numeric(14, 3))                                            as derniere_valeur,
    cast(d.seuil_bas as numeric(14, 3))                                         as seuil_bas,
    cast(d.seuil_haut as numeric(14, 3))                                        as seuil_haut,
    cast(d.unite as text)                                                       as unite,
    cast(coalesce(d.hors_seuil, false) as boolean)                              as derniere_hors_seuil,
    cast(case
        when t.mesures >= 10 and t.hors_seuil::numeric / t.mesures >= 0.9 then 'seuil à revoir'
        when d.hors_seuil or t.hors_seuil_30j::numeric / nullif(t.mesures_30j, 0) >= 0.2 then 'dérive à surveiller'
        else 'dans les seuils'
    end as text)                                                                as diagnostic
from totaux as t
join derniere as d on d.zone = t.zone and d.equipement = t.equipement
