"""Maintenance : préventif et interventions par zone, interventions les plus longues.

Définitions : docs/indicateurs/maintenance.md.
"""

from __future__ import annotations

from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel

from api.base import Entrepot
from api.routes.commun import Periode, periode
from api.securite import Utilisateur, entrepot_lecteur, exiger_domaine

routeur = APIRouter(prefix="/maintenance", tags=["maintenance"])
Lecteur = Annotated[Utilisateur, Depends(exiger_domaine("maintenance"))]
Base = Annotated[Entrepot, Depends(entrepot_lecteur)]


class ZoneJour(BaseModel):
    zone: str
    jour: date
    tournees_faites: int
    points_controle: int
    points_non_conformes: int
    taux_realisation: float | None
    taux_conformite: float | None
    interventions: int
    minutes_intervention: int
    minutes_arret: int


class Intervention(BaseModel):
    jour: date
    zone: str | None
    equipement: str | None
    etat_machine: str | None
    type_panne: str | None
    type_intervention: str | None
    duree_minutes: int | None
    minutes_arret: int | None
    pieces: int


@routeur.get(
    "/zones",
    response_model=list[ZoneJour],
    summary="Préventif et interventions par zone et par jour",
)
def zones(
    _: Lecteur,
    entrepot: Base,
    p: Annotated[Periode, Depends(periode)],
    zone: Annotated[str | None, Query(description="Seulement cette zone (four, séchoir…)")] = None,
):
    return entrepot.lire(
        """
        SELECT zone, jour, tournees_faites, points_controle, points_non_conformes,
               taux_realisation, taux_conformite, interventions, minutes_intervention, minutes_arret
        FROM marts.agg_maintenance_zone_jour
        WHERE jour BETWEEN %(debut)s AND %(fin)s
          AND (%(zone)s::text IS NULL OR zone = %(zone)s)
        ORDER BY jour, zone
        """,
        {"debut": p.debut, "fin": p.fin, "zone": zone},
    )


@routeur.get(
    "/interventions",
    response_model=list[Intervention],
    summary="Interventions sur panne, les plus longues machine à l'arrêt d'abord",
)
def interventions(
    _: Lecteur,
    entrepot: Base,
    p: Annotated[Periode, Depends(periode)],
    zone: Annotated[str | None, Query()] = None,
    limite: Annotated[int, Query(ge=1, le=500)] = 100,
):
    return entrepot.lire(
        """
        SELECT jour, zone, equipement, etat_machine, type_panne, type_intervention,
               duree_minutes, minutes_arret, pieces
        FROM marts.fct_interventions_maintenance
        WHERE jour BETWEEN %(debut)s AND %(fin)s
          AND (%(zone)s::text IS NULL OR zone = %(zone)s)
        ORDER BY minutes_arret DESC NULLS LAST, duree_minutes DESC NULLS LAST
        LIMIT %(limite)s
        """,
        {"debut": p.debut, "fin": p.fin, "zone": zone, "limite": limite},
    )


class FiabiliteMois(BaseModel):
    zone: str
    mois: date
    pannes: int
    minutes_arret: int
    heures_marche: float | None
    mttr_minutes: float | None
    mtbf_heures: float | None


@routeur.get(
    "/fiabilite",
    response_model=list[FiabiliteMois],
    summary="Pannes, MTTR et MTBF par zone et par mois",
)
def fiabilite(_: Lecteur, entrepot: Base, p: Annotated[Periode, Depends(periode)]):
    return entrepot.lire(
        """
        SELECT zone, mois, pannes, minutes_arret, heures_marche, mttr_minutes, mtbf_heures
        FROM marts.agg_fiabilite_zone_mois
        WHERE mois BETWEEN date_trunc('month', %(debut)s::date) AND %(fin)s
        ORDER BY mois, zone
        """,
        {"debut": p.debut, "fin": p.fin},
    )


class ArretsEquipement(BaseModel):
    equipement: str | None
    zone: str | None
    interventions: int
    pannes: int
    minutes_arret: int
    minutes_intervention: int


class ArretsTypePanne(BaseModel):
    type_panne: str | None
    interventions: int
    minutes_arret: int
    part_arret: float | None


@routeur.get(
    "/equipements",
    response_model=list[ArretsEquipement],
    summary="Équipements les plus arrêtés : interventions et minutes d'arrêt",
)
def equipements(
    _: Lecteur,
    entrepot: Base,
    p: Annotated[Periode, Depends(periode)],
    zone: Annotated[str | None, Query()] = None,
    limite: Annotated[int, Query(ge=1, le=200)] = 20,
):
    # L'équipement est saisi en texte libre : « Broyeur 2 » et « Broyeur N2 »
    # restent deux lignes (docs/indicateurs/maintenance.md)
    return entrepot.lire(
        """
        SELECT equipement, zone,
               count(*)                                         AS interventions,
               count(*) FILTER (WHERE etat_machine = 'arrêt')   AS pannes,
               coalesce(sum(minutes_arret), 0)                  AS minutes_arret,
               coalesce(sum(duree_minutes), 0)                  AS minutes_intervention
        FROM marts.fct_interventions_maintenance
        WHERE jour BETWEEN %(debut)s AND %(fin)s
          AND (%(zone)s::text IS NULL OR zone = %(zone)s)
        GROUP BY equipement, zone
        ORDER BY minutes_arret DESC, interventions DESC
        LIMIT %(limite)s
        """,
        {"debut": p.debut, "fin": p.fin, "zone": zone, "limite": limite},
    )


