"""Achats et stock : factures fournisseurs, meilleurs fournisseurs, stock valorisé.

Définitions : docs/indicateurs/achats_circuit.md, stock_valorise.md.
"""

from __future__ import annotations

from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel

from api.base import Entrepot
from api.routes.commun import Periode, periode
from api.securite import Utilisateur, entrepot_lecteur, exiger_domaine

routeur = APIRouter(tags=["achats et stock"])
Lecteur = Annotated[Utilisateur, Depends(exiger_domaine("achats"))]
Base = Annotated[Entrepot, Depends(entrepot_lecteur)]


class AchatsMois(BaseModel):
    mois: date
    montant_ht_mad: float
    factures: int
    fournisseurs: int


class AchatsFournisseur(BaseModel):
    code_fournisseur: str | None
    nom_fournisseur: str | None
    montant_ht_mad: float


class StockSite(BaseModel):
    site: str | None
    articles: int
    valeur_stock: float
    articles_dormants: int
    valeur_dormante: float


class StockArticle(BaseModel):
    code_article: str | None
    site: str | None
    stock_physique: float | None
    cmup: float | None
    valeur_stock: float | None
    est_dormant: bool | None


@routeur.get("/achats/mois", response_model=list[AchatsMois], summary="Achats facturés par mois")
def achats_mois(_: Lecteur, entrepot: Base, p: Annotated[Periode, Depends(periode)]):
    return entrepot.lire(
        """
        SELECT date_trunc('month', date_comptable)::date AS mois,
               sum(montant_ht_mad_signe)                 AS montant_ht_mad,
               count(DISTINCT numero_facture)            AS factures,
               count(DISTINCT code_fournisseur)          AS fournisseurs
        FROM marts.fct_achats_factures
        WHERE date_comptable BETWEEN %(debut)s AND %(fin)s
        GROUP BY 1
        ORDER BY 1
        """,
        {"debut": p.debut, "fin": p.fin},
    )


@routeur.get(
    "/achats/fournisseurs",
    response_model=list[AchatsFournisseur],
    summary="Meilleurs fournisseurs par montant facturé",
)
def fournisseurs(
    _: Lecteur,
    entrepot: Base,
    p: Annotated[Periode, Depends(periode)],
    limite: Annotated[int, Query(ge=1, le=200)] = 20,
):
    return entrepot.lire(
        """
        SELECT a.code_fournisseur, f.nom_fournisseur, sum(a.montant_ht_mad_signe) AS montant_ht_mad
        FROM marts.fct_achats_factures AS a
        LEFT JOIN marts.dim_fournisseur AS f ON f.cle_fournisseur = a.cle_fournisseur
        WHERE a.date_comptable BETWEEN %(debut)s AND %(fin)s
        GROUP BY a.code_fournisseur, f.nom_fournisseur
        ORDER BY montant_ht_mad DESC
        LIMIT %(limite)s
        """,
        {"debut": p.debut, "fin": p.fin, "limite": limite},
    )


@routeur.get("/stock/sites", response_model=list[StockSite], summary="Stock valorisé par site")
def stock_sites(_: Lecteur, entrepot: Base):
    return entrepot.lire(
        """
        SELECT site,
               count(*)                                         AS articles,
               coalesce(sum(valeur_stock), 0)                   AS valeur_stock,
               count(*) FILTER (WHERE est_dormant)              AS articles_dormants,
               coalesce(sum(valeur_stock) FILTER (WHERE est_dormant), 0) AS valeur_dormante
        FROM marts.fct_stock_article
        GROUP BY site
        ORDER BY valeur_stock DESC
        """
    )


@routeur.get(
    "/stock/articles",
    response_model=list[StockArticle],
    summary="Articles au plus fort stock valorisé",
)
def stock_articles(
    _: Lecteur,
    entrepot: Base,
    site: Annotated[str | None, Query(description="Seulement ce site")] = None,
    limite: Annotated[int, Query(ge=1, le=500)] = 50,
):
    return entrepot.lire(
        """
        SELECT code_article, site, stock_physique, cmup, valeur_stock, est_dormant
        FROM marts.fct_stock_article
        WHERE (%(site)s::text IS NULL OR site = %(site)s)
        ORDER BY valeur_stock DESC NULLS LAST
        LIMIT %(limite)s
        """,
        {"site": site, "limite": limite},
    )


class EquilibreMois(BaseModel):
    mois: date
    tonnes_cuites: float | None
    production_declaree: float | None
    livraisons: float | None
    tonnes_vendues: float | None
    stock_fin_mois: float | None


