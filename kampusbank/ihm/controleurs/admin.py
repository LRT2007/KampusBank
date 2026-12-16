"""Contrôleur de l'espace administrateur."""

import tkinter as tk
from collections.abc import Callable
from decimal import Decimal
from functools import partial

from kampusbank.config.assemblage import Services
from kampusbank.domaine.compte import StatutCompte
from kampusbank.domaine.exceptions import ValidationError
from kampusbank.domaine.montants import euros
from kampusbank.domaine.user import User
from kampusbank.domaine.validation import SaisiePersonnelle
from kampusbank.ihm.controleurs.base import (
    cellules_compte,
    enregistrer_profil,
    fiche_compte,
    ligne_operation,
    proteger,
    valeurs_personnelles,
)
from kampusbank.ihm.vues.admin import DialogueClient, VueAdmin
from kampusbank.ihm.vues.graphiques import BarresMois, Part, PointSolde
from kampusbank.ihm.vues.style import BLEU
from kampusbank.ihm.vues.tableau import Cellule
from kampusbank.ihm.vues.visuels import COULEURS_COMPTES


def _selection(identifiant: int | None, quoi: str) -> int:
    if identifiant is None:
        raise ValidationError(f"Veuillez d'abord sélectionner un {quoi}.")
    return identifiant


def _initiales(user: User) -> str:
    return (user.prenom[:1] + user.nom[:1]).upper()


