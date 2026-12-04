{#
  Grain : une ligne = un trajet d'un camion d'argile, de la carrière à l'usine.
  Sources : raw_x3.xtrard (trajets) et raw_x3.xtrarh (bon : carrière, transporteur).

  jour            : date du trajet ; à défaut (date vide de Sage X3), celle du bon
  carriere        : écritures harmonisées (« BENI YAKHLAF » → « BENI YAKHLEF »)
  tonnes          : vide hors de 1 à 60 t (un camion ne porte pas plus)
  minutes_sur_site: sortie - entrée (heures « HHMM ») ; vide si l'une manque ou
                    si la sortie précède l'entrée
#}

with trajets as (

    select
        {{ texte_x3('d.xbnt_0') }}                                          as numero_bon,
        d.xlin_0                                                            as ligne,
        coalesce({{ date_x3('d.xdatl_0') }}, {{ date_x3('h.xdat_0') }})     as jour,
        {{ texte_x3('d.xmat_0') }}                                          as camion,
        case when d.xhent_0 ~ '^[0-2][0-9][0-5][0-9]$'
             then substr(d.xhent_0, 1, 2)::int * 60 + substr(d.xhent_0, 3, 2)::int end
                                                                            as minute_entree,
        case when d.xhsor_0 ~ '^[0-2][0-9][0-5][0-9]$'
             then substr(d.xhsor_0, 1, 2)::int * 60 + substr(d.xhsor_0, 3, 2)::int end
                                                                            as minute_sortie,
        case when d.xqte_0 between 1 and 60 then d.xqte_0 end               as tonnes,
        case upper(trim(h.xcar_0))
            when 'BENI YAKHLAF' then 'BENI YAKHLEF'
            else nullif(upper(trim(h.xcar_0)), '')
        end                                                                 as carriere,
        {{ texte_x3('h.xtr_0') }}                                           as transporteur,
        {{ texte_x3('h.xcodt_0') }}                                         as code_transporteur,
        h.xdist_0                                                           as distance_km,
        d._charge_le
    from {{ source('x3', 'xtrard') }} as d
    left join {{ source('x3', 'xtrarh') }} as h on h.xbnt_0 = d.xbnt_0

)

select
    *,
    case when minute_sortie >= minute_entree then minute_sortie - minute_entree end
                                                                            as minutes_sur_site
from trajets
