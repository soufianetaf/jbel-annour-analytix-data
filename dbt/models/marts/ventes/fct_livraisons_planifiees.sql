{#
  Grain : une ligne = une commande client à livrer, dans le planning de l'ADV.

      voyages_restants = prévus - livrés (jamais négatif)
      statut           = livrée (tous les voyages), partielle, non livrée
      en_retard        = date prévue passée et voyages restants
      jours_retard     = jours depuis la date prévue, pour une commande en retard
#}

select
    cast(id_livraison_planifiee as bigint)                                      as id_livraison_planifiee,
    cast(date_saisie as date)                                                   as date_saisie,
    cast(date_prevue as date)                                                   as date_prevue,
    cast(date_trunc('month', coalesce(date_prevue, date_saisie)) as date)       as mois,
    cast(client as text)                                                        as client,
    cast(article as text)                                                       as article,
    cast(destination as text)                                                   as destination,
    cast(numero_bc_client as text)                                              as numero_bc_client,
    cast(numero_commande as text)                                               as numero_commande,
    cast(voyages_prevus as integer)                                             as voyages_prevus,
    cast(voyages_livres as integer)                                             as voyages_livres,
    cast(greatest(voyages_prevus - voyages_livres, 0) as integer)               as voyages_restants,
    cast(case
        when voyages_prevus > 0 and voyages_livres >= voyages_prevus then 'livrée'
        when voyages_livres > 0 then 'partielle'
        else 'non livrée'
    end as text)                                                                as statut,
    cast(date_prevue < current_date and voyages_livres < voyages_prevus as boolean)
                                                                                as en_retard,
    cast(case when date_prevue < current_date and voyages_livres < voyages_prevus
              then current_date - date_prevue end as integer)                   as jours_retard
from {{ ref('stg_adv__livraisons_planifiees') }}
