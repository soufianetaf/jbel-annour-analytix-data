"""Paramètres de l'API, lus dans .env (jamais écrits dans le code)."""

from __future__ import annotations

from pathlib import Path

from pydantic import SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

FICHIER_ENV = Path(__file__).resolve().parents[1] / ".env"
LONGUEUR_MIN_CLE = 32


class ParametresApi(BaseSettings):
    """Variables DW_… (où est l'entrepôt) et API_… du fichier .env."""

    model_config = SettingsConfigDict(
        env_file=FICHIER_ENV,
        env_file_encoding="utf-8",
        extra="ignore",
        env_ignore_empty=True,
    )

    # Entrepôt : même serveur et même base que l'ingestion et dbt
    dw_host: str = "localhost"
    dw_port: int = 5432
    dw_database: str = "dw_dev"

    # Compte PostgreSQL de l'API : lecture seule forcée par le serveur
    api_db_user: str = "analytix_api"
    api_db_password: SecretStr

    # Clé qui signe les jetons de connexion : longue et aléatoire, propre à
    # chaque environnement (dev, prod)
    api_secret_key: SecretStr
    # Durée d'un jeton : une journée de travail
    api_duree_jeton_minutes: int = 480
    # Adresse(s) de l'interface web autorisée(s) à appeler l'API, séparées par des virgules
    api_cors_origins: str = "http://localhost:5173"

    # dev ou prod (même variable que dbt) : en prod, la documentation
    # interactive (/docs, /openapi.json) est fermée, sauf API_DOCS=true
    analytix_env: str = "dev"
    api_docs: bool | None = None

    # Connexion avec les comptes de l'annuaire de l'usine (gestionUsers, api/annuaire.py),
    # lu avec le compte USINE_… de la copie
    api_annuaire: bool = True

    # Compte de test, pour essayer toutes les pages en développement : défini
    # seulement dans .env, il n'existe dans aucune base. Refusé en production.
    api_compte_test: str | None = None
    api_compte_test_mot_de_passe: SecretStr | None = None
    api_compte_test_role: str = "direction"

    # Tentatives de connexion échouées avant blocage temporaire (réponse 429)
    api_tentatives_par_compte: int = 5
    api_tentatives_par_adresse: int = 20
    api_fenetre_tentatives_minutes: int = 15

    @field_validator("api_secret_key")
    @classmethod
    def _cle_assez_longue(cls, valeur: SecretStr) -> SecretStr:
        if len(valeur.get_secret_value()) < LONGUEUR_MIN_CLE:
            raise ValueError(
                f"API_SECRET_KEY trop courte : au moins {LONGUEUR_MIN_CLE} caractères "
                "aléatoires (par exemple : uv run python -c "
                '"import secrets; print(secrets.token_urlsafe(48))")'
            )
        return valeur

    @model_validator(mode="after")
    def _compte_test_en_dev_seulement(self) -> ParametresApi:
        if not self.api_compte_test:
            return self
        if self.analytix_env == "prod":
            raise ValueError("API_COMPTE_TEST est interdit en production (ANALYTIX_ENV=prod)")
        mot_de_passe = self.api_compte_test_mot_de_passe
        if mot_de_passe is None or len(mot_de_passe.get_secret_value()) < 12:
            raise ValueError("API_COMPTE_TEST_MOT_DE_PASSE : au moins 12 caractères")
        from api.roles import ROLES

        if self.api_compte_test_role not in ROLES:
            raise ValueError(f"API_COMPTE_TEST_ROLE inconnu : {self.api_compte_test_role}")
        return self

    @property
    def compte_test(self) -> str | None:
        """Identifiant du compte de test (en minuscules), s'il est défini et autorisé."""
        if not self.api_compte_test or self.analytix_env == "prod":
            return None
        return self.api_compte_test.strip().lower()

    @property
    def documentation_ouverte(self) -> bool:
        if self.api_docs is not None:
            return self.api_docs
        return self.analytix_env != "prod"

    @property
    def origines_cors(self) -> list[str]:
        return [o.strip() for o in self.api_cors_origins.split(",") if o.strip()]
