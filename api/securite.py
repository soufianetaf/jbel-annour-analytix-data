"""Connexion des utilisateurs et contrôle d'accès, côté serveur.

- Mot de passe : jamais stocké, seulement son empreinte Argon2 (api.utilisateurs).
- Jeton : JWT signé par API_SECRET_KEY, valable API_DUREE_JETON_MINUTES.
- À CHAQUE requête, le compte est relu dans l'entrepôt : un compte désactivé
  ou changé de rôle perd ses droits tout de suite, sans attendre la fin du jeton.
- Chaque route déclare son domaine (exiger_domaine) ; api/roles.py dit qui y a droit.

Deux sortes de comptes :
- les comptes locaux (api.utilisateurs : administrateur, représentants…),
  prioritaires ;
- les comptes de l'annuaire de l'usine (gestionUsers, api/annuaire.py) :
  mot de passe vérifié en direct, droits tirés des départements du compte.
Le jeton dit d'où vient le compte (« src ») : chaque requête le relit au bon endroit.
"""

from __future__ import annotations

import hmac
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Annotated

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordBearer

from api.annuaire import Annuaire, role_principal
from api.base import Entrepot
from api.config import ParametresApi
from api.roles import peut_lire

ALGORITHME = "HS256"
# Émetteur et destinataire du jeton, vérifiés à chaque requête : un jeton
# signé pour une autre application (même clé par erreur) est refusé
EMETTEUR = "jbel-annour-analytix"
DESTINATAIRE = "analytix-api"
# Périmètre transmis à PostgreSQL (sécurité par ligne) : « * » = tout voir
TOUT_LE_PERIMETRE = "*"
_hacheur = PasswordHasher()
# Empreinte d'un mot de passe quelconque : vérifiée quand l'identifiant est
# inconnu, pour que la réponse prenne le même temps (on ne devine pas les comptes)
_EMPREINTE_LEURRE = _hacheur.hash("aucun-compte-ne-porte-ce-mot-de-passe")

schema_oauth2 = OAuth2PasswordBearer(tokenUrl="/v1/auth/jeton")

REQUETE_COMPTE = """
    SELECT identifiant, empreinte_mot_de_passe, role, representant, actif
    FROM api.utilisateurs
    WHERE identifiant = %(identifiant)s
"""


@dataclass(frozen=True)
class Utilisateur:
    identifiant: str
    role: str
    representant: str | None = None
    # Comptes de l'annuaire : tous leurs rôles (un responsable de plusieurs départements)
    roles: frozenset[str] = frozenset()
    # « local » (api.utilisateurs), « annuaire » (gestionUsers) ou « test » (.env, dev seulement)
    source: str = "local"

    @property
    def roles_effectifs(self) -> frozenset[str]:
        return self.roles or frozenset({self.role})

    def peut_lire(self, domaine: str) -> bool:
        return any(peut_lire(role, domaine) for role in self.roles_effectifs)


def _depuis_annuaire(compte) -> Utilisateur:
    return Utilisateur(
        compte.identifiant, role_principal(compte.roles), None, compte.roles, "annuaire"
    )


def empreinte(mot_de_passe: str) -> str:
    return _hacheur.hash(mot_de_passe)


def mot_de_passe_correct(empreinte_stockee: str, mot_de_passe: str) -> bool:
    try:
        return _hacheur.verify(empreinte_stockee, mot_de_passe)
    except (VerificationError, InvalidHashError):
        return False


def _utilisateur_test(parametres: ParametresApi) -> Utilisateur:
    return Utilisateur(parametres.compte_test or "", parametres.api_compte_test_role, source="test")


def authentifier(
    entrepot: Entrepot,
    identifiant: str,
    mot_de_passe: str,
    annuaire: Annuaire | None = None,
    parametres: ParametresApi | None = None,
) -> Utilisateur | None:
    """Le compte, si l'identifiant existe, est actif et le mot de passe est le bon.

    Compte de test (.env, dev seulement) d'abord ; puis compte local ; sinon,
    l'annuaire de l'usine (s'il est branché).
    """
    if parametres is not None and parametres.compte_test == identifiant.strip().lower():
        attendu = parametres.api_compte_test_mot_de_passe
        correct = attendu is not None and hmac.compare_digest(
            attendu.get_secret_value().encode(), mot_de_passe.encode()
        )
        return _utilisateur_test(parametres) if correct else None
    lignes = entrepot.lire(REQUETE_COMPTE, {"identifiant": identifiant.strip().lower()})
    if not lignes:
        if annuaire is not None:
            compte = annuaire.verifier(identifiant, mot_de_passe)
            return _depuis_annuaire(compte) if compte else None
        mot_de_passe_correct(_EMPREINTE_LEURRE, mot_de_passe)
        return None
    compte = lignes[0]
    if not mot_de_passe_correct(compte["empreinte_mot_de_passe"], mot_de_passe):
        return None
    if not compte["actif"]:
        return None
    return Utilisateur(compte["identifiant"], compte["role"], compte["representant"])


