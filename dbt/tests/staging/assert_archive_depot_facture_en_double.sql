{#
  AVERTISSEMENT (ne bloque pas) : factures déposées enregistrées plusieurs fois
  dans l'application archive (même identifiant, même facture).

  Pourquoi : un dépôt en double peut faire payer ou comptabiliser deux fois la
  même facture ; l'entrepôt n'en garde qu'une (stg_archive__factures_deposees).
#}

{{ config(
    severity='warn',
    store_failures=true,
    meta={'service': 'Comptabilité fournisseurs', 'correction': "Supprimer les dépôts en double de la facture dans l'application archive."},
) }}

select id, max(facture_fournisseur) as facture_fournisseur, count(*) as depots
from {{ source('archive', 'depot_facture') }}
group by id
having count(*) > 1
