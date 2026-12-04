{#
  Grain : une ligne = une étagère contrôlée lors d'une fiche de contrôle.
  Source : raw_maintenance_controles.controle_etageres (vrai = défaut sur l'élément).

  defauts_structure : galet, roulement, axe, châssis (l'étagère ne roule plus bien)
  plateaux_defectueux : nombre de plateaux (sur 14) avec un défaut
#}

{% set plateaux = range(1, 15) %}

select
    cast(id as bigint)                                                      as id_controle,
    cast(fiche_id as bigint)                                                as id_fiche,
    cast(created_at as date)                                                as jour,
    cast(n_etg as integer)                                                  as numero_etagere,
    coalesce(galet, false)                                                  as defaut_galet,
    coalesce(roulement, false)                                              as defaut_roulement,
    coalesce(axe, false)                                                    as defaut_axe,
    coalesce(chassis, false)                                                as defaut_chassis,
    cast(coalesce(galet, false)::int + coalesce(roulement, false)::int
         + coalesce(axe, false)::int + coalesce(chassis, false)::int as integer)
                                                                            as defauts_structure,
    cast({% for i in plateaux %}coalesce(plateau_{{ i }}, false)::int{% if not loop.last %} + {% endif %}{% endfor %}
         as integer)                                                        as plateaux_defectueux,
    _charge_le
from {{ source('maintenance_controles', 'controle_etageres') }}
