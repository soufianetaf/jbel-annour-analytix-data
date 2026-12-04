{#
  Grain : une ligne = un relevé d'un doseur de la préparation (fin de poste :
  7 h 30, 15 h 30, 23 h 58).
  Sources : raw_preparation.recette_ds1 … ds6 (argile), recette_ds_charbon,
  recette_ds_cocke_brute, recette_ds_biomasse (additifs), réunies.

  kg_par_m : débit du doseur sur le convoyeur C3, en kg par mètre (0 à l'arrêt)
  matiere  : type d'argile du doseur (« ________ » = doseur vide → null),
             ou l'additif (Charbon, Coke brut, Biomasse)
#}

{% set doseurs = [
    ('recette_ds1', 'ds1', 'argile'), ('recette_ds2', 'ds2', 'argile'), ('recette_ds3', 'ds3', 'argile'),
    ('recette_ds4', 'ds4', 'argile'), ('recette_ds5', 'ds5', 'argile'), ('recette_ds6', 'ds6', 'argile'),
    ('recette_ds_charbon', 'charbon', 'additif'), ('recette_ds_cocke_brute', 'coke', 'additif'),
    ('recette_ds_biomasse', 'biomasse', 'additif'),
] %}

{% for table, doseur, nature in doseurs %}
select
    '{{ doseur }}'                                                  as doseur,
    '{{ nature }}'                                                  as nature,
    cast(id as bigint)                                              as id_releve,
    cast(date as date)                                              as jour,
    cast(date + heure as timestamp)                                 as releve_le,
    {% if nature == 'argile' -%}
    nullif(nullif(trim(upper(type_argile)), ''), '________')        as matiere,
    {%- else -%}
    '{{ {"charbon": "CHARBON", "coke": "COKE BRUT", "biomasse": "BIOMASSE"}[doseur] }}'    as matiere,
    {%- endif %}
    lower(trim(etat)) = 'marche'                                    as en_marche,
    cast(case when lower(trim(etat)) = 'marche'
              then greatest(qte_argile_convoyeur_c3_kg_m, 0) else 0 end as numeric(12, 4))
                                                                    as kg_par_m,
    cast(frequence as numeric(8, 2))                                as frequence_hz,
    nullif(nullif(trim(replace(stock_destination, 'Vers ', '')), ''), '________')
                                                                    as stock_destination,
    _charge_le
from {{ source('preparation', table) }}
{% if not loop.last %}union all{% endif %}
{% endfor %}
