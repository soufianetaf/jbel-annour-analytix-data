{#
  Grain : une ligne = un valideur sollicité pour un article d'une demande
  d'achat (lien de validation envoyé par e-mail).
  Source : raw_espace_magasin.approval_tokens (le jeton n'est pas copié).

  utilise = le valideur a cliqué sur le lien (validé ou refusé) ;
  un lien non utilisé et expiré = sollicitation restée sans réponse.
#}

select
    nullif(trim(numero_da), '')                         as numero_da,
    nullif(trim(approver_role), '')                     as role_valideur,
    nullif(trim(code_article), '')                      as code_article,
    cast(expiration as timestamp)                       as expire_le,
    coalesce(used, false)                               as utilise,
    _charge_le
from {{ source('espace_magasin', 'approval_tokens') }}
