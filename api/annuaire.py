"""Connexion avec les comptes existants de l'usine (annuaire gestionUsers).

Les applications de l'usine partagent un annuaire : la base gestionUsers du
serveur de l'usine (identifiant, empreinte bcrypt du mot de passe, statut,
départements et niveaux). Analytix s'en sert pour la connexion :

- le mot de passe est vérifié EN DIRECT contre l'empreinte de l'annuaire ;
  l'empreinte n'est jamais copiée, ni dans l'entrepôt, ni dans un journal ;
- seuls les responsables et la direction entrent (décision du 04/12/2026) ;
- les droits viennent des départements du compte (DEPARTEMENTS ci-dessous) ;
- le compte est gardé 5 minutes en mémoire : désactivé dans l'annuaire, il
  perd l'accès à Analytix en 5 minutes au plus.

Compte SQL : celui de la copie (USINE_…, « sa » accepté par dérogation,
décision de l'utilisateur du 04/12/2026). La connexion est ouverte en lecture
seule et seules deux requêtes SELECT sont exécutées, sur deux tables.
"""

from __future__ import annotations

import threading
import time
import unicodedata
from dataclasses import dataclass

import bcrypt

BASE = "gestionUsers"
DUREE_CACHE_S = 300

REQUETE_COMPTE = """
    SELECT TOP 1 id, username, password, status, departement, role
    FROM u303535979_gestionusers.users WITH (NOLOCK)
    WHERE LOWER(LTRIM(RTRIM(username))) = ?
"""
REQUETE_DEPARTEMENTS = """
    SELECT departement, role
    FROM dbo.departement_roles WITH (NOLOCK)
    WHERE user_id = ?
"""

# Département de l'annuaire → rôle Analytix (api/roles.py). Un département
# absent d'ici n'ouvre aucun tableau de bord.
DEPARTEMENTS: dict[str, str] = {
    "achats": "achats",
    "achat": "achats",
    "magasin": "achats",
    "magasin admin": "achats",
    "magasin usine": "achats",
    "magasin gazoil": "achats",
    "maintenance": "maintenance",
    "tpm": "maintenance",
    "maintenance tpm": "maintenance",
    "methodes": "maintenance",
    "methode": "maintenance",
    "production": "production",
    "amelioration continue": "production",
    "qualite": "production",
    "qhse": "production",
    "commercial": "commercial",
    "administration des ventes": "commercial",
    "logistique": "commercial",
    "controle de gestion": "finance",
    "comptabilite": "finance",
    "recouvrement": "finance",
    "gestion": "finance",
    "finance": "finance",
    "ressources humaines": "rh",
    "recrutement": "rh",
    "developpement des ressources humaines": "rh",
    "administratif et organisationnel": "rh",
    "direction": "direction",
    "pdg": "direction",
}
# Niveaux qui donnent accès à Analytix (responsables et direction)
NIVEAUX_RESPONSABLES = {"responsable", "responsable adjoint", "dg", "directeur"}
# Niveaux qui donnent la vue de la direction, quel que soit le département
NIVEAUX_DIRECTION = {"dg", "directeur", "res_pdg", "res_dga"}
# Responsables nommés par leur niveau (res_…) : leur domaine
NIVEAUX_DOMAINE = {"res_magasin": "achats", "res_methode": "maintenance", "res_gestion": "finance"}


def normaliser(texte: str | None) -> str:
    """« MÉTHODES » → « methodes » : minuscules, sans accents ni espaces autour."""
    sans_accents = unicodedata.normalize("NFD", texte or "").encode("ascii", "ignore").decode()
    return " ".join(sans_accents.lower().split())


def est_responsable(niveau: str) -> bool:
    return niveau in NIVEAUX_RESPONSABLES or niveau.startswith("res_")


