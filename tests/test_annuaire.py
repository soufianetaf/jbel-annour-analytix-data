"""Connexion avec les comptes de l'annuaire de l'usine (gestionUsers) : droits et parcours complet.

Un faux annuaire remplace le serveur de l'usine : aucun accès réseau.
"""

from __future__ import annotations

import bcrypt
import pytest
from fastapi.testclient import TestClient

from api.annuaire import Annuaire, CompteAnnuaire, mot_de_passe_bcrypt_correct, roles_analytix
from api.config import ParametresApi
from api.main import creer_app

MOT_DE_PASSE = "mot-de-passe-annuaire"
CLE = "cle-de-test-" + "x" * 40


def _empreinte_laravel(mot_de_passe: str) -> str:
    """Empreinte au format de Laravel ($2y$), comme dans gestionUsers."""
    return "$2y$" + bcrypt.hashpw(mot_de_passe.encode(), bcrypt.gensalt(4)).decode()[4:]


# ─── Droits tirés des départements ───────────────────────────────────


@pytest.mark.parametrize(
    ("affectations", "attendu"),
    [
        ([("Production", "responsable")], {"production"}),
        ([("MÉTHODES", "Responsable Adjoint")], {"maintenance"}),
        ([("ACHATS", "responsable"), ("MAGASIN", "responsable")], {"achats"}),
        ([("Production", "Utilisateur"), ("Production", "demandeur")], set()),
        ([("Production", "Chef dequipe")], set()),
        ([(None, "DG")], {"direction"}),
        ([("Magasin Admin", "res_magasin")], {"achats"}),
        ([("JURIDIQUE", "responsable")], set()),
        (
            [("COMMERCIAL", "responsable"), ("CONTRÔLE DE GESTION", "responsable")],
            {"commercial", "finance"},
        ),
    ],
)
def test_roles_tires_des_departements(affectations, attendu):
    assert roles_analytix(affectations) == frozenset(attendu)


def test_empreinte_laravel_verifiee():
    empreinte = _empreinte_laravel(MOT_DE_PASSE)
    assert empreinte.startswith("$2y$")
    assert mot_de_passe_bcrypt_correct(empreinte, MOT_DE_PASSE)
    assert not mot_de_passe_bcrypt_correct(empreinte, "autre")
    assert not mot_de_passe_bcrypt_correct(None, MOT_DE_PASSE)
    assert not mot_de_passe_bcrypt_correct("pas-une-empreinte", MOT_DE_PASSE)


# ─── Parcours complet, avec un faux annuaire ─────────────────────────


class FauxAnnuaire(Annuaire):
    def __init__(self) -> None:
        super().__init__()
        empreinte = _empreinte_laravel(MOT_DE_PASSE)
        self.comptes = {
            "r.production": CompteAnnuaire(
                "r.production", empreinte, True, frozenset({"production"})
            ),
            "operateur": CompteAnnuaire("operateur", empreinte, True, frozenset()),
            "ancien": CompteAnnuaire("ancien", empreinte, False, frozenset({"production"})),
        }
        self.lectures = 0

    def lire_compte(self, identifiant: str) -> CompteAnnuaire | None:
        self.lectures += 1
        return self.comptes.get(identifiant)


class EntrepotVide:
    """Aucun compte local, aucune donnée : la connexion passe par l'annuaire."""

    def lire(self, sql, parametres=None, perimetre=""):
        return []


@pytest.fixture
def annuaire() -> FauxAnnuaire:
    return FauxAnnuaire()


@pytest.fixture
def client(annuaire) -> TestClient:
    parametres = ParametresApi(_env_file=None, api_db_password="x", api_secret_key=CLE)
    return TestClient(creer_app(parametres, EntrepotVide(), annuaire))


def _connexion(client: TestClient, identifiant: str, mot_de_passe: str = MOT_DE_PASSE):
    return client.post("/v1/auth/jeton", data={"username": identifiant, "password": mot_de_passe})


def test_un_responsable_se_connecte_avec_son_compte_usine(client):
    reponse = _connexion(client, "R.Production")
    assert reponse.status_code == 200
    entete = {"Authorization": f"Bearer {reponse.json()['access_token']}"}
    moi = client.get("/v1/auth/moi", headers=entete).json()
    assert moi["role"] == "production"
    assert "production" in moi["domaines"] and "maintenance" in moi["domaines"]
    assert "finance" not in moi["domaines"]
    # Ses pages : oui ; celles d'un autre département : non
    assert client.get("/v1/machines/jour", headers=entete).status_code == 200
    assert client.get("/v1/finance/creances", headers=entete).status_code == 403


def test_mauvais_mot_de_passe_ou_simple_utilisateur_refuses(client):
    assert _connexion(client, "r.production", "faux").status_code == 401
    assert _connexion(client, "operateur").status_code == 401  # pas responsable
    assert _connexion(client, "ancien").status_code == 401  # compte désactivé
    assert _connexion(client, "inconnu").status_code == 401


def test_un_compte_desactive_perd_l_acces(client, annuaire):
    jeton = _connexion(client, "r.production").json()["access_token"]
    entete = {"Authorization": f"Bearer {jeton}"}
    assert client.get("/v1/auth/moi", headers=entete).status_code == 200
    # Désactivé dans l'annuaire : refusé dès que le cache est relu
    annuaire.comptes["r.production"] = CompteAnnuaire(
        "r.production", None, False, frozenset({"production"})
    )
    annuaire._cache.clear()
    assert client.get("/v1/auth/moi", headers=entete).status_code == 401


def test_le_compte_est_garde_en_memoire_entre_deux_requetes(client, annuaire):
    jeton = _connexion(client, "r.production").json()["access_token"]
    entete = {"Authorization": f"Bearer {jeton}"}
    lectures = annuaire.lectures
    for _ in range(3):
        client.get("/v1/auth/moi", headers=entete)
    assert annuaire.lectures == lectures  # pas de lecture du serveur à chaque requête
