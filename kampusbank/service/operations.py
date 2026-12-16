"""Dépôts, retraits, virements et historique (RG8 à RG12)."""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from kampusbank.domaine.compte import CompteBancaire
from kampusbank.domaine.exceptions import (
    IntrouvableError,
    MontantHorsLimitesError,
    VirementInvalideError,
)
from kampusbank.domaine.montants import euros
from kampusbank.domaine.transaction import Transaction, TypeTransaction
from kampusbank.domaine.validation import valider_montant
from kampusbank.persistance.depot import Depot
from kampusbank.service.comptes import CompteService
from kampusbank.service.historique import filtrer, sans_annulations
from kampusbank.service.securite import Session


@dataclass(frozen=True)
class Limites:
    """Montants limites lus dans la configuration."""

    depot_minimum: Decimal
    retrait_minimum: Decimal
    retrait_maximum: Decimal
    virement_minimum: Decimal


class OperationService:
    """Opérations bancaires du client connecté."""

    def __init__(
        self,
        depot: Depot,
        session: Session,
        comptes: CompteService,
        horloge: Callable[[], datetime],
        limites: Limites,
    ) -> None:
        self._depot = depot
        self._session = session
        self._comptes = comptes
        self._horloge = horloge
        self._limites = limites

    def deposer(self, compte_id: int, montant: str | Decimal, libelle: str = "") -> Transaction:
        """RG8 : dépose de l'argent."""
        compte = self._comptes.mon_compte(compte_id)
        valeur = self._montant(montant, self._limites.depot_minimum)
        compte.crediter(valeur)
        with self._depot.unite_de_travail():
            self._depot.sauver_compte(compte)
            return self._historiser(None, compte.id, TypeTransaction.DEPOT, valeur, libelle)

    def retirer(self, compte_id: int, montant: str | Decimal, libelle: str = "") -> Transaction:
        """RG9 : retire de l'argent."""
        compte = self._comptes.mon_compte(compte_id)
        valeur = self._montant(
            montant, self._limites.retrait_minimum, self._limites.retrait_maximum
        )
        compte.debiter(valeur)
        with self._depot.unite_de_travail():
            self._depot.sauver_compte(compte)
            return self._historiser(compte.id, None, TypeTransaction.RETRAIT, valeur, libelle)

    def virer(
        self, source_id: int, destinataire_id: int, montant: str | Decimal, libelle: str = ""
    ) -> None:
        """Virement entre deux comptes du client connecté."""
        source = self._comptes.mon_compte(source_id)
        destinataire = self._comptes.mon_compte(destinataire_id)
        self._executer_virement(source, destinataire, montant, libelle)

    def virer_par_iban(
        self, source_id: int, iban: str, montant: str | Decimal, libelle: str = ""
    ) -> None:
        """Virement vers un compte désigné par son IBAN."""
        source = self._comptes.mon_compte(source_id)
        destinataire = self._depot.compte_par_iban(iban.strip().upper())
        if destinataire is None or destinataire.est_cloture:
            raise IntrouvableError("Aucun compte ne correspond à cet IBAN.")
        self._executer_virement(source, destinataire, montant, libelle)

    def historique(
        self,
        compte_id: int | None = None,
        type_transaction: TypeTransaction | None = None,
        debut: str = "",
        fin: str = "",
    ) -> list[Transaction]:
        """Historique filtré du client, comptes clôturés compris."""
        if compte_id is None:
            ids = {c.id for c in self._comptes.mes_comptes_et_clotures()}
        else:
            ids = {self._comptes.mon_compte(compte_id).id}
        return filtrer(self._depot.transactions(), ids, type_transaction, debut, fin)

    def recu(self, transaction_id: int) -> tuple[Transaction, bool]:
        """Opération du client connecté, et indication si elle a été annulée depuis."""
        operation = next((t for t in self.historique() if t.id == transaction_id), None)
        if operation is None:
            raise IntrouvableError("Opération introuvable.")
        valides = {t.id for t in sans_annulations(self._depot.transactions())}
        annulee = operation.type is not TypeTransaction.ANNULATION and (
            operation.id not in valides
        )
        return operation, annulee

    def _executer_virement(
        self,
        source: CompteBancaire,
        destinataire: CompteBancaire,
        montant: str | Decimal,
        libelle: str,
    ) -> None:
        if source.id == destinataire.id:
            raise VirementInvalideError("Les comptes source et destinataire sont identiques.")
        valeur = self._montant(montant, self._limites.virement_minimum)
        destinataire.verifier_actif()
        source.debiter(valeur)
        destinataire.crediter(valeur)
        # RG11 : tout est enregistré dans la même unité de travail.
        with self._depot.unite_de_travail():
            self._depot.sauver_compte(source)
            self._depot.sauver_compte(destinataire)
            emis = self._historiser(
                source.id, destinataire.id, TypeTransaction.VIREMENT_EMIS, valeur, libelle
            )
            self._historiser(
                source.id, destinataire.id, TypeTransaction.VIREMENT_RECU, valeur, libelle,
                reference_id=emis.id,
            )

    @staticmethod
    def _montant(
        montant: str | Decimal, minimum: Decimal, maximum: Decimal | None = None
    ) -> Decimal:
        valeur = valider_montant(montant)
        if valeur < minimum:
            raise MontantHorsLimitesError(f"Le montant minimum est de {euros(minimum)}.")
        if maximum is not None and valeur > maximum:
            raise MontantHorsLimitesError(f"Le montant maximum est de {euros(maximum)}.")
        return valeur

    def _historiser(
        self,
        source_id: int | None,
        destinataire_id: int | None,
        type_transaction: TypeTransaction,
        montant: Decimal,
        libelle: str,
        reference_id: int | None = None,
    ) -> Transaction:
        transaction = Transaction(
            id=self._depot.prochain_id("transactions"),
            compte_source_id=source_id,
            compte_destinataire_id=destinataire_id,
            type=type_transaction,
            montant=montant,
            libelle=libelle.strip()[:255],
            date=self._horloge(),
            reference_id=reference_id,
        )
        self._depot.ajouter_transaction(transaction)
        return transaction
