"""Hiérarchie des comptes bancaires (EC2, EC3)."""

from abc import ABC, abstractmethod
from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import Any, ClassVar

from kampusbank.domaine.exceptions import (
    CompteBloqueError,
    CompteClotureError,
    IntrouvableError,
    SoldeInsuffisantError,
    SuppressionImpossibleError,
)
from kampusbank.domaine.validation import valider_montant


class StatutCompte(Enum):
    """État d'un compte bancaire."""

    ACTIF = "ACTIF"
    BLOQUE = "BLOQUE"
    CLOTURE = "CLOTURE"

    @property
    def libelle(self) -> str:
        """Nom lisible de l'état."""
        return {"ACTIF": "Actif", "BLOQUE": "Bloqué", "CLOTURE": "Clôturé"}[self.value]


class CompteBancaire(ABC):
    """Compte bancaire abstrait.

    Chaque sous-classe concrète définit CODE et s'enregistre automatiquement :
    ajouter un type de compte ne demande aucune autre modification.
    """

    CODE: ClassVar[str]
    _types: ClassVar[dict[str, type["CompteBancaire"]]] = {}

    def __init_subclass__(cls, **kwargs: Any) -> None:
        super().__init_subclass__(**kwargs)
        if "CODE" in cls.__dict__:
            CompteBancaire._types[cls.CODE] = cls

    def __init__(
        self,
        id: int,
        proprietaire_id: int,
        iban: str,
        date_creation: datetime,
        solde: Decimal = Decimal("0.00"),
        statut: StatutCompte = StatutCompte.ACTIF,
    ) -> None:
        if solde < 0:
            raise SoldeInsuffisantError("Un solde ne peut pas être négatif.")
        self._id = id
        self._proprietaire_id = proprietaire_id
        self._iban = iban
        self._date_creation = date_creation
        self._solde = solde
        self._statut = statut

    @classmethod
    @abstractmethod
    def libelle(cls) -> str:
        """Nom lisible du type de compte."""

    @property
    def libelle_type(self) -> str:
        """Libellé du type de ce compte."""
        return self.libelle()

    @property
    def id(self) -> int:
        """Identifiant du compte."""
        return self._id

    @property
    def proprietaire_id(self) -> int:
        """Identifiant du client propriétaire."""
        return self._proprietaire_id

    @property
    def iban(self) -> str:
        """IBAN du compte."""
        return self._iban

    @property
    def date_creation(self) -> datetime:
        """Date d'ouverture."""
        return self._date_creation

    @property
    def solde(self) -> Decimal:
        """Solde actuel (lecture seule)."""
        return self._solde

    @property
    def statut(self) -> StatutCompte:
        """État du compte."""
        return self._statut

    @property
    def type(self) -> str:
        """Code du type de compte."""
        return self.CODE

    @property
    def est_cloture(self) -> bool:
        """Indique si le compte a été supprimé par son propriétaire."""
        return self._statut is StatutCompte.CLOTURE

    def _verifier_non_cloture(self) -> None:
        if self.est_cloture:
            raise CompteClotureError(f"Le compte {self._iban} est clôturé.")

    def verifier_actif(self) -> None:
        """RG7 : un compte bloqué (ou clôturé) refuse toute transaction."""
        self._verifier_non_cloture()
        if self._statut is StatutCompte.BLOQUE:
            raise CompteBloqueError(f"Le compte {self._iban} est bloqué.")

    def crediter(self, montant: Decimal) -> None:
        """Ajoute un montant au solde."""
        self.verifier_actif()
        self._solde += valider_montant(montant)

    def debiter(self, montant: Decimal) -> None:
        """Retire un montant ; le solde ne devient jamais négatif."""
        self.verifier_actif()
        montant = valider_montant(montant)
        if montant > self._solde:
            raise SoldeInsuffisantError(f"Solde insuffisant sur le compte {self._iban}.")
        self._solde -= montant

    def verifier_solde_nul(self) -> None:
        """RG6 : seul un compte au solde nul peut être supprimé."""
        if self._solde != 0:
            raise SuppressionImpossibleError(
                f"Le compte {self._iban} doit avoir un solde de 0,00 € pour être supprimé."
            )

    def cloturer(self) -> None:
        """RG6 : ferme définitivement un compte actif et vide."""
        self.verifier_actif()
        self.verifier_solde_nul()
        self._statut = StatutCompte.CLOTURE

    def bloquer(self) -> None:
        """Bloque le compte."""
        self._verifier_non_cloture()
        self._statut = StatutCompte.BLOQUE

    def debloquer(self) -> None:
        """Réactive le compte."""
        self._verifier_non_cloture()
        self._statut = StatutCompte.ACTIF

    @classmethod
    def types_disponibles(cls) -> dict[str, str]:
        """Associe chaque code de type à son libellé."""
        return {code: classe.libelle() for code, classe in cls._types.items()}

    @classmethod
    def creer(
        cls,
        code: str,
        id: int,
        proprietaire_id: int,
        iban: str,
        date_creation: datetime,
        solde: Decimal = Decimal("0.00"),
        statut: StatutCompte = StatutCompte.ACTIF,
    ) -> "CompteBancaire":
        """Fabrique le compte correspondant au code demandé."""
        classe = cls._types.get(code)
        if classe is None:
            raise IntrouvableError(f"Type de compte inconnu : {code}.")
        return classe(id, proprietaire_id, iban, date_creation, solde, statut)


class CompteCourant(CompteBancaire):
    """Compte courant."""

    CODE = "COURANT"

    @classmethod
    def libelle(cls) -> str:
        """Nom lisible du type."""
        return "Compte courant"


class LivretA(CompteBancaire):
    """Livret A."""

    CODE = "LIVRET_A"

    @classmethod
    def libelle(cls) -> str:
        """Nom lisible du type."""
        return "Livret A"


class PEL(CompteBancaire):
    """Plan d'épargne logement."""

    CODE = "PEL"

    @classmethod
    def libelle(cls) -> str:
        """Nom lisible du type."""
        return "PEL"
