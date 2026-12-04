"""Copie de la maintenance (serveur de l'usine) vers l'entrepôt.

Utilisation, depuis la racine du dépôt :

    uv run python -m ingestion.usine_maintenance --simulation
    uv run python -m ingestion.usine_maintenance

Base maintenance_2026, schéma maintenance : maintenance préventive
    equipements, actions, equipement_actions   équipements et points de contrôle
    rapports, rapports_quotidiens              tournées de contrôle par zone et poste
    resultats_controle                         résultat de chaque point (C, NC, vide)
    ordre_travail                              ordres de travail ouverts sur un NC
Base maintenance_2026, schéma dbo : interventions sur panne
    interventions, lignes_intervention         fiches et lignes d'intervention
Base maintenance, schéma dbo : demandes d'intervention (saisies seulement là)
    demandes_intervention
Base maintenance, schéma dbo : contrôles d'atelier → raw_maintenance_controles
    checklists, checklist_details, affectations   mesures avec seuils bas et haut
    fiches_controle_etageres, controle_etageres   état des étagères (galets, plateaux…)
Base methodes : carnet des travaux                → raw_methodes.travaux
Base gmao : interventions sur le monobloc         → raw_gmao.monobloc

Les contrôles préventifs de l'ancienne base « maintenance » ne sont pas lus :
maintenance_2026 est l'application en service (2 118 tournées contre 378) et
les deux bases n'ont aucune fiche en commun (vérifié le 26/11/2026).
suivi_interventions n'est pas lu : ses 407 fiches sont toutes dans
interventions.

Jamais copiés : les noms d'intervenants et de contrôleurs, les identifiants
des utilisateurs, les commentaires, anomalies, causes, constats, remarques et
travaux en texte libre, les signatures, les photos (avant / après).
"""

from __future__ import annotations

import argparse
import sys

from ingestion.x3 import Cible, TableX3, charger

PREVENTIF = Cible(
    source="usine",
    base="maintenance_2026",
    schema_source="maintenance",
    schema_raw="raw_maintenance",
)
INTERVENTIONS = Cible(
    source="usine",
    base="maintenance_2026",
    schema_source="dbo",
    schema_raw="raw_maintenance_interventions",
)
DEMANDES = Cible(
    source="usine", base="maintenance", schema_source="dbo", schema_raw="raw_maintenance_demandes"
)

CONTROLES = Cible(
    source="usine", base="maintenance", schema_source="dbo", schema_raw="raw_maintenance_controles"
)
METHODES = Cible(source="usine", base="methodes", schema_source="dbo", schema_raw="raw_methodes")
GMAO = Cible(source="usine", base="gmao", schema_source="dbo", schema_raw="raw_gmao")

TABLES_CONTROLES = (
    # Checklists : une fiche par zone et par contrôle ; une mesure par équipement,
    # avec ses seuils bas (lsp) et haut (hsp). Sans le nom du contrôleur.
    TableX3(
        nom="checklists",
        cle=("id",),
        seulement=(
            "id",
            "zone",
            "date",
            "heure",
            "status",
            "unite_puissance",
            "unite_lsp",
            "unite_hsp",
            "unite_valeur_reelle",
            "created_at",
            "deleted_at",
        ),
    ),
    TableX3(
        nom="checklist_details",
        cle=("id",),
        montant="valeur_reelle",
        seulement=(
            "id",
            "checklist_id",
            "affectation_id",
            "puissance",
            "lsp",
            "hsp",
            "valeur_reelle",
            "created_at",
            "deleted_at",
        ),
    ),
    TableX3(
        nom="affectations",
        cle=("id",),
        seulement=("id", "zone", "affectation", "created_at", "deleted_at"),
    ),
    # Étagères : une fiche de contrôle, puis une ligne par étagère (vrai = défaut).
    # Sans le contrôleur (checked_by) ni la remarque en texte libre.
    TableX3(
        nom="fiches_controle_etageres",
        cle=("id",),
        seulement=("id", "status", "created_at", "updated_at"),
    ),
    TableX3(
        nom="controle_etageres",
        cle=("id",),
        seulement=(
            "id",
            "fiche_id",
            "n_etg",
            "galet",
            "roulement",
            "axe",
            "chassis",
            *(f"plateau_{i}" for i in range(1, 15)),
            "created_at",
        ),
    ),
)

TABLES_METHODES = (
    # Carnet des travaux : sans l'anomalie, l'action, le rapport ni l'intervenant (texte libre)
    TableX3(
        nom="travaux",
        cle=("id",),
        montant="quantite",
        seulement=(
            "id",
            "zone",
            "equipement",
            "numero_ot",
            "code_article",
            "quantite",
            "statut",
            "priorite",
            "duree_prevue",
            "type",
            "date_creation_intervention",
            "date_intervention",
            "debut_heure_intervention",
            "fin_heure_intervention",
            "temps_intervention",
            "date_realisation",
            "created_at",
            "updated_at",
        ),
    ),
)

