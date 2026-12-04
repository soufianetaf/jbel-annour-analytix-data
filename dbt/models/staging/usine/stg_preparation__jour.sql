{#
  Grain : une ligne = un jour de la préparation de l'argile.
  Sources : raw_preparation.consomation_additifs et prod_vs1_2_c3.

  Les relevés sont CUMULÉS depuis le début de la journée (vérifié le
  04/12/2026 : le relevé de 7 h 30 vaut environ un tiers de celui de 23 h 58) :
  le total d'une journée est son DERNIER relevé. Une journée dont le dernier
  relevé est avant 22 h est incomplète (journee_complete = false).

  Quantités dans l'unité de l'application (tonnes, à confirmer avec la
  préparation) ; durées « HH:MM:SS » converties en heures.
#}

with consommation as (

    select distinct on (cast(date_insert as date))
        cast(date_insert as date)                       as jour,
        date_insert                                     as releve_consommation,
        qte_argile_preparer, coke, charbon, grignon_olive,
        argile_a, argile_b, argile_c, argile_d, argile_e, argile_f
    from {{ source('preparation', 'consomation_additifs') }}
    order by cast(date_insert as date), date_insert desc

),

production as (

    select distinct on (cast(date_insert as date))
        cast(date_insert as date)                       as jour,
        date_insert                                     as releve_production,
        tonnage_vs1, tonnage_vs2, vitesse_c3,
        {{ duree_hms_heures('heure_marche_vs1') }}                as heures_marche_vs1,
        {{ duree_hms_heures('heure_arret_vs1') }}                 as heures_arret_vs1,
        {{ duree_hms_heures('heure_marche_vs2') }}                as heures_marche_vs2,
        {{ duree_hms_heures('heure_arret_vs2') }}                 as heures_arret_vs2,
        {{ duree_hms_heures('heure_marche_vide_broyeur1') }}      as heures_vide_broyeur1,
        {{ duree_hms_heures('heure_marche_vide_melangeur1') }}    as heures_vide_melangeur1,
        {{ duree_hms_heures('heure_marche_vide_broyeur2') }}      as heures_vide_broyeur2,
        {{ duree_hms_heures('heure_marche_vide_melangeur2') }}    as heures_vide_melangeur2,
        {{ duree_hms_heures('heure_marche_c3') }}                 as heures_marche_c3,
        {{ duree_hms_heures('heure_arret_c3') }}                  as heures_arret_c3
    from {{ source('preparation', 'prod_vs1_2_c3') }}
    order by cast(date_insert as date), date_insert desc

)

select
    coalesce(c.jour, p.jour)                                            as jour,
    coalesce(extract(hour from greatest(c.releve_consommation, p.releve_production)) >= 22, false)
                                                                        as journee_complete,
    cast(c.qte_argile_preparer as numeric(14, 3))                       as argile_preparee,
    cast(c.coke as numeric(12, 3))                                      as coke,
    cast(c.charbon as numeric(12, 3))                                   as charbon,
    cast(c.grignon_olive as numeric(12, 3))                             as grignon_olive,
    cast(p.tonnage_vs1 as numeric(14, 3))                               as tonnage_vs1,
    cast(p.tonnage_vs2 as numeric(14, 3))                               as tonnage_vs2,
    cast(p.vitesse_c3 as numeric(8, 3))                                 as vitesse_c3,
    cast(p.heures_marche_vs1 as numeric(8, 2))                          as heures_marche_vs1,
    cast(p.heures_arret_vs1 as numeric(8, 2))                           as heures_arret_vs1,
    cast(p.heures_marche_vs2 as numeric(8, 2))                          as heures_marche_vs2,
    cast(p.heures_arret_vs2 as numeric(8, 2))                           as heures_arret_vs2,
    cast(coalesce(p.heures_vide_broyeur1, 0) + coalesce(p.heures_vide_broyeur2, 0) as numeric(8, 2))
                                                                        as heures_vide_broyeurs,
    cast(coalesce(p.heures_vide_melangeur1, 0) + coalesce(p.heures_vide_melangeur2, 0) as numeric(8, 2))
                                                                        as heures_vide_melangeurs,
    cast(p.heures_marche_c3 as numeric(8, 2))                           as heures_marche_c3,
    cast(p.heures_arret_c3 as numeric(8, 2))                            as heures_arret_c3
from consommation as c
full join production as p on p.jour = c.jour
