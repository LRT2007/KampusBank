"""Persistance dans un fichier JSON."""

import json
import os
import time
from collections.abc import Iterator
from contextlib import contextmanager
from copy import copy
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

from kampusbank.domaine.compte import CompteBancaire, StatutCompte
from kampusbank.domaine.exceptions import PersistanceError
from kampusbank.domaine.transaction import Transaction, TypeTransaction
from kampusbank.domaine.user import User
from kampusbank.persistance.depot import Depot

_ATTENTES = (0.02, 0.05, 0.1, 0.2, 0.4)  # secondes entre deux essais d'écriture


class DepotJSON(Depot):
    """Garde les données en mémoire et réécrit le fichier à chaque validation."""

    def __init__(self, fichier: Path) -> None:
        self._fichier = fichier
        self._users: dict[int, User] = {}
        self._comptes: dict[int, CompteBancaire] = {}
        self._transactions: dict[int, Transaction] = {}
        self._sequences: dict[str, int] = {}
        self._profondeur = 0
        self._charger()

    @contextmanager
    def unite_de_travail(self) -> Iterator[None]:
        # Les objets stockés ne sont jamais modifiés en place (on les remplace),
        # une copie des dictionnaires suffit donc pour revenir en arrière.
        """Valide tout le bloc ou annule tout."""
        sauvegarde = (
            dict(self._users),
            dict(self._comptes),
            dict(self._transactions),
            dict(self._sequences),
        )
        self._profondeur += 1
        try:
            yield
            if self._profondeur == 1:
                self._ecrire()
        except BaseException:
            self._users, self._comptes, self._transactions, self._sequences = sauvegarde
            raise
        finally:
            self._profondeur -= 1

    def prochain_id(self, nom: str) -> int:
        """Réserve un nouvel identifiant."""
        with self.unite_de_travail():
            self._sequences[nom] = self._sequences.get(nom, 0) + 1
            return self._sequences[nom]

    def sauver_user(self, user: User) -> None:
        """Crée ou met à jour un utilisateur."""
        with self.unite_de_travail():
            self._users[user.id] = copy(user)

    def users(self) -> list[User]:
        """Liste tous les utilisateurs."""
        return [copy(u) for u in self._users.values()]

    def supprimer_user(self, user_id: int) -> None:
        """Supprime un utilisateur."""
        with self.unite_de_travail():
            self._users.pop(user_id, None)

    def sauver_compte(self, compte: CompteBancaire) -> None:
        """Crée ou met à jour un compte."""
        with self.unite_de_travail():
            self._comptes[compte.id] = copy(compte)

    def comptes(self) -> list[CompteBancaire]:
        """Liste tous les comptes."""
        return [copy(c) for c in self._comptes.values()]

    def supprimer_compte(self, compte_id: int) -> None:
        """Supprime un compte."""
        with self.unite_de_travail():
            self._comptes.pop(compte_id, None)

    def ajouter_transaction(self, transaction: Transaction) -> None:
        """Ajoute une ligne à l'historique."""
        with self.unite_de_travail():
            self._transactions[transaction.id] = transaction

    def transactions(self) -> list[Transaction]:
        """Historique par ordre chronologique."""
        return sorted(self._transactions.values(), key=lambda t: (t.date, t.id))

    # --- lecture et écriture du fichier ---

    def _charger(self) -> None:
        if not self._fichier.exists():
            return
        try:
            contenu = json.loads(self._fichier.read_text(encoding="utf-8"))
            self._sequences = contenu["sequences"]
            for d in contenu["users"]:
                self._users[d["id"]] = _lire_user(d)
            for d in contenu["comptes"]:
                self._comptes[d["id"]] = _lire_compte(d)
            for d in contenu["transactions"]:
                self._transactions[d["id"]] = _lire_transaction(d)
        except (OSError, ValueError, KeyError, TypeError, InvalidOperation) as erreur:
            raise PersistanceError(f"Fichier de données illisible : {self._fichier}") from erreur

    def _ecrire(self) -> None:
        contenu = {
            "sequences": self._sequences,
            "users": [_ecrire_user(u) for u in self._users.values()],
            "comptes": [_ecrire_compte(c) for c in self._comptes.values()],
            "transactions": [_ecrire_transaction(t) for t in self._transactions.values()],
        }
        temporaire = self._fichier.with_suffix(".tmp")
        try:
            self._fichier.parent.mkdir(parents=True, exist_ok=True)
            temporaire.write_text(
                json.dumps(contenu, ensure_ascii=False, indent=2), encoding="utf-8"
            )
            # Remplacement atomique : le fichier n'est jamais à moitié écrit.
            _remplacer(temporaire, self._fichier)
        except OSError as erreur:
            raise PersistanceError(f"Impossible d'enregistrer : {self._fichier}") from erreur


def _remplacer(source: Path, cible: Path) -> None:
    """Remplace la cible ; réessaie si Windows la verrouille un instant (antivirus)."""
    for attente in _ATTENTES:
        try:
            os.replace(source, cible)
            return
        except PermissionError:
            time.sleep(attente)
    os.replace(source, cible)


def _ecrire_user(u: User) -> dict[str, Any]:
    return {
        "id": u.id,
        "nom": u.nom,
        "prenom": u.prenom,
        "email": u.email,
        "telephone": u.telephone,
        "adresse": u.adresse,
        "date_naissance": u.date_naissance.isoformat(),
        "mot_de_passe_hash": u.mot_de_passe_hash,
        "admin": u.admin,
        "echecs_connexion": u.echecs_connexion,
        "bloque_jusqu_a": u.bloque_jusqu_a.isoformat() if u.bloque_jusqu_a else None,
    }


def _lire_user(d: dict[str, Any]) -> User:
    blocage = d["bloque_jusqu_a"]
    return User(
        **{
            **d,
            "date_naissance": date.fromisoformat(d["date_naissance"]),
            "bloque_jusqu_a": datetime.fromisoformat(blocage) if blocage else None,
        }
    )


def _ecrire_compte(c: CompteBancaire) -> dict[str, Any]:
    return {
        "id": c.id,
        "proprietaire_id": c.proprietaire_id,
        "iban": c.iban,
        "type": c.type,
        "solde": str(c.solde),
        "statut": c.statut.value,
        "date_creation": c.date_creation.isoformat(),
    }


def _lire_compte(d: dict[str, Any]) -> CompteBancaire:
    return CompteBancaire.creer(
        d["type"],
        d["id"],
        d["proprietaire_id"],
        d["iban"],
        datetime.fromisoformat(d["date_creation"]),
        Decimal(d["solde"]),
        StatutCompte(d["statut"]),
    )


def _ecrire_transaction(t: Transaction) -> dict[str, Any]:
    return {
        "id": t.id,
        "compte_source_id": t.compte_source_id,
        "compte_destinataire_id": t.compte_destinataire_id,
        "type": t.type.value,
        "montant": str(t.montant),
        "libelle": t.libelle,
        "date": t.date.isoformat(),
        "reference_id": t.reference_id,
    }


def _lire_transaction(d: dict[str, Any]) -> Transaction:
    return Transaction(
        **{
            **d,
            "type": TypeTransaction(d["type"]),
            "montant": Decimal(d["montant"]),
            "date": datetime.fromisoformat(d["date"]),
        }
    )