TABLES_GMAO = (
    # Interventions sur le monobloc : sans le technicien ni les photos
    TableX3(
        nom="monobloc",
        cle=("Id",),
        montant="Qte_changee",
        seulement=(
            "Id",
            "machine",
            "Type_intervention",
            "Equipe",
            "Date_depart",
            "Heure_depart",
            "Date_fin",
            "Heure_fin",
            "Qte_changee",
            "code_barre",
        ),
    ),
)

TABLES_PREVENTIF = (
    TableX3(
        nom="equipements",
        cle=("id",),
        seulement=("id", "nom", "ordre", "codeE_sage", "created_at", "updated_at"),
    ),
    TableX3(nom="actions", cle=("id",), seulement=("id", "description", "created_at")),
    TableX3(
        nom="equipement_actions",
        cle=("id",),
        seulement=("id", "equipement_id", "action_id", "ordre", "created_at"),
    ),
    TableX3(
        nom="rapports",
        cle=("id",),
        seulement=("id", "type", "shift", "created_at"),  # type = zone
    ),
    TableX3(
        nom="rapports_quotidiens",
        cle=("id",),
        seulement=(
            "id",
            "rapport_id",
            "equipe",  # A, B, C, D
            "date_controle",
            "statut",
            "created_at",
            "updated_at",
        ),
    ),
    TableX3(
        nom="resultats_controle",
        cle=("id",),
        montant="quantite",
        seulement=(
            "id",
            "rapport_quotidien_id",
            "equipement_action_id",
            "statut",  # C conforme, NC non conforme, Empty non rempli
            "priorite",
            "type",
            "nature",
            "nc_type",
            "n_ot",
            "code_article",
            "quantite",
            "created_at",
            "updated_at",
        ),
    ),
    TableX3(
        nom="ordre_travail",
        cle=("id",),
        montant="quantite",
        seulement=(
            "id",
            "equipement_action_id",
            "rapport_quotidien_id",
            "numéro_ot",  # orthographe de la source
            "statut",
            "priorite",
            "type",
            "nature",
            "temps",  # temps prévu, saisi en texte
            "code_article",
            "quantite",
            "created_at",
            "updated_at",
        ),
    ),
)

TABLES_INTERVENTIONS = (
    TableX3(
        nom="interventions",
        cle=("id",),
        seulement=(
            "id",
            "numero_fiche",
            "date_fiche",
            "zone",
            "service_maintenance",
            "equipe",
            "shift",
            "created_at",
            "updated_at",
        ),
    ),
    TableX3(
        nom="lignes_intervention",
        cle=("id",),
        montant="qte",
        seulement=(
            "id",
            "intervention_id",
            "date_ligne",
            "equipement_ensemble",  # équipement concerné
            "etat_machine",  # ARR, EM, TM
            "type_panne",
            "type_intervention",  # curatif, palliatif
            "debut",
            "fin",
            "duree",  # saisie en texte, contrôle de debut / fin
            "code_article_pdr",  # pièces de rechange (JSON)
            "qte",
            "numero_ot",
            "created_at",
            "updated_at",
        ),
    ),
)

TABLES_DEMANDES = (
    TableX3(
        nom="demandes_intervention",
        cle=("id",),
        montant="compteur_machine",
        seulement=(
            "id",
            "service",
            "machine",
            "code_machine",
            "etat_machine",
            "compteur_machine",
            "urgence",  # +, ++, +++
            "type_intervention",
            "action_efficace",
            "statut",
            "date_heure_panne",
            "date_heure_debut",
            "date_heure_remise_service",
            "created_at",
            "updated_at",
        ),
    ),
)

COPIES = (
    ("usine_maintenance_preventif", TABLES_PREVENTIF, PREVENTIF),
    ("usine_maintenance_interventions", TABLES_INTERVENTIONS, INTERVENTIONS),
    ("usine_maintenance_demandes", TABLES_DEMANDES, DEMANDES),
    ("usine_maintenance_controles", TABLES_CONTROLES, CONTROLES),
    ("usine_methodes", TABLES_METHODES, METHODES),
    ("usine_gmao", TABLES_GMAO, GMAO),
)


def main(arguments: list[str] | None = None) -> int:
    parseur = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parseur.add_argument("--simulation", action="store_true", help="contrôles seulement")
    options = parseur.parse_args(arguments)

    from ingestion.rapprochement import rapprocher_tables

    conforme = True
    for nom_pipeline, tables, cible in COPIES:
        print(f"\n═══ {cible.base}.{cible.schema_source} ═══")
        charger(nom_pipeline, tables, simulation=options.simulation, cible=cible)
        if not options.simulation:
            conforme &= rapprocher_tables(tables, cible)
    return 0 if conforme else 1


if __name__ == "__main__":
    sys.exit(main())