@routeur.get(
    "/stock/equilibre-briques",
    response_model=list[EquilibreMois],
    summary="Briques produites, stockées et vendues, en tonnes, par mois",
)
def equilibre_briques(_: Lecteur, entrepot: Base, p: Annotated[Periode, Depends(periode)]):
    return entrepot.lire(
        """
        SELECT mois, tonnes_cuites, production_declaree, livraisons, tonnes_vendues, stock_fin_mois
        FROM marts.agg_equilibre_briques_mois
        WHERE mois BETWEEN date_trunc('month', %(debut)s::date) AND %(fin)s
        ORDER BY mois
        """,
        {"debut": p.debut, "fin": p.fin},
    )


# ─── Prix, factures, validations (applications de l'usine, docs/indicateurs/achats_controle.md)


class FactureDeposee(BaseModel):
    mois: date
    numero_commande: str | None
    nom_fournisseur: str
    numero_facture_fournisseur: str | None
    date_facture: date | None
    date_depot: date | None
    jours_avant_depot: int | None
    montant_ttc_commande: float | None
    montant_ttc_facture: float | None
    ecart_ttc: float | None
    ecart_pct: float | None
    statut_ecart: str


@routeur.get(
    "/achats/factures-deposees",
    response_model=list[FactureDeposee],
    summary="Factures déposées comparées à leur bon de commande (plus gros écarts d'abord)",
)
def factures_deposees(
    _: Lecteur,
    entrepot: Base,
    p: Annotated[Periode, Depends(periode)],
    limite: Annotated[int, Query(ge=1, le=2000)] = 2000,
):
    return entrepot.lire(
        """
        SELECT mois, numero_commande, nom_fournisseur, numero_facture_fournisseur, date_facture,
               date_depot, jours_avant_depot, montant_ttc_commande, montant_ttc_facture,
               ecart_ttc, ecart_pct, statut_ecart
        FROM marts.fct_factures_deposees
        WHERE mois BETWEEN date_trunc('month', %(debut)s::date) AND %(fin)s
        ORDER BY abs(coalesce(ecart_ttc, 0)) DESC
        LIMIT %(limite)s
        """,
        {"debut": p.debut, "fin": p.fin, "limite": limite},
    )


class DemandesPrix(BaseModel):
    mois: date
    nom_fournisseur: str
    envoyees: int
    repondues: int
    en_attente_envoi: int
    taux_reponse: float | None


@routeur.get(
    "/achats/demandes-prix",
    response_model=list[DemandesPrix],
    summary="Demandes de prix envoyées aux fournisseurs et réponses reçues, par mois",
)
def demandes_prix(_: Lecteur, entrepot: Base, p: Annotated[Periode, Depends(periode)]):
    return entrepot.lire(
        """
        SELECT mois, nom_fournisseur, envoyees, repondues, en_attente_envoi, taux_reponse
        FROM marts.agg_demandes_prix_fournisseur
        WHERE mois BETWEEN date_trunc('month', %(debut)s::date) AND %(fin)s
        ORDER BY mois, envoyees DESC
        """,
        {"debut": p.debut, "fin": p.fin},
    )


class ValidationsRole(BaseModel):
    role_valideur: str
    sollicitations: int
    traitees: int
    en_attente: int
    sans_reponse: int
    taux_reponse: float | None


@routeur.get(
    "/achats/validations-da",
    response_model=list[ValidationsRole],
    summary="Validations des demandes d'achat par valideur : traitées, en attente, sans réponse",
)
def validations_da(_: Lecteur, entrepot: Base):
    return entrepot.lire(
        """
        SELECT role_valideur, sollicitations, traitees, en_attente, sans_reponse, taux_reponse
        FROM marts.agg_validations_da_role
        ORDER BY sans_reponse DESC
        """
    )


class TransportArgile(BaseModel):
    mois: date
    carriere: str
    transporteur: str
    trajets: int
    camions: int
    tonnes: float | None
    tonnes_km: float | None
    distance_km: float | None


@routeur.get(
    "/achats/transport-argile",
    response_model=list[TransportArgile],
    summary="Transport de l'argile des carrières vers l'usine : trajets, tonnes, tonnes-km",
)
def transport_argile(_: Lecteur, entrepot: Base, p: Annotated[Periode, Depends(periode)]):
    return entrepot.lire(
        """
        SELECT mois, carriere, transporteur, trajets, camions, tonnes, tonnes_km, distance_km
        FROM marts.agg_transport_argile_mois
        WHERE mois BETWEEN date_trunc('month', %(debut)s::date) AND %(fin)s
        ORDER BY mois, tonnes DESC NULLS LAST
        """,
        {"debut": p.debut, "fin": p.fin},
    )
