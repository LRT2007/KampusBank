"""Lecture du fichier kampusbank.toml (EC7)."""

import tomllib
from dataclasses import dataclass
from datetime import timedelta
from decimal import Decimal, InvalidOperation
from pathlib import Path

from kampusbank.domaine.exceptions import ConfigurationError
from kampusbank.domaine.validation import SaisiePersonnelle
from kampusbank.service.operations import Limites


@dataclass(frozen=True)
class ConfigMySQL:
    """Paramètres de connexion MySQL."""
    hote: str
    port: int
    utilisateur: str
    mot_de_passe: str
    base: str


@dataclass(frozen=True)
class Configuration:
    """Paramètres de l'application."""

    type_persistance: str
    fichier_donnees: Path
    donnees_initiales: Path | None
    mysql: ConfigMySQL | None
    max_echecs: int
    duree_blocage: timedelta
    bcrypt_tours: int
    limites: Limites
    admin: SaisiePersonnelle
    admin_mot_de_passe: str


def charger_configuration(chemin: Path) -> Configuration:
    """Lit et vérifie le fichier de configuration."""
    try:
        dossier = chemin.resolve().parent
        with chemin.open("rb") as fichier:
            d = tomllib.load(fichier)
        persistance, securite, operations = d["persistance"], d["securite"], d["operations"]
        admin = dict(d["administrateur"])
        mot_de_passe = admin.pop("mot_de_passe")
        return Configuration(
            type_persistance=persistance["type"],
            fichier_donnees=dossier / persistance["fichier"],
            donnees_initiales=(
                dossier / persistance["donnees_initiales"]
                if persistance.get("donnees_initiales") else None
            ),
            mysql=ConfigMySQL(**d["mysql"]) if "mysql" in d else None,
            max_echecs=int(securite["max_echecs"]),
            duree_blocage=timedelta(minutes=securite["duree_blocage_minutes"]),
            bcrypt_tours=int(securite["bcrypt_tours"]),
            limites=Limites(**{cle: Decimal(v) for cle, v in operations.items()}),
            admin=SaisiePersonnelle(**admin),
            admin_mot_de_passe=mot_de_passe,
        )
    except FileNotFoundError:
        raise ConfigurationError(f"Fichier de configuration introuvable : {chemin}") from None
    except (tomllib.TOMLDecodeError, KeyError, TypeError, ValueError, InvalidOperation) as e:
        raise ConfigurationError(f"Configuration invalide : {e}") from e
