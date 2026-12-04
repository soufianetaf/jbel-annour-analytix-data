{#
  Grain : une ligne = une facture fournisseur déposée (application archive).

  Le fournisseur vient du bon de commande dans Sage X3 (1 641 factures sur
  1 653 le retrouvent, 04/12/2026).

      ecart_ttc        = montant TTC facturé - montant TTC du bon de commande
      statut_ecart     = conforme (écart d'au plus 1 MAD), au-dessus de la commande,
                         en dessous de la commande (livraison partielle, remise…),
                         sans commande (bon de commande inconnu ou sans montant)
      jours_avant_depot = jours entre la date de la facture et son dépôt
#}

with depots as (

    select * from {{ ref('stg_archive__factures_deposees') }}

),

commandes as (

    -- Un même numéro peut exister dans plusieurs sociétés : un fournisseur par numéro
    select numero_commande, min(fournisseur) as fournisseur
    from {{ ref('stg_x3__commandes_achat') }}
    group by numero_commande

)

select
    cast(d.id_depot as bigint)                                                  as id_depot,
    cast(date_trunc('month', coalesce(d.date_facture, cast(d.depose_le as date))) as date)
                                                                                as mois,
    cast(d.numero_commande as text)                                             as numero_commande,
    cast(c.numero_commande is not null as boolean)                              as commande_trouvee,
    cast(coalesce(f.cle_fournisseur, {{ cle_inconnue() }}) as text)              as cle_fournisseur,
    cast(coalesce(f.nom_fournisseur, 'Fournisseur inconnu') as text)            as nom_fournisseur,
    cast(d.numero_facture_fournisseur as text)                                  as numero_facture_fournisseur,
    cast(d.date_facture as date)                                                as date_facture,
    cast(d.depose_le as date)                                                   as date_depot,
    cast(cast(d.depose_le as date) - d.date_facture as integer)                 as jours_avant_depot,
    cast(d.type_facture as text)                                                as type_facture,
    cast(d.montant_ttc_commande as numeric(18, 2))                              as montant_ttc_commande,
    cast(d.montant_ttc_facture as numeric(18, 2))                               as montant_ttc_facture,
    cast(d.montant_ttc_facture - d.montant_ttc_commande as numeric(18, 2))      as ecart_ttc,
    cast((d.montant_ttc_facture - d.montant_ttc_commande) / nullif(d.montant_ttc_commande, 0)
         as numeric(12, 4))                                                     as ecart_pct,
    cast(case
        when coalesce(d.montant_ttc_commande, 0) = 0 then 'sans commande'
        when abs(d.montant_ttc_facture - d.montant_ttc_commande) <= 1 then 'conforme'
        when d.montant_ttc_facture > d.montant_ttc_commande then 'au-dessus de la commande'
        else 'en dessous de la commande'
    end as text)                                                                as statut_ecart
from depots as d
left join commandes as c on c.numero_commande = d.numero_commande
left join {{ ref('dim_fournisseur') }} as f on f.code_fournisseur = c.fournisseur