class ControleurAdmin:
    """Relie la vue administrateur aux services."""

    def __init__(
        self, parent: tk.Misc, services: Services, deconnecter: Callable[[], None]
    ) -> None:
        self._services = services
        self._admin = services.administration
        self._utilisateurs = services.utilisateurs
        self._types = services.comptes.types_disponibles()
        self._client_filtre: int | None = None
        actions: dict[str, Callable[[], None]] = {
            "deconnexion": deconnecter,
            "choisir_client": self._choisir_client,
            "choisir_compte": self._choisir_compte,
        }
        for nom in ("rechercher", "tous_clients", "comptes_client", "modifier_client",
                    "supprimer_client", "tous_comptes", "bloquer", "debloquer", "annuler",
                    "profil"):
            actions[nom] = self._action(getattr(self, f"_{nom}"))
        for nom in ("liste_clients", "fiche_client", "liste_comptes", "releve", "rapport"):
            actions[nom] = self._action(partial(self._exporter, nom))
        self.vue = VueAdmin(parent, actions)
        self._tous_clients()
        self._rafraichir_comptes()
        self._remplir_profil()

    def _action(self, methode: Callable[[], None]) -> Callable[[], None]:
        def executer() -> None:
            proteger(self.vue, methode)

        return executer

    def _exporter(self, document: str) -> None:
        # Import tardif : la bibliothèque PDF met plus d'une seconde à se charger.
        from kampusbank.ihm.controleurs.export import ExportAdmin

        self.vue.configure(cursor="watch")
        self.vue.update_idletasks()
        try:
            ExportAdmin(self._services, self.vue).exporter(document)
        finally:
            self.vue.configure(cursor="")

    # --- profil ---

    def _remplir_profil(self) -> None:
        user = self._utilisateurs.profil()
        self.vue.menu.identifier(user.nom_complet, "Administrateur")
        self.vue.profil.remplir(valeurs_personnelles(user))

    def _profil(self) -> None:
        enregistrer_profil(self.vue.profil, self._utilisateurs)
        self._remplir_profil()
        self.vue.afficher_info("Profil mis à jour.")

    # --- clients ---

    def _client_choisi(self) -> int:
        return _selection(self.vue.clients.selection(), "client")

    def _afficher_clients(self, clients: list[User]) -> None:
        ouverts = [c.proprietaire_id for c in self._admin.comptes() if not c.est_cloture]
        self.vue.clients.remplir([
            (
                u.id,
                (
                    Cellule(u.nom_complet, u.email, symbole=_initiales(u)),
                    Cellule(u.telephone),
                    Cellule(str(ouverts.count(u.id))),
                ),
            )
            for u in clients
        ])

    def _choisir_client(self) -> None:
        client_id = self.vue.clients.selection()
        if client_id is None:
            self.vue.montrer_client("", {})
            return
        user = self._admin.client(client_id)
        v = valeurs_personnelles(user)
        self.vue.montrer_client(user.nom_complet, {
            "Email": v["email"],
            "Adresse": v["adresse"],
            "Date de naissance": v["date_naissance"],
        })

    def _rechercher(self) -> None:
        self._afficher_clients(self._admin.rechercher(**self.vue.recherche.valeurs()))

    def _tous_clients(self) -> None:
        self.vue.recherche.vider()
        self._afficher_clients(self._admin.clients())

    def _comptes_client(self) -> None:
        self._client_filtre = self._client_choisi()
        self._rafraichir_comptes()
        self.vue.menu.montrer("Comptes")

    def _modifier_client(self) -> None:
        client_id = self._client_choisi()

        def enregistrer() -> None:
            def action() -> None:
                self._admin.modifier_client(
                    client_id, SaisiePersonnelle(**dialogue.formulaire.valeurs())
                )

            if proteger(dialogue, action):
                dialogue.destroy()
                self._tous_clients()
                self._rafraichir_comptes()
                self.vue.afficher_info("Client modifié.")

        dialogue = DialogueClient(
            self.vue, valeurs_personnelles(self._admin.client(client_id)), enregistrer
        )

    def _supprimer_client(self) -> None:
        client_id = self._client_choisi()
        nom = self._admin.client(client_id).nom_complet
        if self.vue.confirmer(
            f"Supprimer {nom} ?",
            "Le client et ses comptes seront supprimés définitivement. "
            "Tous ses comptes doivent être vides.",
            "Supprimer le client",
        ):
            self._admin.supprimer_client(client_id)
            self._client_filtre = None
            self._tous_clients()
            self._rafraichir_comptes()
            self.vue.afficher_info("Client supprimé.")

    # --- comptes ---

    def _compte_choisi(self) -> int:
        return _selection(self.vue.comptes.selection(), "compte")

    def _rafraichir_comptes(self) -> None:
        clients = {u.id: u for u in self._admin.clients()}
        filtre = self._client_filtre
        comptes = (
            self._admin.comptes() if filtre is None else self._admin.comptes_du_client(filtre)
        )
        self.vue.montrer_filtre("" if filtre is None else clients[filtre].nom_complet)
        self.vue.comptes.remplir([
            (c.id, (self._cellule_titulaire(clients.get(c.proprietaire_id)), *cellules_compte(c)))
            for c in comptes
        ])
        self._rafraichir_statistiques()

    @staticmethod
    def _cellule_titulaire(user: User | None) -> Cellule:
        if user is None:
            return Cellule("?")
        return Cellule(user.nom_complet, symbole=_initiales(user))

    def _choisir_compte(self) -> None:
        compte_id = self.vue.comptes.selection()
        if compte_id is None:
            self.vue.montrer_compte(None, bloque=False, cloture=False)
            self.vue.historique.remplir([])
            return
        compte = self._admin.compte(compte_id)
        self.vue.montrer_compte(
            fiche_compte(compte),
            bloque=compte.statut is StatutCompte.BLOQUE,
            cloture=compte.est_cloture,
        )
        ibans = {c.id: c.iban for c in self._admin.comptes()}
        self.vue.historique.remplir([
            (t.id, ligne_operation(t, ibans, {compte_id}))
            for t in self._admin.historique_compte(compte_id)
        ])

    def _tous_comptes(self) -> None:
        self._client_filtre = None
        self._rafraichir_comptes()

    def _bloquer(self) -> None:
        self._admin.bloquer(self._compte_choisi())
        self._rafraichir_comptes()
        self.vue.afficher_info("Compte bloqué : il refuse désormais toute opération.")

    def _debloquer(self) -> None:
        self._admin.debloquer(self._compte_choisi())
        self._rafraichir_comptes()
        self.vue.afficher_info("Compte débloqué.")

    def _annuler(self) -> None:
        compte_id = self._compte_choisi()
        if self.vue.confirmer(
            "Annuler la dernière opération ?",
            "L'argent retournera sur son compte d'origine et l'annulation apparaîtra dans "
            "l'historique.",
            "Annuler l'opération",
        ):
            self._admin.annuler_derniere_operation(compte_id)
            self._rafraichir_comptes()
            self.vue.afficher_info("Opération annulée.")

    # --- statistiques ---

    def _rafraichir_statistiques(self) -> None:
        s = self._admin.statistiques()
        self.vue.statistiques.definir(
            str(s.nombre_clients), str(s.nombre_comptes), euros(s.total_soldes),
            euros(s.total_depots),
        )
        activite = self._services.statistiques.activite()
        self.vue.barres.definir([
            BarresMois(f"{m.debut:%m/%Y}", m.depots, m.retraits) for m in activite.mois
        ])
        self.vue.courbe.definir([
            PointSolde(f"{jour:%d/%m/%Y}", "Total des soldes", total)
            for jour, total in activite.totaux
        ])
        self.vue.types.definir([
            Part(self._types[t.code], Decimal(t.nombre), str(t.nombre), euros(t.solde),
                 COULEURS_COMPTES[t.code])
            for t in activite.types
        ])
        self.vue.gros_soldes.definir([
            Part(client.nom_complet, solde, euros(solde), "", BLEU)
            for client, solde in activite.clients
        ])
