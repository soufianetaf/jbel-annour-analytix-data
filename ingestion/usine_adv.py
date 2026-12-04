"""Copie du planning des livraisons de l'ADV (serveur de l'usine) vers l'entrepôt.

Utilisation, depuis la racine du dépôt :

    uv run python -m ingestion.usine_adv --simulation   # contrôles, rien n'est lu
    uv run python -m ingestion.usine_adv                # copie, puis rapprochement

    adv.dbo.livraisons   voyages prévus et livrés par commande client → raw_adv.livraisons

Serveur lu avec le compte « sa » (dérogation déclarée dans .env) : seules
des lectures sont faites, sans verrou. Table petite : copie complète.

Jamais copiés : le prénom du commercial, les observations en texte libre, les
identifiants des utilisateurs qui saisissent.
"""

from __future__ import annotations

import argparse
import sys

from ingestion.x3 import Cible, TableX3, charger

ADV = Cible(source="usine", base="adv", schema_source="dbo", schema_raw="raw_adv")

TABLES = (
    TableX3(
        nom="livraisons",
        cle=("id",),
        montant="nbr_voyages",
        seulement=(
            "id",
            "date_saisie",
            "num_bc_client",  # bon de commande du client
            "num_bc",  # commande Sage X3, quand elle est saisie
            "societe",  # client
            "article",
            "destination",
            "date_livraison",  # date prévue
            "nbr_voyages",  # voyages prévus
            "livrees",  # voyages livrés
            "created_at",
            "updated_at",
        ),
    ),
)


def main(arguments: list[str] | None = None) -> int:
    parseur = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parseur.add_argument("--simulation", action="store_true", help="contrôles seulement")
    options = parseur.parse_args(arguments)

    from ingestion.rapprochement import rapprocher_tables

    charger("usine_adv", TABLES, simulation=options.simulation, cible=ADV)
    if options.simulation:
        return 0
    return 0 if rapprocher_tables(TABLES, ADV) else 1


if __name__ == "__main__":
    sys.exit(main())
