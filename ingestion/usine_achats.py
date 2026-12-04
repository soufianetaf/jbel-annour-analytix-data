"""Copie des applications des achats (serveur de l'usine) vers l'entrepôt.

Utilisation, depuis la racine du dépôt :

    uv run python -m ingestion.usine_achats --simulation   # contrôles, rien n'est lu
    uv run python -m ingestion.usine_achats                # copie, puis rapprochement

    IA.dbo.RFQ_Orders          demandes de prix aux fournisseurs → raw_ia.rfq_orders
    archive.dbo.depot_facture  factures fournisseurs déposées    → raw_archive.depot_facture

Serveur lu avec le compte « sa » (dérogation déclarée dans .env) : seules
des lectures sont faites, sans verrou. Tables petites : copie complète.

Jamais copiés (liste fermée) : e-mails et téléphones des fournisseurs, chemins
des PDF des factures et des bons de commande.
"""

from __future__ import annotations

import argparse
import sys

from ingestion.x3 import Cible, TableX3, charger

IA = Cible(source="usine", base="IA", schema_source="dbo", schema_raw="raw_ia")
ARCHIVE = Cible(source="usine", base="archive", schema_source="dbo", schema_raw="raw_archive")

TABLES_IA = (
    # Une ligne = un article d'une demande d'achat, envoyé à un fournisseur pour un prix
    TableX3(
        nom="RFQ_Orders",
        cle=("id",),
        montant="qte_da",
        seulement=(
            "id",
            "document",
            "da",  # numéro de la demande d'achat
            "article",
            "designation",
            "marque",
            "qte_da",
            "fournisseur_code",  # code fournisseur Sage X3
            "fournisseur_nom",
            "date_da",
            "status",  # PENDING, SENT, REPLIED, FLAGGED
            "email_sent_at",
            "created_at",
            "traite",
        ),
    ),
)

TABLES_ARCHIVE = (
    # Une ligne = une facture fournisseur déposée, avec le bon de commande et le bon de livraison
    TableX3(
        nom="depot_facture",
        cle=("id",),
        montant="montant_ttc_facture",
        seulement=(
            "id",
            "bc",  # bon de commande
            "bl",  # bon de livraison
            "date_bl",
            "num_bc_exist",
            "montant_ttc_bc",
            "facture_fournisseur",
            "date_facture",
            "montant_ttc_facture",
            "motant_ht_facture",
            "motant_tva_facture",
            "date_depot",
            "type_facture",  # original, copie
            "ICE",  # identifiant fiscal du fournisseur (entreprise)
            "saisie",
            "bl_br",
            "av_facture",
            "dff",
            "entete",
        ),
    ),
)

COPIES = (
    ("usine_ia", TABLES_IA, IA),
    ("usine_archive", TABLES_ARCHIVE, ARCHIVE),
)


def main(arguments: list[str] | None = None) -> int:
    parseur = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parseur.add_argument("--simulation", action="store_true", help="contrôles seulement")
    options = parseur.parse_args(arguments)

    from ingestion.rapprochement import rapprocher_tables

    conforme = True
    for nom_pipeline, tables, cible in COPIES:
        print(f"\n═══ {cible.base} ═══")
        charger(nom_pipeline, tables, simulation=options.simulation, cible=cible)
        if not options.simulation:
            conforme &= rapprocher_tables(tables, cible)
    return 0 if conforme else 1


if __name__ == "__main__":
    sys.exit(main())
