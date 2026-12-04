{#
  Grain : une ligne = un rôle de valideur des demandes d'achat (PDG, RES_dga…).

  Chaque sollicitation est un lien de validation envoyé par e-mail.
      traitees      = liens utilisés (le valideur a validé ou refusé)
      en_attente    = liens non utilisés et encore valables
      sans_reponse  = liens non utilisés et expirés : la demande est restée bloquée
      taux_reponse  = traitees / (traitees + sans_reponse)
#}

select
    cast(role_valideur as text)                                                 as role_valideur,
    cast(count(*) as integer)                                                   as sollicitations,
    cast(count(*) filter (where utilise) as integer)                            as traitees,
    cast(count(*) filter (where not utilise and expire_le > current_timestamp) as integer)
                                                                                as en_attente,
    cast(count(*) filter (where not utilise and expire_le <= current_timestamp) as integer)
                                                                                as sans_reponse,
    cast(count(distinct numero_da) as integer)                                  as demandes_achat,
    cast(count(*) filter (where utilise)::numeric
         / nullif(count(*) filter (where utilise or expire_le <= current_timestamp), 0)
         as numeric(6, 4))                                                      as taux_reponse,
    cast(max(expire_le) as timestamp)                                           as derniere_sollicitation
from {{ ref('stg_espace_magasin__validations_da') }}
where role_valideur is not null
group by role_valideur