@routeur.get(
    "/types-panne",
    response_model=list[ArretsTypePanne],
    summary="Minutes d'arrêt par type de panne (mécanique, électrique…)",
)
def types_panne(
    _: Lecteur,
    entrepot: Base,
    p: Annotated[Periode, Depends(periode)],
    zone: Annotated[str | None, Query()] = None,
):
    return entrepot.lire(
        """
        SELECT type_panne,
               count(*)                                         AS interventions,
               coalesce(sum(minutes_arret), 0)                  AS minutes_arret,
               coalesce(sum(minutes_arret), 0)::numeric
                   / nullif(sum(sum(minutes_arret)) OVER (), 0) AS part_arret
        FROM marts.fct_interventions_maintenance
        WHERE jour BETWEEN %(debut)s AND %(fin)s
          AND (%(zone)s::text IS NULL OR zone = %(zone)s)
        GROUP BY type_panne
        ORDER BY minutes_arret DESC
        """,
        {"debut": p.debut, "fin": p.fin, "zone": zone},
    )


# ─── Maintenance prédictive (docs/indicateurs/maintenance_predictive.md) ──────────


class EquipementSeuils(BaseModel):
    zone: str
    equipement: str
    mesures: int
    part_hors_seuil: float | None
    part_hors_seuil_30j: float | None
    derniere_mesure: date | None
    derniere_valeur: float | None
    seuil_bas: float | None
    seuil_haut: float | None
    unite: str | None
    diagnostic: str


@routeur.get(
    "/seuils",
    response_model=list[EquipementSeuils],
    summary="Équipements mesurés : part hors seuils et diagnostic (dérive, seuil à revoir)",
)
def seuils(
    _: Annotated[Utilisateur, Depends(exiger_domaine("maintenance"))],
    entrepot: Annotated[Entrepot, Depends(entrepot_lecteur)],
    zone: Annotated[str | None, Query()] = None,
) -> list[dict]:
    return entrepot.lire(
        """
        SELECT zone, equipement, mesures, part_hors_seuil, part_hors_seuil_30j, derniere_mesure,
               derniere_valeur, seuil_bas, seuil_haut, unite, diagnostic
        FROM marts.agg_equipements_seuils
        WHERE (%(zone)s::text IS NULL OR zone = %(zone)s)
        ORDER BY CASE diagnostic WHEN 'dérive à surveiller' THEN 0
                                 WHEN 'seuil à revoir' THEN 1 ELSE 2 END,
                 part_hors_seuil_30j DESC NULLS LAST
        """,
        {"zone": zone},
    )


class Etagere(BaseModel):
    numero_etagere: int
    controles: int
    controles_avec_defaut: int
    dernier_controle: date | None
    defauts_structure_dernier: int | None
    plateaux_defectueux_dernier: int | None
    etat: str


@routeur.get(
    "/etageres",
    response_model=list[Etagere],
    summary="État de chaque étagère d'après ses contrôles (à réparer d'abord)",
)
def etageres(
    _: Annotated[Utilisateur, Depends(exiger_domaine("maintenance"))],
    entrepot: Annotated[Entrepot, Depends(entrepot_lecteur)],
) -> list[dict]:
    return entrepot.lire(
        """
        SELECT numero_etagere, controles, controles_avec_defaut, dernier_controle,
               defauts_structure_dernier, plateaux_defectueux_dernier, etat
        FROM marts.agg_etageres
        ORDER BY CASE etat WHEN 'à réparer' THEN 0 WHEN 'à surveiller' THEN 1 ELSE 2 END,
                 plateaux_defectueux_dernier DESC, numero_etagere
        """
    )


class TravailMethodes(BaseModel):
    zone: str | None
    equipement: str | None
    numero_ot: str | None
    statut: str | None
    priorite: str | None
    duree_prevue_h: float | None
    date_creation: date | None
    age_jours: int | None


@routeur.get(
    "/travaux-methodes",
    response_model=list[TravailMethodes],
    summary="Travaux ouverts du carnet des Méthodes (critiques et plus anciens d'abord)",
)
def travaux_methodes(
    _: Annotated[Utilisateur, Depends(exiger_domaine("maintenance"))],
    entrepot: Annotated[Entrepot, Depends(entrepot_lecteur)],
    zone: Annotated[str | None, Query()] = None,
) -> list[dict]:
    return entrepot.lire(
        """
        SELECT zone, equipement, numero_ot, statut, priorite, duree_prevue_h, date_creation,
               age_jours
        FROM marts.fct_travaux_methodes
        WHERE est_ouvert AND (%(zone)s::text IS NULL OR zone = %(zone)s)
        ORDER BY CASE priorite WHEN 'critique' THEN 0 ELSE 1 END, age_jours DESC NULLS LAST
        """,
        {"zone": zone},
    )
