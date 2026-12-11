"""Consultation, ouverture et suppression des comptes d'un client."""

import secrets
from collections.abc import Callable
from datetime import datetime

from kampusbank.domaine.compte import CompteBancaire
from kampusbank.domaine.exceptions import IntrouvableError, SuppressionImpossibleError
from kampusbank.persistance.depot import Depot
from kampusbank.service.securite import Session


def generer_iban() -> str:
    """RG4 : FR76-KPBK-XXXX-XXXX-XXXXXXXX-XXX."""
    blocs = ("".join(secrets.choice("0123456789") for _ in range(n)) for n in (4, 4, 8, 3))
    return "-".join(("FR76", "KPBK", *blocs))


def verifier_supprimable(compte: CompteBancaire) -> None:
    """RG6 : seul un compte au solde nul peut être supprimé."""
    if compte.solde != 0:
        raise SuppressionImpossibleError(
            f"Le compte {compte.iban} doit avoir un solde de 0,00 € pour être supprimé."
        )


class CompteService:
    """Gestion des comptes du client connecté."""

    def __init__(
        self,
        depot: Depot,
        session: Session,
        horloge: Callable[[], datetime],
        generateur_iban: Callable[[], str] = generer_iban,
    ) -> None:
        self._depot = depot
        self._session = session
        self._horloge = horloge
        self._generateur_iban = generateur_iban

    def types_disponibles(self) -> dict[str, str]:
        """Types de compte proposés."""
        return CompteBancaire.types_disponibles()

    def mes_comptes(self) -> list[CompteBancaire]:
        """Comptes du client connecté."""
        return self._depot.comptes_de(self._session.exiger_client().id)

    def mon_compte(self, compte_id: int) -> CompteBancaire:
        """Retourne un compte du client connecté (jamais celui d'un autre)."""
        user = self._session.exiger_client()
        compte = self._depot.compte_par_id(compte_id)
        if compte is None or compte.proprietaire_id != user.id:
            raise IntrouvableError("Compte introuvable.")
        return compte

    def ouvrir(self, code_type: str) -> CompteBancaire:
        """Ouvre une session ou un compte."""
        user = self._session.exiger_client()
        iban = self._generateur_iban()
        while self._depot.compte_par_iban(iban) is not None:
            iban = self._generateur_iban()
        with self._depot.unite_de_travail():
            compte = CompteBancaire.creer(
                code_type, self._depot.prochain_id("comptes"), user.id, iban, self._horloge()
            )
            self._depot.sauver_compte(compte)
        return compte

    def supprimer(self, compte_id: int) -> None:
        """Supprime un compte vide (RG6)."""
        compte = self.mon_compte(compte_id)
        verifier_supprimable(compte)
        self._depot.supprimer_compte(compte.id)
