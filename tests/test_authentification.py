"""RG1 à RG3 et RG14 à RG16."""

from datetime import timedelta

import pytest
from conftest import MDP, Horloge, connecter_admin, saisie

from kampusbank.config.assemblage import Services
from kampusbank.config.configuration import Configuration
from kampusbank.domaine.exceptions import (
    AccesRefuseError,
    AuthentificationError,
    EmailDejaUtiliseError,
    UtilisateurBloqueError,
    ValidationError,
)
from kampusbank.domaine.validation import SaisiePersonnelle
from kampusbank.persistance.json_depot import DepotJSON


def test_rg1_mot_de_passe_hache(services: Services, config: Configuration) -> None:
    user = services.utilisateurs.inscrire(saisie(), MDP)
    assert user.mot_de_passe_hash.startswith("$2")
    assert MDP not in config.fichier_donnees.read_text(encoding="utf-8")


def test_rg2_acces_sans_connexion(services: Services) -> None:
    with pytest.raises(AccesRefuseError):
        services.comptes.mes_comptes()
    with pytest.raises(AccesRefuseError):
        services.administration.clients()


def test_rg2_client_et_admin_separes(client: Services, config: Configuration) -> None:
    with pytest.raises(AccesRefuseError):
        client.administration.statistiques()
    connecter_admin(client, config)
    with pytest.raises(AccesRefuseError):
        client.comptes.ouvrir("COURANT")


def test_rg3_blocage_puis_deblocage(services: Services, horloge: Horloge) -> None:
    services.utilisateurs.inscrire(saisie(), MDP)
    for _ in range(4):
        with pytest.raises(AuthentificationError):
            services.utilisateurs.connecter("alice@exemple.fr", "faux")
    with pytest.raises(UtilisateurBloqueError):
        services.utilisateurs.connecter("alice@exemple.fr", "faux")
    with pytest.raises(UtilisateurBloqueError):
        services.utilisateurs.connecter("alice@exemple.fr", MDP)
    horloge.instant += timedelta(minutes=15)
    assert services.utilisateurs.connecter("alice@exemple.fr", MDP).echecs_connexion == 0


def test_rg3_une_reussite_remet_le_compteur_a_zero(
    services: Services, depot: DepotJSON
) -> None:
    services.utilisateurs.inscrire(saisie(), MDP)
    with pytest.raises(AuthentificationError):
        services.utilisateurs.connecter("alice@exemple.fr", "faux")
    services.utilisateurs.connecter("alice@exemple.fr", MDP)
    user = depot.user_par_email("alice@exemple.fr")
    assert user is not None and user.echecs_connexion == 0


@pytest.mark.parametrize("email", ["abc", "a@b", "a b@c.fr", ""])
def test_rg14_format_email(services: Services, email: str) -> None:
    with pytest.raises(ValidationError):
        services.utilisateurs.inscrire(saisie(email), MDP)


def test_rg14_email_unique(services: Services) -> None:
    services.utilisateurs.inscrire(saisie(), MDP)
    with pytest.raises(EmailDejaUtiliseError):
        services.utilisateurs.inscrire(saisie("ALICE@exemple.fr"), MDP)


@pytest.mark.parametrize("telephone", ["061234567", "06123456789", "06-12-34-56"])
def test_rg15_telephone(services: Services, telephone: str) -> None:
    donnees = SaisiePersonnelle("A", "B", "a@b.fr", telephone, "rue", "01/01/2000")
    with pytest.raises(ValidationError):
        services.utilisateurs.inscrire(donnees, MDP)


@pytest.mark.parametrize("mot_de_passe", ["Ab1", "abcdefg1", "Abcdefgh"])
def test_rg16_mot_de_passe(services: Services, mot_de_passe: str) -> None:
    with pytest.raises(ValidationError):
        services.utilisateurs.inscrire(saisie(), mot_de_passe)


def test_modification_du_profil(client: Services) -> None:
    client.utilisateurs.modifier_profil(saisie("nouveau@exemple.fr", "Durand"), "Nouveau123", MDP)
    assert client.utilisateurs.connecter("nouveau@exemple.fr", "Nouveau123").nom == "Durand"


@pytest.mark.parametrize("actuel", ["", "Faux12345"])
def test_changer_de_mot_de_passe_exige_l_actuel(client: Services, actuel: str) -> None:
    with pytest.raises(AuthentificationError):
        client.utilisateurs.modifier_profil(saisie(nom="Durand"), "Nouveau123", actuel)
    assert client.utilisateurs.profil().nom == "Martin"  # rien n'est modifié
    client.utilisateurs.connecter("alice@exemple.fr", MDP)


def test_modifier_le_profil_sans_changer_de_mot_de_passe(client: Services) -> None:
    client.utilisateurs.modifier_profil(saisie(nom="Durand"))
    assert client.utilisateurs.connecter("alice@exemple.fr", MDP).nom == "Durand"


def test_admin_change_son_mot_de_passe(services: Services, config: Configuration) -> None:
    connecter_admin(services, config)
    services.utilisateurs.modifier_profil(
        config.admin, "NouvelAdmin1", config.admin_mot_de_passe
    )
    with pytest.raises(AuthentificationError):
        connecter_admin(services, config)
    assert services.utilisateurs.connecter(config.admin.email, "NouvelAdmin1").admin
