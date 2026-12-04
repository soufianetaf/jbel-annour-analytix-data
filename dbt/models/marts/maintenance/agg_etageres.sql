{#
  Grain : une ligne = une étagère (numéro), d'après tous ses contrôles.

  etat :
    « à réparer »     au dernier contrôle : un défaut de galet, roulement, axe ou châssis,
                      ou 3 plateaux défectueux ou plus
    « à surveiller »  un défaut au dernier contrôle, ou dans les 90 derniers jours
    « bonne »         sinon
#}

with controles as (

    select * from {{ ref('stg_maintenance__controles_etageres') }}
    where numero_etagere is not null

),

dernier as (

    select distinct on (numero_etagere)
        numero_etagere, jour, defauts_structure, plateaux_defectueux
    from controles
    order by numero_etagere, jour desc, id_controle desc

),

totaux as (

    select
        numero_etagere,
        count(*)                                                                    as controles,
        count(*) filter (where defauts_structure > 0 or plateaux_defectueux > 0)    as controles_avec_defaut,
        count(*) filter (where jour > current_date - 90
                           and (defauts_structure > 0 or plateaux_defectueux > 0))  as defauts_90j
    from controles
    group by numero_etagere

)

select
    cast(t.numero_etagere as integer)                                           as numero_etagere,
    cast(t.controles as integer)                                                as controles,
    cast(t.controles_avec_defaut as integer)                                    as controles_avec_defaut,
    cast(d.jour as date)                                                        as dernier_controle,
    cast(d.defauts_structure as integer)                                        as defauts_structure_dernier,
    cast(d.plateaux_defectueux as integer)                                      as plateaux_defectueux_dernier,
    cast(case
        when d.defauts_structure > 0 or d.plateaux_defectueux >= 3 then 'à réparer'
        when d.plateaux_defectueux > 0 or t.defauts_90j > 0 then 'à surveiller'
        else 'bonne'
    end as text)                                                                as etat
from totaux as t
join dernier as d on d.numero_etagere = t.numero_etagere
