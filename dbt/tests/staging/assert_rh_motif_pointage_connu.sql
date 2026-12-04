{#
  AVERTISSEMENT (ne bloque pas) : motifs du pointage Sage X3 JBELRH qui ne
  sont rangés dans aucune catégorie (macro categorie_motif_rh).

  Pourquoi : un nouveau motif créé dans Sage X3 ne compterait ni comme
  présence ni comme absence ; il faut le classer dans la macro.
#}

{{ config(
    severity='warn',
    store_failures=true,
    meta={'service': 'RH', 'correction': "Nouveau motif de pointage : le signaler à l'équipe data pour le classer (présent, congé, maladie, absence…)."},
) }}

select motif, sum(personnes) as personnes, min(jour) as premier_jour
from {{ ref('stg_rh__pointage_motif_jour') }}
where categorie = 'autre'
group by motif
