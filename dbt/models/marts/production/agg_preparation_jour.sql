{#
  Grain : une ligne = un jour. La recette de la préparation de l'argile, ce que
  la préparation a fait, et les résultats de l'usine le même jour.

  Recette : pour chaque relevé (fin de poste), débit de chaque matière sur le
  convoyeur C3 (somme des doseurs, kg par mètre) ; la recette du jour est la
  moyenne des relevés du jour.
      part_<argile>          = débit de cette argile / débit total d'argile
      part_recycles          = casse cuite + rebuts courts et casse sèche recyclés
      additifs_pour_100_kg   = (coke + biomasse + charbon) / argile × 100

  Résultats du même jour (agg_energie_jour, agg_pertes_poids_jour) : une brique
  préparée sèche puis cuit les jours suivants. Comparer des semaines ou des
  recettes stables, pas un jour seul ; un écart de résultats entre deux recettes
  est une piste, pas une preuve.
#}

with releves as (

    -- Débit de chaque matière à chaque relevé (somme des doseurs qui la portent ;
    -- 0 si aucun doseur ne la porte, pour que la moyenne du jour reste juste)
    select
        jour,
        releve_le,
        coalesce(sum(kg_par_m) filter (where nature = 'argile'), 0)                                  as argile,
        coalesce(sum(kg_par_m) filter (where matiere = 'TOUALAA'), 0)                                as toualaa,
        coalesce(sum(kg_par_m) filter (where matiere = 'EL GARA'), 0)                                as el_gara,
        coalesce(sum(kg_par_m) filter (where matiere = 'BEN SLIMANE'), 0)                            as ben_slimane,
        coalesce(sum(kg_par_m) filter (where matiere = 'CASSE CUIT'), 0)                             as casse_cuite,
        coalesce(sum(kg_par_m) filter (where matiere like 'RCOURTES%'), 0)                           as rebuts_recycles,
        coalesce(sum(kg_par_m) filter (where matiere = 'COKE BRUT'), 0)                              as coke,
        coalesce(sum(kg_par_m) filter (where matiere = 'BIOMASSE'), 0)                               as biomasse,
        coalesce(sum(kg_par_m) filter (where matiere = 'CHARBON'), 0)                                as charbon
    from {{ ref('stg_preparation__dosages') }}
    group by jour, releve_le

),

recette as (

    select
        jour,
        count(*)                                                                        as releves,
        avg(argile)                                                                     as argile,
        avg(toualaa) as toualaa, avg(el_gara) as el_gara, avg(ben_slimane) as ben_slimane,
        avg(casse_cuite) as casse_cuite, avg(rebuts_recycles) as rebuts_recycles,
        avg(coke) as coke, avg(biomasse) as biomasse, avg(charbon) as charbon
    from releves
    group by jour

),

pertes as (

    select jour, avg(perte_sechage) as perte_sechage, avg(perte_cuisson) as perte_cuisson
    from {{ ref('agg_pertes_poids_jour') }}
    group by jour

),

parts as (

    select
        r.*,
        r.toualaa / nullif(r.argile, 0)                                                 as part_toualaa,
        r.el_gara / nullif(r.argile, 0)                                                 as part_el_gara,
        r.ben_slimane / nullif(r.argile, 0)                                             as part_ben_slimane,
        (coalesce(r.casse_cuite, 0) + coalesce(r.rebuts_recycles, 0)) / nullif(r.argile, 0)
                                                                                        as part_recycles
    from recette as r

)

select
    cast(coalesce(p.jour, j.jour) as date)                                              as jour,
    cast(p.releves as integer)                                                          as releves_recette,
    cast(p.argile as numeric(10, 3))                                                    as argile_kg_par_m,
    cast(p.part_toualaa as numeric(6, 4))                                               as part_toualaa,
    cast(p.part_el_gara as numeric(6, 4))                                               as part_el_gara,
    cast(p.part_ben_slimane as numeric(6, 4))                                           as part_ben_slimane,
    cast(p.part_recycles as numeric(6, 4))                                              as part_recycles,
    cast(case
        when p.argile is null or p.argile = 0 then null
        when greatest(coalesce(p.part_toualaa, 0), coalesce(p.part_el_gara, 0), coalesce(p.part_ben_slimane, 0),
                      coalesce(p.part_recycles, 0)) = coalesce(p.part_el_gara, 0) then 'El Gara'
        when greatest(coalesce(p.part_toualaa, 0), coalesce(p.part_ben_slimane, 0), coalesce(p.part_recycles, 0))
             = coalesce(p.part_ben_slimane, 0) then 'Ben Slimane'
        when greatest(coalesce(p.part_toualaa, 0), coalesce(p.part_recycles, 0)) = coalesce(p.part_toualaa, 0)
            then 'Toualaa'
        else 'Recyclés'
    end as text)                                                                        as argile_principale,
    cast((coalesce(p.coke, 0) + coalesce(p.biomasse, 0) + coalesce(p.charbon, 0)) * 100 / nullif(p.argile, 0)
         as numeric(8, 3))                                                              as additifs_pour_100_kg,
    cast(p.coke * 100 / nullif(p.argile, 0) as numeric(8, 3))                           as coke_pour_100_kg,
    cast(p.biomasse * 100 / nullif(p.argile, 0) as numeric(8, 3))                       as biomasse_pour_100_kg,
    -- Ce que la préparation a fait (dernier relevé du jour : cumul de la journée)
    cast(coalesce(j.journee_complete, false) as boolean)                                as journee_complete,
    cast(j.argile_preparee as numeric(14, 3))                                           as argile_preparee,
    cast(j.coke as numeric(12, 3))                                                      as coke_consomme,
    cast(j.grignon_olive as numeric(12, 3))                                             as grignon_consomme,
    cast(coalesce(j.tonnage_vs1, 0) + coalesce(j.tonnage_vs2, 0) as numeric(14, 3))     as tonnage_prepare,
    cast(coalesce(j.heures_marche_vs1, 0) + coalesce(j.heures_marche_vs2, 0) as numeric(8, 2))
                                                                                        as heures_marche,
    cast(j.heures_vide_broyeurs as numeric(8, 2))                                       as heures_vide_broyeurs,
    cast(j.heures_vide_melangeurs as numeric(8, 2))                                     as heures_vide_melangeurs,
    -- Résultats de l'usine le même jour
    cast(e.tonnes_cuites as numeric(18, 3))                                             as tonnes_cuites,
    cast(e.kwh_par_tonne as numeric(12, 3))                                             as kwh_par_tonne,
    cast(e.coke_kg_par_tonne as numeric(12, 3))                                         as coke_kg_par_tonne_four,
    cast(pe.perte_sechage as numeric(8, 4))                                             as perte_sechage,
    cast(pe.perte_cuisson as numeric(8, 4))                                             as perte_cuisson
from parts as p
full join {{ ref('stg_preparation__jour') }} as j on j.jour = p.jour
left join {{ ref('agg_energie_jour') }} as e on e.jour = coalesce(p.jour, j.jour)
left join pertes as pe on pe.jour = coalesce(p.jour, j.jour)
