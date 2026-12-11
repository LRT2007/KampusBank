"""Contrat de persistance utilisé par les services (EC6)."""

from abc import ABC, abstractmethod
from contextlib import AbstractContextManager

from kampusbank.domaine.compte import CompteBancaire
from kampusbank.domaine.transaction import Transaction
from kampusbank.domaine.user import User


class Depot(ABC):
    """Accès aux données, indépendant du mode de stockage.

    Les objets retournés sont des copies : une modification n'est conservée
    qu'après un appel à la méthode « sauver » correspondante.
    """

    @abstractmethod
    def unite_de_travail(self) -> AbstractContextManager[None]:
        """Regroupe des écritures : toutes réussissent ou aucune (RG11)."""

    @abstractmethod
    def prochain_id(self, nom: str) -> int:
        """Retourne un identifiant jamais utilisé pour la famille donnée."""

    @abstractmethod
    def sauver_user(self, user: User) -> None:
        """Crée ou met à jour un utilisateur."""

    @abstractmethod
    def users(self) -> list[User]:
        """Liste tous les utilisateurs."""

    @abstractmethod
    def supprimer_user(self, user_id: int) -> None:
        """Supprime un utilisateur."""

    @abstractmethod
    def sauver_compte(self, compte: CompteBancaire) -> None:
        """Crée ou met à jour un compte."""

    @abstractmethod
    def comptes(self) -> list[CompteBancaire]:
        """Liste tous les comptes."""

    @abstractmethod
    def supprimer_compte(self, compte_id: int) -> None:
        """Supprime un compte."""

    @abstractmethod
    def ajouter_transaction(self, transaction: Transaction) -> None:
        """Ajoute une ligne à l'historique."""

    @abstractmethod
    def transactions(self) -> list[Transaction]:
        """Toutes les transactions, de la plus ancienne à la plus récente."""

    def user_par_id(self, user_id: int) -> User | None:
        """Cherche un utilisateur par identifiant."""
        return next((u for u in self.users() if u.id == user_id), None)

    def user_par_email(self, email: str) -> User | None:
        """Cherche un utilisateur par email."""
        return next((u for u in self.users() if u.email == email), None)

    def compte_par_id(self, compte_id: int) -> CompteBancaire | None:
        """Cherche un compte par identifiant."""
        return next((c for c in self.comptes() if c.id == compte_id), None)

    def compte_par_iban(self, iban: str) -> CompteBancaire | None:
        """Cherche un compte par IBAN."""
        return next((c for c in self.comptes() if c.iban == iban), None)

    def comptes_de(self, user_id: int) -> list[CompteBancaire]:
        """Comptes d'un client."""
        return [c for c in self.comptes() if c.proprietaire_id == user_id]
