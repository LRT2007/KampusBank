"""Espace administrateur : affichage et saisie."""

import tkinter as tk
from collections.abc import Callable
from tkinter import ttk

from kampusbank.ihm.vues.accueil import CHAMPS_PERSONNELS, carte_profil
from kampusbank.ihm.vues.client import COLONNES_HISTORIQUE
from kampusbank.ihm.vues.composants import (
    Formulaire,
    Indicateurs,
    Menu,
    Tableau,
    Vue,
    barre_boutons,
    carte,
)
from kampusbank.ihm.vues.style import BLANC


class VueAdmin(Vue):
    """Fenêtre principale de l'administrateur."""

    def __init__(self, parent: tk.Misc, actions: dict[str, Callable[[], None]]) -> None:
        super().__init__(parent)
        self.menu = Menu(self, actions["deconnexion"])
        self.menu.pack(fill="both", expand=True)
        self._creer_clients(actions)
        self._creer_comptes(actions)
        statistiques, _ = self.menu.ajouter("Statistiques", "L'activité de la banque.")
        self.statistiques = Indicateurs(
            statistiques, ("Clients", "Comptes ouverts", "Somme totale des dépôts")
        )
        self.statistiques.pack(fill="x")
        profil, _ = self.menu.ajouter("Mon profil", "Vos coordonnées et votre mot de passe.")
        self.profil = carte_profil(profil, actions["profil"])

    def _creer_clients(self, actions: dict[str, Callable[[], None]]) -> None:
        page, _ = self.menu.ajouter(
            "Clients", "Recherchez un client, puis sélectionnez-le pour agir."
        )
        recherche = carte(page)
        recherche.pack(fill="x", pady=(0, 14))
        self.recherche = Formulaire(
            recherche,
            {"nom": "Nom", "email": "Email", "numero": "Numéro de compte (IBAN)"},
            colonnes=3,
            largeur=20,
        )
        self.recherche.pack(fill="x")
        self.recherche.valider_avec_entree(actions["rechercher"])
        barre_boutons(
            recherche,
            {"Rechercher": actions["rechercher"], "Tout afficher": actions["tous_clients"]},
            "Rechercher",
        ).pack(anchor="w")
        liste = carte(page)
        liste.pack(fill="both", expand=True)
        barre_boutons(
            liste,
            {
                "Détail": actions["detail_client"],
                "Voir ses comptes": actions["comptes_client"],
                "Modifier": actions["modifier_client"],
                "Supprimer": actions["supprimer_client"],
            },
            danger="Supprimer",
        ).pack(side="bottom", anchor="w", pady=(12, 0))
        self.clients = Tableau(
            liste,
            {"Nom": 140, "Prénom": 140, "Email": 240, "Téléphone": 110},
            vide="Aucun client ne correspond.",
        )
        self.clients.pack(fill="both", expand=True)

    def _creer_comptes(self, actions: dict[str, Callable[[], None]]) -> None:
        page, _ = self.menu.ajouter("Comptes", "Sélectionnez un compte pour agir.")
        liste = carte(page)
        liste.pack(fill="both", expand=True, pady=(0, 14))
        barre_boutons(
            liste,
            {
                "Historique": actions["historique"],
                "Bloquer": actions["bloquer"],
                "Débloquer": actions["debloquer"],
                "Tous les comptes": actions["tous_comptes"],
                "Annuler la dernière opération": actions["annuler"],
            },
            principal="Historique",
            danger="Annuler la dernière opération",
        ).pack(side="bottom", anchor="w", pady=(12, 0))
        self.comptes = Tableau(
            liste, {"Propriétaire": 160, "Type": 120, "IBAN": 260, "Solde": 110, "Statut": 90}
        )
        self.comptes.pack(fill="both", expand=True)
        operations = carte(page, "Historique du compte")
        operations.pack(fill="both", expand=True)
        self.historique = Tableau(
            operations,
            COLONNES_HISTORIQUE,
            4,
            "Sélectionnez un compte, puis cliquez sur « Historique ».",
        )
        self.historique.remplir([])
        self.historique.pack(fill="both", expand=True)

    def montrer_comptes(self) -> None:
        """Affiche la page des comptes."""
        self.menu.montrer("Comptes")


class DialogueClient(tk.Toplevel):
    """Fenêtre de modification d'un client."""

    def __init__(
        self,
        parent: tk.Misc,
        valeurs: dict[str, str],
        enregistrer: Callable[[dict[str, str]], bool],
    ) -> None:
        super().__init__(parent, background=BLANC, padx=22, pady=18)
        self.title("Modifier le client")
        self.transient(parent.winfo_toplevel())
        ttk.Label(self, text="Modifier le client", style="CarteTitre.TLabel").pack(
            anchor="w", pady=(0, 10)
        )
        formulaire = Formulaire(self, CHAMPS_PERSONNELS, colonnes=2, largeur=30)
        formulaire.remplir(valeurs)
        formulaire.pack()

        def valider() -> None:
            if enregistrer(formulaire.valeurs()):
                self.destroy()

        barre_boutons(
            self, {"Enregistrer": valider, "Annuler": self.destroy}, "Enregistrer"
        ).pack(anchor="w", pady=(8, 0))
