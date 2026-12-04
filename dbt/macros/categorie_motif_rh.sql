{#
  Catégorie d'un motif du pointage Sage X3 JBELRH.

  present             : la personne travaille (sur site, en déplacement, à distance)
  repos               : jour non travaillé prévu (repos, samedi, férié, récupération)
  conge               : congés planifiés (payé, naissance, mariage, décès, non payé)
  maladie             : maladie et accident du travail
  absence_injustifiee : absence non justifiée, demi-journée non payée, mise à pied
  absence_justifiee   : absence justifiée
  sortie              : départ de l'entreprise
  non_renseigne       : fiche en cours de saisie, motif vide, ou motifs rares fusionnés
  autre               : motif inconnu (contrôle assert_rh_motif_pointage_connu)

  Jours attendus = présent + congé + maladie + absences (le repos n'est pas attendu).
#}
{% macro categorie_motif_rh(colonne) -%}
    case lower(trim({{ colonne }}))
        when 'présent' then 'present'
        when 'déplacement' then 'present'
        when 'travail a distance' then 'present'
        when 'repos' then 'repos'
        when 'repos samedi' then 'repos'
        when 'jour férié' then 'repos'
        when 'récupération' then 'repos'
        when 'congé payé' then 'conge'
        when 'congé de naissance' then 'conge'
        when 'congé mariage' then 'conge'
        when 'décès paié' then 'conge'
        when 'décès non paié' then 'conge'
        when 'congé non payé' then 'conge'
        when 'congé maladie' then 'maladie'
        when 'at' then 'maladie'
        when 'at non déclaré' then 'maladie'
        when 'absence non justifié' then 'absence_injustifiee'
        when '1/2 jour d''absence non paié' then 'absence_injustifiee'
        when 'mise à pied' then 'absence_injustifiee'
        when 'absence justifié' then 'absence_justifiee'
        when 'démission' then 'sortie'
        when 'en cours de saisie..' then 'non_renseigne'
        when 'non renseigné' then 'non_renseigne'
        when 'autres (moins de 5 personnes)' then 'non_renseigne'
        else 'autre'
    end
{%- endmacro %}
