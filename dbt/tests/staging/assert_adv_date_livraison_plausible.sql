{#
  AVERTISSEMENT (ne bloque pas) : livraisons du planning de l'ADV dont la date
  prévue est hors de 2020-2035 (par exemple « 26 » saisi pour « 2026 »).

  Pourquoi : la date prévue sert à calculer les retards ; l'entrepôt la vide.
#}

{{ config(
    severity='warn',
    store_failures=true,
    meta={'service': 'ADV', 'correction': "Corriger la date de livraison prévue dans le planning des livraisons."},
) }}

select id, date_livraison, date_saisie
from {{ source('adv', 'livraisons') }}
where date_livraison not between '2020-01-01' and '2035-12-31'
