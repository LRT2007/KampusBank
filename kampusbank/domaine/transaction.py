"""Transaction bancaire immuable."""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from enum import Enum


class TypeTransaction(Enum):
    """Nature d'une transaction."""

    DEPOT = "DEPOT"
    RETRAIT = "RETRAIT"
    VIREMENT_EMIS = "VIREMENT_EMIS"
    VIREMENT_RECU = "VIREMENT_RECU"
    ANNULATION = "ANNULATION"

    @property
    def libelle(self) -> str:
        """Nom lisible du type d'opération."""
        return {
            "DEPOT": "Dépôt",
            "RETRAIT": "Retrait",
            "VIREMENT_EMIS": "Virement émis",
            "VIREMENT_RECU": "Virement reçu",
            "ANNULATION": "Annulation",
        }[self.value]


@dataclass(frozen=True)
class Transaction:
    """Ligne d'historique.

    reference_id relie un VIREMENT_RECU à son VIREMENT_EMIS, et une ANNULATION
    à l'opération annulée.
    """

    id: int
    compte_source_id: int | None
    compte_destinataire_id: int | None
    type: TypeTransaction
    montant: Decimal
    libelle: str
    date: datetime
    reference_id: int | None = None

    def concerne(self, compte_id: int) -> bool:
        """Indique si la transaction figure dans l'historique du compte."""
        if self.type is TypeTransaction.VIREMENT_EMIS:
            return self.compte_source_id == compte_id
        if self.type is TypeTransaction.VIREMENT_RECU:
            return self.compte_destinataire_id == compte_id
        return compte_id in (self.compte_source_id, self.compte_destinataire_id)

    def effet(self, comptes: set[int]) -> Decimal:
        """Variation du solde total de ces comptes due à cette ligne d'historique."""
        effet = Decimal("0.00")
        if self.compte_destinataire_id in comptes and (
            self.type is not TypeTransaction.VIREMENT_EMIS
        ):
            effet += self.montant
        if self.compte_source_id in comptes and (
            self.type is not TypeTransaction.VIREMENT_RECU
        ):
            effet -= self.montant
        return effet
