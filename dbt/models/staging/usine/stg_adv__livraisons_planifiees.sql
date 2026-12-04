{#
  Grain : une ligne = une commande client à livrer, dans le planning de l'ADV.
  Source : raw_adv.livraisons (sans commercial ni observation).

  voyages_prevus / voyages_livres : camions prévus et camions livrés
  destination : « CASA » et « CASABLANCA » réunies
  date_prevue : vide si hors de 2020-2035 (contrôle assert_adv_date_livraison_plausible)
#}

select
    cast(id as bigint)                                                      as id_livraison_planifiee,
    cast(date_saisie as date)                                               as date_saisie,
    -- Date prévue hors de 2020-2035 : faute de saisie (« 26 » pour « 2026 ») → vide
    case when date_livraison between '2020-01-01' and '2035-12-31'
         then cast(date_livraison as date) end                              as date_prevue,
    nullif(trim(upper(societe)), '')                                        as client,
    nullif(trim(upper(article)), '')                                        as article,
    case trim(upper(destination))
        when 'CASA' then 'CASABLANCA'
        else nullif(trim(upper(destination)), '')
    end                                                                     as destination,
    nullif(trim(num_bc_client), '')                                         as numero_bc_client,
    nullif(trim(num_bc), '')                                                as numero_commande,
    cast(coalesce(nbr_voyages, 0) as integer)                               as voyages_prevus,
    cast(coalesce(livrees, 0) as integer)                                   as voyages_livres,
    _charge_le
from {{ source('adv', 'livraisons') }}