def roles_analytix(affectations: list[tuple[str | None, str | None]]) -> frozenset[str]:
    """Rôles Analytix d'un compte, d'après ses (département, niveau).

    Seules les affectations de niveau responsable comptent : un « Utilisateur »
    du département Production n'ouvre pas les tableaux de bord de la production.
    """
    roles: set[str] = set()
    for departement, niveau in affectations:
        niveau_n = normaliser(niveau)
        if not est_responsable(niveau_n):
            continue
        if niveau_n in NIVEAUX_DIRECTION:
            roles.add("direction")
        if niveau_n in NIVEAUX_DOMAINE:
            roles.add(NIVEAUX_DOMAINE[niveau_n])
        role = DEPARTEMENTS.get(normaliser(departement))
        if role:
            roles.add(role)
    return frozenset(roles)


def role_principal(roles: frozenset[str]) -> str:
    """Rôle affiché et journalisé : la direction d’abord, sinon le premier (ordre alphabétique)."""
    return "direction" if "direction" in roles else sorted(roles)[0]


def mot_de_passe_bcrypt_correct(empreinte: str | None, mot_de_passe: str) -> bool:
    """Empreinte Laravel ($2y$) vérifiée par bcrypt ($2b$, même algorithme)."""
    if not empreinte or not empreinte.startswith(("$2y$", "$2b$", "$2a$")):
        return False
    try:
        return bcrypt.checkpw(mot_de_passe.encode(), ("$2b$" + empreinte[4:]).encode())
    except ValueError:
        return False


# Empreinte d'un mot de passe quelconque : vérifiée quand le compte est inconnu,
# pour que la réponse prenne le même temps
_EMPREINTE_LEURRE = bcrypt.hashpw(
    b"aucun-compte-ne-porte-ce-mot-de-passe", bcrypt.gensalt(10)
).decode()


@dataclass(frozen=True)
class CompteAnnuaire:
    identifiant: str
    empreinte: str | None
    actif: bool
    roles: frozenset[str]


class Annuaire:
    """Lecture de l'annuaire gestionUsers ; ``lire_compte`` est remplacé dans les tests."""

    def __init__(self) -> None:
        self._cache: dict[str, tuple[float, CompteAnnuaire | None]] = {}
        self._verrou = threading.Lock()

    def lire_compte(self, identifiant: str) -> CompteAnnuaire | None:
        from ingestion.config import parametres, sources
        from ingestion.sqlserver import connecter

        with connecter(sources()["usine"], parametres(), database=BASE) as connexion:
            curseur = connexion.cursor()
            curseur.execute(REQUETE_COMPTE, identifiant)
            ligne = curseur.fetchone()
            if ligne is None:
                return None
            id_, username, empreinte, statut, departement, niveau = ligne
            curseur.execute(REQUETE_DEPARTEMENTS, id_)
            affectations = [(departement, niveau), *((d, n) for d, n in curseur.fetchall())]
        return CompteAnnuaire(
            normaliser(username), empreinte, bool(statut), roles_analytix(affectations)
        )

    def compte(self, identifiant: str, *, frais: bool = False) -> CompteAnnuaire | None:
        """Le compte, gardé DUREE_CACHE_S secondes (``frais`` : relu, pour la connexion)."""
        cle = normaliser(identifiant)
        with self._verrou:
            garde = self._cache.get(cle)
        if garde and not frais and time.monotonic() - garde[0] < DUREE_CACHE_S:
            return garde[1]
        compte = self.lire_compte(cle)
        with self._verrou:
            self._cache[cle] = (time.monotonic(), compte)
        return compte

    def verifier(self, identifiant: str, mot_de_passe: str) -> CompteAnnuaire | None:
        """Le compte, si le mot de passe est le bon, le compte actif et responsable ou direction."""
        compte = self.compte(identifiant, frais=True)
        if compte is None:
            mot_de_passe_bcrypt_correct(_EMPREINTE_LEURRE, mot_de_passe)
            return None
        if not mot_de_passe_bcrypt_correct(compte.empreinte, mot_de_passe):
            return None
        if not compte.actif or not compte.roles:
            return None
        return compte
