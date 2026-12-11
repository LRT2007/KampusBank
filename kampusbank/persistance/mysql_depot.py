"""Persistance MySQL / MariaDB avec PyMySQL (option)."""

from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any

import pymysql
from pymysql.cursors import DictCursor

from kampusbank.domaine.compte import CompteBancaire, StatutCompte
from kampusbank.domaine.exceptions import PersistanceError
from kampusbank.domaine.transaction import Transaction, TypeTransaction
from kampusbank.domaine.user import User
from kampusbank.persistance.depot import Depot


class DepotMySQL(Depot):
    """Implémentation du dépôt sur une base créée par sql/schema.sql."""

    def __init__(self, hote: str, port: int, utilisateur: str, mot_de_passe: str,
                 base: str) -> None:
        try:
            self._connexion = pymysql.connect(
                host=hote, port=port, user=utilisateur, password=mot_de_passe,
                database=base, charset="utf8mb4", cursorclass=DictCursor, autocommit=True,
            )
        except pymysql.MySQLError as erreur:
            raise PersistanceError(f"Connexion MySQL impossible : {erreur}") from erreur
        self._profondeur = 0

    def fermer(self) -> None:
        """Ferme la session ou la connexion."""
        self._connexion.close()

    def _executer(self, requete: str, parametres: tuple[Any, ...] = ()) -> list[dict[str, Any]]:
        try:
            if self._profondeur == 0 and not self._connexion.open:
                self._connexion.connect()
            with self._connexion.cursor() as curseur:
                curseur.execute(requete, parametres)
                return list(curseur.fetchall())
        except pymysql.MySQLError as erreur:
            raise PersistanceError(f"Erreur MySQL : {erreur}") from erreur

    @contextmanager
    def unite_de_travail(self) -> Iterator[None]:
        """Valide tout le bloc ou annule tout."""
        if self._profondeur == 0:
            self._executer("START TRANSACTION")
        self._profondeur += 1
        try:
            yield
        except BaseException:
            self._profondeur -= 1
            if self._profondeur == 0:
                self._connexion.rollback()
            raise
        self._profondeur -= 1
        if self._profondeur == 0:
            self._connexion.commit()

    def prochain_id(self, nom: str) -> int:
        """Réserve un nouvel identifiant."""
        self._executer(
            "INSERT INTO sequences (nom, valeur) VALUES (%s, LAST_INSERT_ID(1)) "
            "ON DUPLICATE KEY UPDATE valeur = LAST_INSERT_ID(valeur + 1)",
            (nom,),
        )
        return int(self._executer("SELECT LAST_INSERT_ID() AS id")[0]["id"])

    def sauver_user(self, user: User) -> None:
        """Crée ou met à jour un utilisateur."""
        self._executer(
            "INSERT INTO users (id, nom, prenom, email, telephone, adresse, date_naissance, "
            "mot_de_passe_hash, admin, echecs_connexion, bloque_jusqu_a) "
            "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) "
            "ON DUPLICATE KEY UPDATE nom=VALUES(nom), prenom=VALUES(prenom), "
            "email=VALUES(email), telephone=VALUES(telephone), adresse=VALUES(adresse), "
            "date_naissance=VALUES(date_naissance), "
            "mot_de_passe_hash=VALUES(mot_de_passe_hash), admin=VALUES(admin), "
            "echecs_connexion=VALUES(echecs_connexion), bloque_jusqu_a=VALUES(bloque_jusqu_a)",
            (user.id, user.nom, user.prenom, user.email, user.telephone, user.adresse,
             user.date_naissance, user.mot_de_passe_hash, user.admin, user.echecs_connexion,
             user.bloque_jusqu_a),
        )

    def users(self) -> list[User]:
        """Liste tous les utilisateurs."""
        lignes = self._executer("SELECT * FROM users ORDER BY id")
        return [User(**{**ligne, "admin": bool(ligne["admin"])}) for ligne in lignes]

    def supprimer_user(self, user_id: int) -> None:
        """Supprime un utilisateur."""
        self._executer("DELETE FROM users WHERE id=%s", (user_id,))

    def sauver_compte(self, compte: CompteBancaire) -> None:
        """Crée ou met à jour un compte."""
        self._executer(
            "INSERT INTO comptes_bancaires (id, proprietaire_id, iban, type, solde, statut, "
            "date_creation) VALUES (%s,%s,%s,%s,%s,%s,%s) "
            "ON DUPLICATE KEY UPDATE solde=VALUES(solde), statut=VALUES(statut)",
            (compte.id, compte.proprietaire_id, compte.iban, compte.type, compte.solde,
             compte.statut.value, compte.date_creation),
        )

    def comptes(self) -> list[CompteBancaire]:
        """Liste tous les comptes."""
        return [
            CompteBancaire.creer(
                d["type"], d["id"], d["proprietaire_id"], d["iban"], d["date_creation"],
                d["solde"], StatutCompte(d["statut"]),
            )
            for d in self._executer("SELECT * FROM comptes_bancaires ORDER BY id")
        ]

    def supprimer_compte(self, compte_id: int) -> None:
        """Supprime un compte."""
        self._executer("DELETE FROM comptes_bancaires WHERE id=%s", (compte_id,))

    def ajouter_transaction(self, transaction: Transaction) -> None:
        """Ajoute une ligne à l'historique."""
        t = transaction
        self._executer(
            "INSERT INTO transactions (id, compte_source_id, compte_destinataire_id, type, "
            "montant, libelle, date, reference_id) VALUES (%s,%s,%s,%s,%s,%s,%s,%s)",
            (t.id, t.compte_source_id, t.compte_destinataire_id, t.type.value, t.montant,
             t.libelle, t.date, t.reference_id),
        )

    def transactions(self) -> list[Transaction]:
        """Historique par ordre chronologique."""
        return [
            Transaction(**{**d, "type": TypeTransaction(d["type"])})
            for d in self._executer("SELECT * FROM transactions ORDER BY date, id")
        ]
