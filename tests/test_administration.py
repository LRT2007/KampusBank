"""RG13, espace administrateur, persistance, configuration et architecture."""

import ast
from decimal import Decimal
from pathlib import Path

import pytest
from conftest import MDP, RACINE, connecter_admin, saisie

from kampusbank.config.assemblage import Services
from kampusbank.config.configuration import Configuration, charger_configuration
from kampusbank.domaine.compte import CompteBancaire
from kampusbank.domaine.exceptions import (
    AnnulationImpossibleError,
    ConfigurationError,
    PersistanceError,
    SoldeInsuffisantError,
    SuppressionImpossibleError,
)
from kampusbank.domaine.transaction import TypeTransaction
from kampusbank.persistance.json_depot import DepotJSON


def test_rg13_annuler_depot(
    client: Services, compte: CompteBancaire, config: Configuration
) -> None:
    connecter_admin(client, config)
    annulation = client.administration.annuler_derniere_operation(compte.id)
    assert annulation.type is TypeTransaction.ANNULATION
    assert client.administration.compte(compte.id).solde == Decimal("0.00")
    assert client.administration.statistiques().total_depots == Decimal("0.00")
    with pytest.raises(AnnulationImpossibleError):
        client.administration.annuler_derniere_operation(compte.id)


def test_rg13_annuler_retrait(
    client: Services, compte: CompteBancaire, config: Configuration
) -> None:
    client.operations.retirer(compte.id, "50")
    connecter_admin(client, config)
    client.administration.annuler_derniere_operation(compte.id)
    assert client.administration.compte(compte.id).solde == Decimal("2000.00")


@pytest.mark.parametrize("depuis_destinataire", [False, True])
def test_rg13_annuler_virement(
    client: Services, compte: CompteBancaire, config: Configuration, depuis_destinataire: bool
) -> None:
    epargne = client.comptes.ouvrir("PEL")
    client.operations.virer(compte.id, epargne.id, "300")
    connecter_admin(client, config)
    cible = epargne.id if depuis_destinataire else compte.id
    client.administration.annuler_derniere_operation(cible)
    assert client.administration.compte(compte.id).solde == Decimal("2000.00")
    assert client.administration.compte(epargne.id).solde == Decimal("0.00")


def test_rg13_annulation_impossible_si_argent_depense(
    client: Services, compte: CompteBancaire, config: Configuration
) -> None:
    epargne = client.comptes.ouvrir("PEL")
    client.operations.virer(compte.id, epargne.id, "300")
    client.operations.retirer(epargne.id, "300")
    connecter_admin(client, config)
    with pytest.raises(SoldeInsuffisantError):
        client.administration.annuler_derniere_operation(compte.id)


def test_recherche_combinee_et_statistiques(
    client: Services, compte: CompteBancaire, config: Configuration
) -> None:
    client.utilisateurs.inscrire(saisie("bob@exemple.fr", "Durand"), MDP)
    connecter_admin(client, config)
    admin = client.administration
    assert len(admin.clients()) == 2
    assert [u.nom for u in admin.rechercher(nom="dur")] == ["Durand"]
    assert [u.nom for u in admin.rechercher(email="alice", numero=compte.iban)] == ["Martin"]
    assert admin.rechercher(nom="Durand", numero=compte.iban) == []
    stats = admin.statistiques()
    assert (stats.nombre_clients, stats.nombre_comptes) == (2, 1)
    assert stats.total_depots == Decimal("2000.00")


def test_modifier_et_supprimer_client(
    client: Services, compte: CompteBancaire, config: Configuration
) -> None:
    connecter_admin(client, config)
    identifiant = client.administration.clients()[0].id
    client.administration.modifier_client(identifiant, saisie(nom="Petit"))
    assert client.administration.client(identifiant).nom == "Petit"
    with pytest.raises(SuppressionImpossibleError):
        client.administration.supprimer_client(identifiant)
    client.administration.annuler_derniere_operation(compte.id)
    client.administration.supprimer_client(identifiant)
    assert client.administration.clients() == []
    assert client.administration.comptes() == []


def test_donnees_relues_apres_redemarrage(
    compte: CompteBancaire, config: Configuration
) -> None:
    relu = DepotJSON(config.fichier_donnees)
    copie = relu.compte_par_id(compte.id)
    assert copie is not None
    assert (copie.solde, copie.iban, type(copie)) == (compte.solde, compte.iban, type(compte))
    assert len(relu.transactions()) == 1


def test_fichier_corrompu(tmp_path: Path) -> None:
    fichier = tmp_path / "donnees.json"
    fichier.write_text("{oups", encoding="utf-8")
    with pytest.raises(PersistanceError):
        DepotJSON(fichier)


def test_configuration_absente(tmp_path: Path) -> None:
    with pytest.raises(ConfigurationError):
        charger_configuration(tmp_path / "absent.toml")


@pytest.mark.parametrize(
    ("dossier", "interdits"),
    [
        ("domaine", ("tkinter", "json", "pymysql", "kampusbank.service", "kampusbank.ihm",
                     "kampusbank.persistance")),
        ("service", ("tkinter", "json", "pymysql", "kampusbank.ihm",
                     "kampusbank.persistance.json_depot")),
        ("ihm", ("json", "pymysql", "kampusbank.persistance")),
    ],
)
def test_ec1_decoupage_en_couches(dossier: str, interdits: tuple[str, ...]) -> None:
    for fichier in (RACINE / "kampusbank" / dossier).rglob("*.py"):
        for noeud in ast.walk(ast.parse(fichier.read_text(encoding="utf-8"))):
            if isinstance(noeud, ast.Import):
                modules = [a.name for a in noeud.names]
            elif isinstance(noeud, ast.ImportFrom):
                modules = [noeud.module or ""]
            else:
                continue
            for module in modules:
                assert not module.startswith(interdits), f"{fichier.name} importe {module}"