def creer_jeton(utilisateur: Utilisateur, parametres: ParametresApi) -> str:
    maintenant = datetime.now(UTC)
    contenu = {
        "sub": utilisateur.identifiant,
        "src": utilisateur.source,
        "iss": EMETTEUR,
        "aud": DESTINATAIRE,
        "iat": maintenant,
        "exp": maintenant + timedelta(minutes=parametres.api_duree_jeton_minutes),
    }
    return jwt.encode(contenu, parametres.api_secret_key.get_secret_value(), ALGORITHME)


# ─── Dépendances FastAPI ─────────────────────────────────────────────


def parametres_api(request: Request) -> ParametresApi:
    return request.app.state.parametres


def entrepot_api(request: Request) -> Entrepot:
    return request.app.state.entrepot


def annuaire_api(request: Request) -> Annuaire | None:
    return getattr(request.app.state, "annuaire", None)


_REFUS = HTTPException(
    status_code=status.HTTP_401_UNAUTHORIZED,
    detail="Connexion requise ou expirée",
    headers={"WWW-Authenticate": "Bearer"},
)


def utilisateur_courant(
    request: Request,
    jeton: Annotated[str, Depends(schema_oauth2)],
    parametres: Annotated[ParametresApi, Depends(parametres_api)],
    entrepot: Annotated[Entrepot, Depends(entrepot_api)],
    annuaire: Annotated[Annuaire | None, Depends(annuaire_api)],
) -> Utilisateur:
    try:
        contenu = jwt.decode(
            jeton,
            parametres.api_secret_key.get_secret_value(),
            algorithms=[ALGORITHME],
            issuer=EMETTEUR,
            audience=DESTINATAIRE,
            options={"require": ["sub", "exp", "iat", "iss", "aud"]},
        )
    except jwt.PyJWTError as erreur:
        raise _REFUS from erreur
    if contenu.get("src") == "test":
        # Compte de test : valable tant qu'il reste défini dans .env (et jamais en production)
        if parametres.compte_test is None or contenu["sub"] != parametres.compte_test:
            raise _REFUS
        utilisateur = _utilisateur_test(parametres)
        request.state.utilisateur = utilisateur
        return utilisateur
    if contenu.get("src") == "annuaire":
        # Compte de l'annuaire : relu (5 minutes de cache) ; désactivé ou plus responsable, refusé
        if annuaire is None:
            raise _REFUS
        try:
            compte = annuaire.compte(contenu["sub"])
        except Exception as erreur:  # noqa: BLE001 - serveur de l'usine injoignable
            raise _REFUS from erreur
        if compte is None or not compte.actif or not compte.roles:
            raise _REFUS
        utilisateur = _depuis_annuaire(compte)
        request.state.utilisateur = utilisateur
        return utilisateur
    # Le compte est relu : désactivé ou supprimé, il perd ses droits tout de suite
    lignes = entrepot.lire(REQUETE_COMPTE, {"identifiant": contenu["sub"]})
    if not lignes or not lignes[0]["actif"]:
        raise _REFUS
    compte = lignes[0]
    utilisateur = Utilisateur(compte["identifiant"], compte["role"], compte["representant"])
    request.state.utilisateur = utilisateur  # pour le journal des accès
    return utilisateur


def exiger_domaine(domaine: str):
    """Dépendance : l'utilisateur doit avoir droit au domaine (api/roles.py), sinon 403."""

    def verifier(
        utilisateur: Annotated[Utilisateur, Depends(utilisateur_courant)],
    ) -> Utilisateur:
        if not utilisateur.peut_lire(domaine):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Le rôle « {utilisateur.role} » n'a pas accès au domaine « {domaine} »",
            )
        return utilisateur

    verifier.domaine = domaine  # lu par les tests : chaque route déclare son domaine
    return verifier


# ─── Périmètre de données, transmis à PostgreSQL ─────────────────────


def perimetre(utilisateur: Utilisateur) -> str:
    """Ce que PostgreSQL laisse voir à cet utilisateur dans les tables protégées.

    « * » pour les rôles qui voient tout ; le code Sage X3 du représentant pour
    un représentant ; vide (rien) pour un représentant sans code.
    """
    if utilisateur.role != "representant":
        return TOUT_LE_PERIMETRE
    return utilisateur.representant or ""


class EntrepotPerimetre:
    """L'entrepôt, lu avec le périmètre de l'utilisateur connecté."""

    def __init__(self, entrepot: Entrepot, perimetre: str) -> None:
        self._entrepot = entrepot
        self.perimetre = perimetre

    def lire(self, sql: str, parametres: dict | None = None) -> list[dict]:
        return self._entrepot.lire(sql, parametres, perimetre=self.perimetre)


def entrepot_lecteur(
    utilisateur: Annotated[Utilisateur, Depends(utilisateur_courant)],
    entrepot: Annotated[Entrepot, Depends(entrepot_api)],
) -> EntrepotPerimetre:
    """Dépendance des routes de données : l'entrepôt, avec le périmètre de l'utilisateur."""
    return EntrepotPerimetre(entrepot, perimetre(utilisateur))
