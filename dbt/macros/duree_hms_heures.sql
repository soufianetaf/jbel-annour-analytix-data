{#
  Durée « HH:MM:SS » (texte, éventuellement plus de 24 h) → heures décimales ;
  vide si le texte n'a pas ce format.
#}
{% macro duree_hms_heures(colonne) -%}
    case when {{ colonne }} ~ '^[0-9]{1,3}:[0-9]{2}:[0-9]{2}$'
         then split_part({{ colonne }}, ':', 1)::numeric
              + split_part({{ colonne }}, ':', 2)::numeric / 60
              + split_part({{ colonne }}, ':', 3)::numeric / 3600 end
{%- endmacro %}
