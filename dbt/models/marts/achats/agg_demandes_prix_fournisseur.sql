{#
  Grain : une ligne = un fournisseur × un mois d'envoi des demandes de prix.

      envoyees  = articles de DA envoyés au fournisseur (statut SENT, REPLIED, FLAGGED)
      repondues = articles dont la réponse a été reçue (REPLIED)
      taux_reponse = repondues / envoyees
#}

with demandes as (

    select
        d.*,
        coalesce(f.cle_fournisseur, {{ cle_inconnue() }})                       as cle_fournisseur,
        coalesce(f.nom_fournisseur, d.nom_fournisseur_saisi, 'Fournisseur inconnu')
                                                                                as nom_fournisseur
    from {{ ref('stg_ia__demandes_prix') }} as d
    left join {{ ref('dim_fournisseur') }} as f on f.code_fournisseur = d.code_fournisseur

)

select
    cast(cle_fournisseur as text)                                               as cle_fournisseur,
    cast(max(nom_fournisseur) as text)                                          as nom_fournisseur,
    cast(date_trunc('month', coalesce(envoyee_le, creee_le, date_da)) as date)  as mois,
    cast(count(*) filter (where statut in ('SENT', 'REPLIED', 'FLAGGED')) as integer)
                                                                                as envoyees,
    cast(count(*) filter (where statut = 'REPLIED') as integer)                 as repondues,
    cast(count(*) filter (where statut = 'PENDING') as integer)                 as en_attente_envoi,
    cast(count(distinct numero_da) as integer)                                  as demandes_achat,
    cast(count(*) filter (where statut = 'REPLIED')::numeric
         / nullif(count(*) filter (where statut in ('SENT', 'REPLIED', 'FLAGGED')), 0)
         as numeric(6, 4))                                                      as taux_reponse
from demandes
group by cle_fournisseur, cast(date_trunc('month', coalesce(envoyee_le, creee_le, date_da)) as date)
