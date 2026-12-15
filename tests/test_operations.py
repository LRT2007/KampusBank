"""RG4 à RG12 et RG17."""

import re
from decimal import Decimal

import pytest
from conftest import MDP, connecter_admin, saisie

from kampusbank.config.assemblage import Services
from kampusbank.config.configuration import Configuration
from kampusbank.domaine.compte import CompteBancaire
from kampusbank.domaine.exceptions import (
    CompteBloqueError,
    CompteClotureError,
    IntrouvableError,
    MontantHorsLimitesError,
    SoldeInsuffisantError,
    SuppressionImpossibleError,
    ValidationError,
    VirementInvalideError,
)
from kampusbank.domaine.transaction import Transaction, TypeTransaction
from kampusbank.persistance.json_depot import DepotJSON


def solde(services: Services, compte_id: int) -> Decimal:
    return services.comptes.mon_compte(compte_id).solde


def test_rg4_rg5_iban_unique_et_plusieurs_comptes(client: Services) -> None:
    ibans = {client.comptes.ouvrir(code).iban for code in ("COURANT", "LIVRET_A", "PEL")}
    assert len(ibans) == len(client.comptes.mes_comptes()) == 3
    for iban in ibans:
        assert re.fullmatch(r"FR76-KPBK-\d{4}-\d{4}-\d{8}-\d{3}", iban)


def test_type_de_compte_inconnu(client: Services) -> None:
    with pytest.raises(IntrouvableError):
        client.comptes.ouvrir("INCONNU")


def test_rg6_suppression(client: Services, compte: CompteBancaire) -> None:
    with pytest.raises(SuppressionImpossibleError):
        client.comptes.supprimer(compte.id)
    vide = client.comptes.ouvrir("PEL")
    client.comptes.supprimer(vide.id)
    assert [c.id for c in client.comptes.mes_comptes()] == [compte.id]


def test_rg7_compte_bloque(
    client: Services, compte: CompteBancaire, config: Configuration
) -> None:
    autre = client.comptes.ouvrir("LIVRET_A")
    connecter_admin(client, config)
    client.administration.bloquer(compte.id)
    client.utilisateurs.connecter("alice@exemple.fr", MDP)
    with pytest.raises(CompteBloqueError):
        client.operations.deposer(compte.id, "10")
    with pytest.raises(CompteBloqueError):
        client.operations.retirer(compte.id, "10")
    with pytest.raises(CompteBloqueError):
        client.operations.virer(compte.id, autre.id, "10")


def test_rg8_depot(client: Services, compte: CompteBancaire) -> None:
    with pytest.raises(MontantHorsLimitesError):
        client.operations.deposer(compte.id, "0.99")
    client.operations.deposer(compte.id, "1,50")
    assert solde(client, compte.id) == Decimal("2001.50")


def test_rg9_retrait(client: Services, compte: CompteBancaire) -> None:
    for montant in ("0.50", "1000.01"):
        with pytest.raises(MontantHorsLimitesError):
            client.operations.retirer(compte.id, montant)
    client.operations.retirer(compte.id, "1000")
    client.operations.retirer(compte.id, "999")
    with pytest.raises(SoldeInsuffisantError):
        client.operations.retirer(compte.id, "2")
    assert solde(client, compte.id) == Decimal("1.00")


def test_rg10_virement_interne_et_externe(client: Services, compte: CompteBancaire) -> None:
    epargne = client.comptes.ouvrir("LIVRET_A")
    client.operations.virer(compte.id, epargne.id, "100")
    assert solde(client, epargne.id) == Decimal("100.00")
    with pytest.raises(SoldeInsuffisantError):
        client.operations.virer(compte.id, epargne.id, "5000")
    with pytest.raises(MontantHorsLimitesError):
        client.operations.virer(compte.id, epargne.id, "0.5")
    with pytest.raises(VirementInvalideError):
        client.operations.virer(compte.id, compte.id, "5")
    with pytest.raises(IntrouvableError):
        client.operations.virer_par_iban(compte.id, "FR76-INCONNU", "5")
    client.utilisateurs.inscrire(saisie("bob@exemple.fr"), MDP)
    client.utilisateurs.connecter("bob@exemple.fr", MDP)
    bob = client.comptes.ouvrir("COURANT")
    with pytest.raises(IntrouvableError):  # Bob ne peut pas débiter le compte d'Alice
        client.operations.virer_par_iban(compte.id, bob.iban, "5")
    client.utilisateurs.connecter("alice@exemple.fr", MDP)
    client.operations.virer_par_iban(compte.id, bob.iban, "25")
    client.utilisateurs.connecter("bob@exemple.fr", MDP)
    assert solde(client, bob.id) == Decimal("25.00")


