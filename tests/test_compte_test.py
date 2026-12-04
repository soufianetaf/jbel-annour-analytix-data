"""Compte de test défini dans .env : connexion, droits, et refus en production.

Il n'existe dans aucune base : ni l'entrepôt ni l'annuaire de l'usine ne sont lus.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from api.config import ParametresApi
from api.main import creer_app

CLE = "cle-de-test-" + "x" * 40
MOT_DE_PASSE = "essai-local-" + "y" * 12


class EntrepotVide:
    def __init__(self) -> None:
        self.requetes: list[str] = []

    def lire(self, sql, parametres=None, perimetre=""):
        self.requetes.append(sql)
        return []


def _parametres(**valeurs) -> ParametresApi:
    return ParametresApi(
        _env_file=None,
        api_db_password="x",
        api_secret_key=CLE,
        api_annuaire=False,
        api_compte_test="S.Tafahi",
        api_compte_test_mot_de_passe=MOT_DE_PASSE,
        **valeurs,
    )


def _connexion(client: TestClient, identifiant: str, mot_de_passe: str):
    return client.post("/v1/auth/jeton", data={"username": identifiant, "password": mot_de_passe})


def test_le_compte_de_test_voit_toutes_les_pages():
    client = TestClient(creer_app(_parametres(), EntrepotVide()))
    reponse = _connexion(client, "s.tafahi", MOT_DE_PASSE)
    assert reponse.status_code == 200
    entete = {"Authorization": f"Bearer {reponse.json()['access_token']}"}
    moi = client.get("/v1/auth/moi", headers=entete).json()
    assert moi["identifiant"] == "s.tafahi" and moi["role"] == "direction"
    assert {"ventes", "finance", "rh", "production", "maintenance", "achats"} <= set(
        moi["domaines"]
    )
    assert client.get("/v1/finance/creances", headers=entete).status_code == 200


def test_mauvais_mot_de_passe_refuse_sans_lire_de_compte():
    entrepot = EntrepotVide()
    client = TestClient(creer_app(_parametres(), entrepot))
    assert _connexion(client, "s.tafahi", "pas-le-bon").status_code == 401
    assert not any("api.utilisateurs" in sql for sql in entrepot.requetes)


def test_un_role_plus_restreint_peut_etre_essaye():
    client = TestClient(creer_app(_parametres(api_compte_test_role="production"), EntrepotVide()))
    jeton = _connexion(client, "s.tafahi", MOT_DE_PASSE).json()["access_token"]
    entete = {"Authorization": f"Bearer {jeton}"}
    assert client.get("/v1/finance/creances", headers=entete).status_code == 403


def test_le_jeton_ne_vaut_plus_rien_quand_le_compte_est_retire():
    client = TestClient(creer_app(_parametres(), EntrepotVide()))
    jeton = _connexion(client, "s.tafahi", MOT_DE_PASSE).json()["access_token"]
    sans_compte = ParametresApi(
        _env_file=None, api_db_password="x", api_secret_key=CLE, api_annuaire=False
    )
    autre = TestClient(creer_app(sans_compte, EntrepotVide()))
    assert (
        autre.get("/v1/auth/moi", headers={"Authorization": f"Bearer {jeton}"}).status_code == 401
    )


def test_interdit_en_production_et_mot_de_passe_trop_court():
    with pytest.raises(ValidationError, match="interdit en production"):
        _parametres(analytix_env="prod")
    with pytest.raises(ValidationError, match="12 caractères"):
        ParametresApi(
            _env_file=None,
            api_db_password="x",
            api_secret_key=CLE,
            api_compte_test="s.tafahi",
            api_compte_test_mot_de_passe="court",
        )
