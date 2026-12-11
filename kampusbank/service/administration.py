"""Espace administrateur (RG13)."""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from kampusbank.domaine.compte import CompteBancaire
from kampusbank.domaine.exceptions import AnnulationImpossibleError, IntrouvableError
from kampusbank.domaine.transaction import Transaction, TypeTransaction
from kampusbank.domaine.user import User
from kampusbank.domaine.validation import SaisiePersonnelle, valider_donnees_personnelles
from kampusbank.persistance.depot import Depot
from kampusbank.service.comptes import verifier_supprimable
from kampusbank.service.historique import filtrer
from kampusbank.service.securite import Session
from kampusbank.service.utilisateurs import verifier_email_libre


@dataclass(frozen=True)
class Statistiques:
    """Chiffres globaux de la banque."""

    nombre_clients: int
    nombre_comptes: int
    total_depots: Decimal


class AdministrationService:
    """Supervision des clients et des comptes."""

    def __init__(
        self, depot: Depot, session: Session, horloge: Callable[[], datetime]
    ) -> None:
        self._depot = depot
        self._session = session
        self._horloge = horloge

    # --- clients ---

    def clients(self) -> list[User]:
        """Clients triés par nom."""
        self._session.exiger_admin()
        return sorted(
            (u for u in self._depot.users() if not u.admin),
            key=lambda u: (u.nom.lower(), u.prenom.lower()),
        )

    def client(self, client_id: int) -> User:
        """Détail d'un client."""
        self._session.exiger_admin()
        user = self._depot.user_par_id(client_id)
        if user is None or user.admin:
            raise IntrouvableError("Client introuvable.")
        return user

    def rechercher(self, nom: str = "", email: str = "", numero: str = "") -> list[User]:
        """Les critères renseignés se combinent (ET logique)."""
        nom, email, numero = (v.strip().lower() for v in (nom, email, numero))
        resultat = []
        for user in self.clients():
            if nom and nom not in f"{user.prenom} {user.nom} {user.prenom}".lower():
                continue
            if email and email not in user.email:
                continue
            if numero and not any(
                numero in c.iban.lower() for c in self._depot.comptes_de(user.id)
            ):
                continue
            resultat.append(user)
        return resultat

    def modifier_client(self, client_id: int, saisie: SaisiePersonnelle) -> None:
        """Modifie les informations d'un client."""
        user = self.client(client_id)
        donnees = valider_donnees_personnelles(saisie)
        verifier_email_libre(self._depot, donnees.email, user.id)
        user.modifier(donnees)
        self._depot.sauver_user(user)

    def supprimer_client(self, client_id: int) -> None:
        """Supprime un client et ses comptes, tous à 0 € (RG6)."""
        user = self.client(client_id)
        comptes = self._depot.comptes_de(user.id)
        for compte in comptes:
            verifier_supprimable(compte)
        with self._depot.unite_de_travail():
            for compte in comptes:
                self._depot.supprimer_compte(compte.id)
            self._depot.supprimer_user(user.id)

    # --- comptes ---

    def comptes(self) -> list[CompteBancaire]:
        """Liste tous les comptes."""
        self._session.exiger_admin()
        return self._depot.comptes()

    def comptes_du_client(self, client_id: int) -> list[CompteBancaire]:
        """Comptes d'un client donné."""
        return self._depot.comptes_de(self.client(client_id).id)

    def compte(self, compte_id: int) -> CompteBancaire:
        """Détail d'un compte."""
        self._session.exiger_admin()
        compte = self._depot.compte_par_id(compte_id)
        if compte is None:
            raise IntrouvableError("Compte introuvable.")
        return compte

    def bloquer(self, compte_id: int) -> None:
        """Bloque le compte."""
        compte = self.compte(compte_id)
        compte.bloquer()
        self._depot.sauver_compte(compte)

    def debloquer(self, compte_id: int) -> None:
        """Réactive le compte."""
        compte = self.compte(compte_id)
        compte.debloquer()
        self._depot.sauver_compte(compte)

    def historique_compte(self, compte_id: int) -> list[Transaction]:
        """Historique d'un compte."""
        return filtrer(self._depot.transactions(), {self.compte(compte_id).id})

    def annuler_derniere_operation(self, compte_id: int) -> Transaction:
        """RG13 : restaure les soldes et historise l'annulation."""
        historique = self.historique_compte(compte_id)
        if not historique:
            raise AnnulationImpossibleError("Ce compte n'a aucune opération.")
        operation = historique[0]
        if operation.type is TypeTransaction.ANNULATION:
            raise AnnulationImpossibleError("La dernière opération est déjà une annulation.")
        if operation.type is TypeTransaction.VIREMENT_RECU:
            operation = next(
                t for t in self._depot.transactions() if t.id == operation.reference_id
            )
        # On fait le mouvement inverse : le destinataire rend, la source récupère.
        a_debiter = operation.compte_destinataire_id
        a_crediter = operation.compte_source_id
        modifies: list[CompteBancaire] = []
        if a_debiter is not None:
            compte = self.compte(a_debiter)
            compte.debiter(operation.montant)
            modifies.append(compte)
        if a_crediter is not None:
            compte = self.compte(a_crediter)
            compte.crediter(operation.montant)
            modifies.append(compte)
        with self._depot.unite_de_travail():
            for compte in modifies:
                self._depot.sauver_compte(compte)
            annulation = Transaction(
                id=self._depot.prochain_id("transactions"),
                compte_source_id=a_debiter,
                compte_destinataire_id=a_crediter,
                type=TypeTransaction.ANNULATION,
                montant=operation.montant,
                libelle=f"Annulation de l'opération n°{operation.id}",
                date=self._horloge(),
                reference_id=operation.id,
            )
            self._depot.ajouter_transaction(annulation)
        return annulation

    def statistiques(self) -> Statistiques:
        """Les dépôts annulés ne sont pas comptés dans le total."""
        self._session.exiger_admin()
        transactions = self._depot.transactions()
        annulees = {
            t.reference_id for t in transactions if t.type is TypeTransaction.ANNULATION
        }
        return Statistiques(
            nombre_clients=len(self.clients()),
            nombre_comptes=len(self._depot.comptes()),
            total_depots=sum(
                (
                    t.montant
                    for t in transactions
                    if t.type is TypeTransaction.DEPOT and t.id not in annulees
                ),
                Decimal("0.00"),
            ),
        )