def test_rg11_virement_atomique(
    client: Services,
    compte: CompteBancaire,
    depot: DepotJSON,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    epargne = client.comptes.ouvrir("LIVRET_A")
    original = depot.ajouter_transaction

    def panne(transaction: Transaction) -> None:
        if transaction.type is TypeTransaction.VIREMENT_RECU:
            raise OSError("panne simulée")
        original(transaction)

    monkeypatch.setattr(depot, "ajouter_transaction", panne)
    with pytest.raises(OSError):
        client.operations.virer(compte.id, epargne.id, "100")
    assert solde(client, compte.id) == Decimal("2000.00")
    assert solde(client, epargne.id) == Decimal("0.00")
    assert len(depot.transactions()) == 1


def test_rg12_historique_et_filtres(client: Services, compte: CompteBancaire) -> None:
    epargne = client.comptes.ouvrir("LIVRET_A")
    client.operations.virer(compte.id, epargne.id, "10")
    client.operations.retirer(compte.id, "5")
    types = [t.type for t in client.operations.historique(compte.id)]
    assert types == [TypeTransaction.RETRAIT, TypeTransaction.VIREMENT_EMIS,
                     TypeTransaction.DEPOT]
    recus = client.operations.historique(type_transaction=TypeTransaction.VIREMENT_RECU)
    assert len(recus) == 1
    assert len(client.operations.historique(debut="10/01/2026", fin="10/01/2026")) == 4
    assert client.operations.historique(debut="11/01/2026") == []
    with pytest.raises(ValidationError):
        client.operations.historique(debut="12/01/2026", fin="01/01/2026")


@pytest.mark.parametrize("montant", ["-5", "0", "1.234", "abc", "NaN", "Infinity", "1e30",
                                     "1e2", "1_000", "１０", "1.000", "10 00", "1.000,50", ""])
def test_rg17_montants(client: Services, compte: CompteBancaire, montant: str) -> None:
    with pytest.raises(ValidationError):
        client.operations.deposer(compte.id, montant)


def test_encapsulation_du_solde(compte: CompteBancaire) -> None:
    with pytest.raises(AttributeError):
        compte.solde = Decimal("1")  # type: ignore[misc]
    with pytest.raises(SoldeInsuffisantError):
        compte.debiter(Decimal("3000"))


@pytest.mark.parametrize("montant", ["1500,50", "1500.50", "1 500,50", "1\u00a0500,50", " 1500,5 "])
def test_rg17_formats_acceptes(client: Services, compte: CompteBancaire, montant: str) -> None:
    client.operations.deposer(compte.id, montant)
    assert solde(client, compte.id) == Decimal("3500.50")


def test_rg6_historique_conserve_apres_suppression(
    client: Services, compte: CompteBancaire, config: Configuration
) -> None:
    ferme = client.comptes.ouvrir("PEL")
    client.operations.deposer(ferme.id, "5")
    client.operations.retirer(ferme.id, "5")
    client.comptes.supprimer(ferme.id)
    assert len(client.operations.historique(ferme.id)) == 2
    assert len(client.operations.historique()) == 3
    with pytest.raises(CompteClotureError):
        client.operations.deposer(ferme.id, "5")
    with pytest.raises(IntrouvableError):
        client.operations.virer_par_iban(compte.id, ferme.iban, "5")
    connecter_admin(client, config)
    assert len(client.administration.historique_compte(ferme.id)) == 2
    assert client.administration.statistiques().nombre_comptes == 1
    for action in (client.administration.debloquer, client.administration.bloquer,
                   client.administration.annuler_derniere_operation):
        with pytest.raises(CompteClotureError):
            action(ferme.id)


def test_rg7_client_ne_supprime_pas_un_compte_bloque(
    client: Services, config: Configuration
) -> None:
    vide = client.comptes.ouvrir("PEL")
    connecter_admin(client, config)
    client.administration.bloquer(vide.id)
    client.utilisateurs.connecter("alice@exemple.fr", MDP)
    with pytest.raises(CompteBloqueError):
        client.comptes.supprimer(vide.id)
