"""Statistiques des graphiques et documents PDF."""

from datetime import date, datetime
from decimal import Decimal

import pytest
from conftest import MDP, Horloge, connecter_admin, saisie

from kampusbank.config.assemblage import Services
from kampusbank.config.configuration import Configuration
from kampusbank.documents import modeles
from kampusbank.documents.base import Document
from kampusbank.domaine.compte import CompteBancaire
from kampusbank.domaine.exceptions import AccesRefuseError, IntrouvableError
from kampusbank.domaine.montants import graduations

EDITION = datetime(2026, 3, 1, 10, 0)


def contenu(document: Document) -> str:
    """Contenu brut du PDF, où les textes sont lisibles."""
    document.set_compression(False)
    return bytes(document.output()).decode("windows-1252", "replace").replace("\xa0", " ")


def test_graduations() -> None:
    assert graduations(Decimal(0)) == [0, 1]
    assert graduations(Decimal(1785)) == [0, 500, 1000, 1500, 2000]
    assert graduations(Decimal(7)) == [0, 2, 4, 6, 8]


def test_rg2_statistiques_reservees_a_l_administrateur(client: Services) -> None:
    with pytest.raises(AccesRefuseError):
        client.statistiques.activite()


def test_activite_sans_aucune_donnee(services: Services, config: Configuration) -> None:
    connecter_admin(services, config)
    activite = services.statistiques.activite()
    assert (activite.mois, activite.totaux, activite.clients) == ([], [], [])
    assert all(t.nombre == 0 for t in activite.types)
    rapport = modeles.rapport(
        services.administration.statistiques(), activite,
        services.comptes.types_disponibles(), EDITION,
    )
    assert "Aucune opération" in contenu(rapport)


def test_activite_par_mois(
    client: Services, compte: CompteBancaire, horloge: Horloge, config: Configuration
) -> None:
    livret = client.comptes.ouvrir("LIVRET_A")
    horloge.instant = datetime(2026, 3, 5)
    client.operations.retirer(compte.id, "300")
    client.operations.virer(compte.id, livret.id, "100")  # reste dans la banque
    client.operations.deposer(livret.id, "50")
    client.utilisateurs.deconnecter()
    connecter_admin(client, config)
    client.administration.annuler_derniere_operation(livret.id)
    activite = client.statistiques.activite()
    assert [(m.debut, m.depots, m.retraits) for m in activite.mois] == [
        (date(2026, 1, 1), Decimal(2000), Decimal(0)),
        (date(2026, 2, 1), Decimal(0), Decimal(0)),
        (date(2026, 3, 1), Decimal(0), Decimal(300)),
    ]
    assert activite.totaux[0] == (date(2026, 1, 10), Decimal(2000))
    assert activite.totaux[-1] == (date(2026, 3, 5), Decimal(1700))
    assert [(u.nom, solde) for u, solde in activite.clients] == [("Martin", Decimal(1700))]


def test_recu_d_une_operation_annulee(
    client: Services, compte: CompteBancaire, config: Configuration
) -> None:
    depot = client.operations.historique()[0]
    assert client.operations.recu(depot.id) == (depot, False)
    with pytest.raises(IntrouvableError):
        client.operations.recu(999)
    client.utilisateurs.deconnecter()
    connecter_admin(client, config)
    client.administration.annuler_derniere_operation(compte.id)
    client.utilisateurs.deconnecter()
    client.utilisateurs.connecter("alice@exemple.fr", MDP)
    assert client.operations.recu(depot.id) == (depot, True)


def test_releve_ne_compte_pas_les_virements_internes(
    client: Services, compte: CompteBancaire
) -> None:
    livret = client.comptes.ouvrir("LIVRET_A")
    client.operations.virer(compte.id, livret.id, "750")
    comptes = client.comptes.mes_comptes()
    texte = contenu(modeles.releve(
        client.utilisateurs.profil(), comptes, client.operations.historique(),
        {c.id: c.iban for c in comptes}, "Tous les comptes", EDITION,
    ))
    assert texte.count("2 000,00 €") == 3  # solde, total reçu et ligne du dépôt
    assert "(0,00 €)" in texte  # total sorti


def test_un_nom_rare_n_empeche_pas_le_document(
    services: Services, compte: CompteBancaire
) -> None:
    services.utilisateurs.inscrire(saisie("jiri@exemple.fr", nom="Dvořák 王"), MDP)
    services.utilisateurs.connecter("jiri@exemple.fr", MDP)
    document = modeles.rib(services.utilisateurs.profil(), compte, EDITION)
    assert "Alice Dvorák ?" in contenu(document)
