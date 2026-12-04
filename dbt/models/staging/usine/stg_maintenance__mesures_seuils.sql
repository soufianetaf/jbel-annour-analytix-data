{#
  Grain : une ligne = une mesure d'un équipement lors d'une checklist d'atelier.
  Sources : raw_maintenance_controles.checklist_details, checklists, affectations
  (lignes supprimées dans l'application écartées).

  hors_seuil : valeur sous le seuil bas (lsp) ou au-dessus du seuil haut (hsp)
  sens       : « bas » ou « haut » ; vide dans les seuils
#}

select
    cast(d.id as bigint)                                    as id_mesure,
    cast(c.id as bigint)                                    as id_checklist,
    cast(c.date as date)                                    as jour,
    {{ zone_usine('coalesce(a.zone, c.zone)') }}            as zone,
    nullif(trim(a.affectation), '')                         as equipement,
    cast(d.valeur_reelle as numeric(14, 3))                 as valeur,
    cast(d.lsp as numeric(14, 3))                           as seuil_bas,
    cast(d.hsp as numeric(14, 3))                           as seuil_haut,
    cast(d.puissance as numeric(14, 3))                     as puissance,
    nullif(trim(c.unite_valeur_reelle), '')                 as unite,
    (d.valeur_reelle < d.lsp or d.valeur_reelle > d.hsp)    as hors_seuil,
    case when d.valeur_reelle < d.lsp then 'bas'
         when d.valeur_reelle > d.hsp then 'haut' end       as sens,
    d._charge_le
from {{ source('maintenance_controles', 'checklist_details') }} as d
join {{ source('maintenance_controles', 'checklists') }} as c on c.id = d.checklist_id
left join {{ source('maintenance_controles', 'affectations') }} as a on a.id = d.affectation_id
where d.deleted_at is null
  and c.deleted_at is null
