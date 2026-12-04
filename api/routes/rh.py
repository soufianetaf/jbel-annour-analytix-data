"""RH agrégée : effectifs et présence (docs/indicateurs/rh.md). Aucune donnée individuelle."""

from __future__ import annotations

from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from api.base import Entrepot
from api.routes.commun import Periode, periode
from api.securite import Utilisateur, entrepot_lecteur, exiger_domaine

routeur = APIRouter(prefix="/rh", tags=["rh"])
Lecteur = Annotated[Utilisateur, Depends(exiger_domaine("rh"))]


class EffectifService(BaseModel):
    service: str
    effectif_rh: int | None
    embauches_12_mois: int | None
    effectif_pointeuse: int | None


class PresenceJour(BaseModel):
    jour: date
    personnes_presentes: int
    effectif_pointeuse: int | None
    taux_presence: float | None
    heures_moyennes_site: float | None


@routeur.get("/effectifs", response_model=list[EffectifService], summary="Effectif par service")
def effectifs(_: Lecteur, entrepot: Annotated[Entrepot, Depends(entrepot_lecteur)]) -> list[dict]:
    return entrepot.lire(
        """
        SELECT service, effectif_rh, embauches_12_mois, effectif_pointeuse
        FROM marts.fct_effectifs_service
        ORDER BY coalesce(effectif_rh, 0) + coalesce(effectif_pointeuse, 0) DESC
        """
    )


@routeur.get(
    "/presence", response_model=list[PresenceJour], summary="Présence sur le site par jour"
)
def presence(
    _: Lecteur,
    entrepot: Annotated[Entrepot, Depends(entrepot_lecteur)],
    p: Annotated[Periode, Depends(periode)],
) -> list[dict]:
    return entrepot.lire(
        """
        SELECT jour, personnes_presentes, effectif_pointeuse, taux_presence, heures_moyennes_site
        FROM marts.agg_presence_jour
        WHERE jour BETWEEN %(debut)s AND %(fin)s
        ORDER BY jour
        """,
        {"debut": p.debut, "fin": p.fin},
    )


# ─── Pointage complet (Sage X3 JBELRH, agrégats, accord du 27/11/2026) ─────────


class PointageJour(BaseModel):
    jour: date
    jour_ouvre: bool
    personnes_pointees: int
    jours_attendus: int
    presents: int
    repos: int
    conges: int
    maladie: int
    absences_injustifiees: int
    absences_justifiees: int
    non_classes: int
    taux_presence: float | None
    taux_absenteisme: float | None
    heures_par_presence: float | None


class PointageServiceMois(BaseModel):
    service: str
    mois: date
    effectif_pointe: int | None
    jours_attendus: int
    jours_presents: int
    jours_conges: int
    jours_maladie: int
    jours_absences_injustifiees: int
    jours_absences_justifiees: int
    taux_presence: float | None
    taux_absenteisme: float | None
    heures_travaillees: float | None
    heures_par_presence: float | None


@routeur.get(
    "/pointage-jour",
    response_model=list[PointageJour],
    summary="Présence, absences et heures du site par jour (pointage Sage X3)",
)
def pointage_jour(
    _: Lecteur,
    entrepot: Annotated[Entrepot, Depends(entrepot_lecteur)],
    p: Annotated[Periode, Depends(periode)],
) -> list[dict]:
    return entrepot.lire(
        """
        SELECT jour, jour_ouvre, personnes_pointees, jours_attendus, presents, repos, conges,
               maladie, absences_injustifiees, absences_justifiees, non_classes,
               taux_presence, taux_absenteisme, heures_par_presence
        FROM marts.agg_pointage_jour
        WHERE jour BETWEEN %(debut)s AND %(fin)s
        ORDER BY jour
        """,
        {"debut": p.debut, "fin": p.fin},
    )


@routeur.get(
    "/pointage-services",
    response_model=list[PointageServiceMois],
    summary="Présence, absentéisme et heures par service et par mois (pointage Sage X3)",
)
def pointage_services(
    _: Lecteur,
    entrepot: Annotated[Entrepot, Depends(entrepot_lecteur)],
    p: Annotated[Periode, Depends(periode)],
) -> list[dict]:
    return entrepot.lire(
        """
        SELECT service, mois, effectif_pointe, jours_attendus, jours_presents, jours_conges,
               jours_maladie, jours_absences_injustifiees, jours_absences_justifiees,
               taux_presence, taux_absenteisme, heures_travaillees, heures_par_presence
        FROM marts.agg_pointage_service_mois
        WHERE mois BETWEEN date_trunc('month', %(debut)s::date) AND %(fin)s
        ORDER BY mois, jours_attendus DESC
        """,
        {"debut": p.debut, "fin": p.fin},
    )
