"""Contrôleur de l'espace administrateur."""

import tkinter as tk
from collections.abc import Callable

from kampusbank.config.assemblage import Services
from kampusbank.domaine.compte import CompteBancaire
from kampusbank.domaine.exceptions import ValidationError
from kampusbank.domaine.montants import euros
from kampusbank.domaine.user import User
from kampusbank.domaine.validation import SaisiePersonnelle
from kampusbank.ihm.controleurs.base import (
    LIBELLES_STATUTS,
    enregistrer_profil,
    lignes_historique,
    proteger,
    valeurs_personnelles,
)
from kampusbank.ihm.vues.admin import DialogueClient, VueAdmin


def _selection(identifiant: int | None, quoi: str) -> int:
    if identifiant is None:
        raise ValidationError(f"Veuillez d'abord sélectionner un {quoi}.")
    return identifiant


class ControleurAdmin:
    """Relie la vue administrateur aux services."""

    def __init__(
        self, parent: tk.Misc, services: Services, deconnecter: Callable[[], None]
    ) -> None:
        self._admin = services.administration
        self._utilisateurs = services.utilisateurs
        self._client_filtre: int | None = None
        actions: dict[str, Callable[[], None]] = {"deconnexion": deconnecter}
        for nom in ("rechercher", "tous_clients", "detail_client", "comptes_client",
                    "modifier_client", "supprimer_client", "tous_comptes", "bloquer",
                    "debloquer", "historique", "annuler", "profil"):
            actions[nom] = self._action(getattr(self, f"_{nom}"))
        self.vue = VueAdmin(parent, actions)
        self._tous_clients()
        self._rafraichir_comptes()
        self._remplir_profil()

    def _remplir_profil(self) -> None:
        self.vue.profil.remplir(valeurs_personnelles(self._utilisateurs.profil()))

    def _profil(self) -> None:
        enregistrer_profil(self.vue.profil, self._utilisateurs)
        self._remplir_profil()
        self.vue.afficher_info("Profil mis à jour.")

    def _action(self, methode: Callable[[], None]) -> Callable[[], None]:
        def executer() -> None:
            proteger(self.vue, methode)

        return executer

    def _client_choisi(self) -> int:
        return _selection(self.vue.clients.selection(), "client")

    def _compte_choisi(self) -> int:
        return _selection(self.vue.comptes.selection(), "compte")

    def _afficher_clients(self, clients: list[User]) -> None:
        self.vue.clients.remplir(
            [(u.id, (u.nom, u.prenom, u.email, u.telephone)) for u in clients]
        )

    def _rafraichir_comptes(self) -> None:
        comptes: list[CompteBancaire] = (
            self._admin.comptes()
            if self._client_filtre is None
            else self._admin.comptes_du_client(self._client_filtre)
        )
        noms = {u.id: u.nom_complet for u in self._admin.clients()}
        self.vue.comptes.remplir(
            [
                (
                    c.id,
                    (noms.get(c.proprietaire_id, "?"), c.libelle_type, c.iban,
                     euros(c.solde), LIBELLES_STATUTS[c.statut]),
                )
                for c in comptes
            ]
        )
        s = self._admin.statistiques()
        self.vue.statistiques.definir(
            str(s.nombre_clients), str(s.nombre_comptes), euros(s.total_depots)
        )

    def _rechercher(self) -> None:
        self._afficher_clients(self._admin.rechercher(**self.vue.recherche.valeurs()))

    def _tous_clients(self) -> None:
        self.vue.recherche.vider()
        self._afficher_clients(self._admin.clients())

    def _detail_client(self) -> None:
        user = self._admin.client(self._client_choisi())
        comptes = "\n".join(
            f"• {c.libelle_type} {c.iban} : {euros(c.solde)} ({LIBELLES_STATUTS[c.statut]})"
            for c in self._admin.comptes_du_client(user.id)
        )
        v = valeurs_personnelles(user)
        self.vue.afficher_info(
            f"{user.nom_complet}\n{v['email']}\n{v['telephone']}\n{v['adresse']}\n"
            f"Né(e) le {v['date_naissance']}\n\n{comptes or 'Aucun compte'}"
        )

    def _comptes_client(self) -> None:
        self._client_filtre = self._client_choisi()
        self._rafraichir_comptes()
        self.vue.historique.remplir([])
        self.vue.montrer_comptes()

    def _modifier_client(self) -> None:
        client_id = self._client_choisi()

        def enregistrer(valeurs: dict[str, str]) -> bool:
            def action() -> None:
                self._admin.modifier_client(client_id, SaisiePersonnelle(**valeurs))
                self._tous_clients()
                self._rafraichir_comptes()

            return proteger(self.vue, action)

        DialogueClient(
            self.vue, valeurs_personnelles(self._admin.client(client_id)), enregistrer
        )

    def _supprimer_client(self) -> None:
        client_id = self._client_choisi()
        nom = self._admin.client(client_id).nom_complet
        if self.vue.confirmer(f"Supprimer définitivement {nom} et ses comptes ?"):
            self._admin.supprimer_client(client_id)
            self._client_filtre = None
            self._tous_clients()
            self._rafraichir_comptes()

    def _tous_comptes(self) -> None:
        self._client_filtre = None
        self._rafraichir_comptes()

    def _bloquer(self) -> None:
        self._admin.bloquer(self._compte_choisi())
        self._rafraichir_comptes()

    def _debloquer(self) -> None:
        self._admin.debloquer(self._compte_choisi())
        self._rafraichir_comptes()

    def _afficher_historique(self, compte_id: int) -> None:
        ibans = {c.id: c.iban for c in self._admin.comptes()}
        self.vue.historique.remplir(
            lignes_historique(self._admin.historique_compte(compte_id), ibans)
        )

    def _historique(self) -> None:
        self._afficher_historique(self._compte_choisi())

    def _annuler(self) -> None:
        compte_id = self._compte_choisi()
        if self.vue.confirmer("Annuler la dernière opération de ce compte ?"):
            self._admin.annuler_derniere_operation(compte_id)
            self._rafraichir_comptes()
            self._afficher_historique(compte_id)
            self.vue.afficher_info("Opération annulée.")
