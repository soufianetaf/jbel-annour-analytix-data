"""Connexion : identifiant et mot de passe contre un jeton ; qui suis-je."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import BaseModel

from api.annuaire import Annuaire
from api.base import Entrepot
from api.config import ParametresApi
from api.limites import LimiteurTentatives
from api.roles import DOMAINES
from api.securite import (
    Utilisateur,
    annuaire_api,
    authentifier,
    creer_jeton,
    entrepot_api,
    parametres_api,
    utilisateur_courant,
)

routeur = APIRouter(prefix="/auth", tags=["connexion"])


class Jeton(BaseModel):
    access_token: str
    token_type: str = "bearer"


class Moi(BaseModel):
    identifiant: str
    role: str
    domaines: list[str]


@routeur.post(
    "/jeton",
    response_model=Jeton,
    summary="Se connecter",
    responses={429: {"description": "Trop de tentatives échouées : réessayer plus tard"}},
)
def jeton(
    request: Request,
    formulaire: Annotated[OAuth2PasswordRequestForm, Depends()],
    entrepot: Annotated[Entrepot, Depends(entrepot_api)],
    parametres: Annotated[ParametresApi, Depends(parametres_api)],
    annuaire: Annotated[Annuaire | None, Depends(annuaire_api)],
) -> Jeton:
    limiteur: LimiteurTentatives = request.app.state.limiteur
    identifiant = formulaire.username.strip().lower()
    adresse = request.client.host if request.client else "inconnue"

    # Trop d'échecs récents : refusé AVANT de vérifier le mot de passe
    attente = limiteur.attente(identifiant, adresse)
    if attente:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Trop de tentatives de connexion échouées : réessayer plus tard",
            headers={"Retry-After": str(attente)},
        )

    try:
        utilisateur = authentifier(entrepot, identifiant, formulaire.password, annuaire, parametres)
    except Exception as erreur:  # noqa: BLE001 - annuaire (serveur de l'usine) injoignable
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Connexion impossible pour le moment : réessayer dans un instant",
        ) from erreur
    if utilisateur is None:
        limiteur.echec(identifiant, adresse)
        # Même réponse que l'identifiant soit inconnu ou le mot de passe faux
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Identifiant ou mot de passe incorrect",
            headers={"WWW-Authenticate": "Bearer"},
        )
    limiteur.reussite(identifiant)
    return Jeton(access_token=creer_jeton(utilisateur, parametres))


@routeur.get("/moi", response_model=Moi, summary="Mon compte et les domaines auxquels j'ai droit")
def moi(utilisateur: Annotated[Utilisateur, Depends(utilisateur_courant)]) -> Moi:
    domaines = sorted(d for d in DOMAINES if utilisateur.peut_lire(d))
    return Moi(identifiant=utilisateur.identifiant, role=utilisateur.role, domaines=domaines)
