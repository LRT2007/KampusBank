"""Fixtures communes : chaque test travaille dans son dossier temporaire."""

from dataclasses import replace
from datetime import datetime, timedelta
from pathlib import Path

import pytest

from kampusbank.config.assemblage import Services, assembler
from kampusbank.config.configuration import Configuration, charger_configuration
from kampusbank.domaine.compte import CompteBancaire
from kampusbank.domaine.validation import SaisiePersonnelle
from kampusbank.persistance.json_depot import DepotJSON

RACINE = Path(__file__).resolve().parent.parent
MDP = "Secret123"


class Horloge:
    def __init__(self) -> None:
        self.instant = datetime(2026, 1, 10, 12, 0)

    def __call__(self) -> datetime:
        self.instant += timedelta(seconds=1)
        return self.instant


def saisie(email: str = "alice@exemple.fr", nom: str = "Martin") -> SaisiePersonnelle:
    return SaisiePersonnelle(nom, "Alice", email, "0612345678", "1 rue A", "01/01/2000")


@pytest.fixture
def config(tmp_path: Path) -> Configuration:
    base = charger_configuration(RACINE / "kampusbank.toml")
    return replace(base, fichier_donnees=tmp_path / "donnees.json", bcrypt_tours=4,
                   type_persistance="json")


@pytest.fixture
def horloge() -> Horloge:
    return Horloge()


@pytest.fixture
def depot(config: Configuration) -> DepotJSON:
    return DepotJSON(config.fichier_donnees)


@pytest.fixture
def services(config: Configuration, depot: DepotJSON, horloge: Horloge) -> Services:
    return assembler(config, depot, horloge)


@pytest.fixture
def client(services: Services) -> Services:
    """Services avec un client inscrit et connecté."""
    services.utilisateurs.inscrire(saisie(), MDP)
    services.utilisateurs.connecter("alice@exemple.fr", MDP)
    return services


@pytest.fixture
def compte(client: Services) -> CompteBancaire:
    """Compte courant du client, crédité de 2000 €."""
    ouvert = client.comptes.ouvrir("COURANT")
    client.operations.deposer(ouvert.id, "2000")
    return client.comptes.mon_compte(ouvert.id)


def connecter_admin(services: Services, config: Configuration) -> None:
    services.utilisateurs.connecter(config.admin.email, config.admin_mot_de_passe)
