"""Copie de l'application de la préparation de l'argile (serveur de l'usine) vers l'entrepôt.

Utilisation, depuis la racine du dépôt :

    uv run python -m ingestion.usine_preparation --simulation   # contrôles, rien n'est lu
    uv run python -m ingestion.usine_preparation                # copie, puis rapprochement

    Preparation_prod.dbo.Recette_ds1 … Recette_ds6   doseurs d'argile (recette)
    Preparation_prod.dbo.Recette_ds_charbon, _cocke_brute, _BIOMASSE   doseurs d'additifs
    Preparation_prod.dbo.consomation_additifs        argile préparée et additifs consommés
    Preparation_prod.dbo.prod_vs1_2_c3                tonnage préparé, heures de marche et à vide
        → raw_preparation.<table en minuscules>

Les relevés sont faits en fin de poste (7 h 30, 15 h 30, 23 h 58) ; ceux de la
consommation et de la production sont CUMULÉS depuis le début de la journée.

Serveur lu avec le compte « sa » (dérogation déclarée dans .env) : seules
des lectures sont faites, sans verrou. Tables petites : copie complète.

Jamais copié : le nom de l'opérateur des relevés de recette.
"""

from __future__ import annotations

import argparse
import sys

from ingestion.x3 import Cible, TableX3, charger

PREPARATION = Cible(
    source="usine", base="Preparation_prod", schema_source="dbo", schema_raw="raw_preparation"
)

_COLONNES_DOSEUR = (
    "id",
    "date",
    "heure",
    "qte_argile_convoyeur_c3_kg_m",  # débit du doseur sur le convoyeur C3, kg par mètre
    "etat",  # Marche, Arret
    "frequence",  # fréquence du variateur, Hz
    "stock_destination",
)
DOSEURS_ARGILE = (
    "Recette_ds1",
    "Recette_ds2",
    "Recette_ds3",
    "Recette_ds4",
    "Recette_ds5",
    "Recette_ds6",
)
DOSEURS_ADDITIFS = ("Recette_ds_charbon", "Recette_ds_cocke_brute", "Recette_ds_BIOMASSE")

TABLES = (
    *(
        TableX3(
            nom=nom,
            cle=("id",),
            montant="qte_argile_convoyeur_c3_kg_m",
            seulement=(*_COLONNES_DOSEUR, "type_argile"),
        )
        for nom in DOSEURS_ARGILE
    ),
    *(
        TableX3(
            nom=nom, cle=("id",), montant="qte_argile_convoyeur_c3_kg_m", seulement=_COLONNES_DOSEUR
        )
        for nom in DOSEURS_ADDITIFS
    ),
    TableX3(nom="consomation_additifs", cle=("id",), montant="qte_argile_preparer"),
    TableX3(nom="prod_vs1_2_c3", cle=("id",), montant="tonnage_vs1"),
)


def main(arguments: list[str] | None = None) -> int:
    parseur = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parseur.add_argument("--simulation", action="store_true", help="contrôles seulement")
    options = parseur.parse_args(arguments)

    from ingestion.rapprochement import rapprocher_tables

    charger("usine_preparation", TABLES, simulation=options.simulation, cible=PREPARATION)
    if options.simulation:
        return 0
    return 0 if rapprocher_tables(TABLES, PREPARATION) else 1


if __name__ == "__main__":
    sys.exit(main())
