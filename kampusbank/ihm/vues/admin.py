"""Espace administrateur : affichage et saisie."""

import tkinter as tk
from collections.abc import Callable
from tkinter import ttk

from kampusbank.ihm.vues.accueil import CHAMPS_PERSONNELS
from kampusbank.ihm.vues.client import COLONNES_HISTORIQUE
from kampusbank.ihm.vues.composants import Formulaire, Tableau, Vue, barre_boutons


class VueAdmin(Vue):
    """Fenêtre principale de l'administrateur."""

    def __init__(self, parent: tk.Misc, actions: dict[str, Callable[[], None]]) -> None:
        super().__init__(parent)
        entete = ttk.Frame(self)
        entete.pack(fill="x")
        ttk.Label(entete, text="Administration", style="Titre.TLabel").pack(side="left")
        ttk.Button(entete, text="Déconnexion", command=actions["deconnexion"]).pack(side="right")
        self.onglets = ttk.Notebook(self)
        self.onglets.pack(fill="both", expand=True, pady=(10, 0))

        clients = ttk.Frame(self.onglets, padding=12)
        self.onglets.add(clients, text="Clients")
        self.recherche = Formulaire(
            clients, {"nom": "Nom", "email": "Email", "numero": "Numéro de compte (IBAN)"}
        )
        self.recherche.pack(anchor="w")
        barre_boutons(
            clients,
            {"Rechercher": actions["rechercher"], "Tout afficher": actions["tous_clients"]},
        ).pack(anchor="w", pady=6)
        self.clients = Tableau(
            clients, {"Nom": 140, "Prénom": 140, "Email": 260, "Téléphone": 110}
        )
        self.clients.pack(fill="both", expand=True)
        barre_boutons(
            clients,
            {
                "Détail": actions["detail_client"],
                "Voir ses comptes": actions["comptes_client"],
                "Modifier": actions["modifier_client"],
                "Supprimer": actions["supprimer_client"],
            },
        ).pack(anchor="w", pady=(8, 0))

        self.onglet_comptes = ttk.Frame(self.onglets, padding=12)
        self.onglets.add(self.onglet_comptes, text="Comptes")
        self.comptes = Tableau(
            self.onglet_comptes,
            {"Propriétaire": 180, "Type": 130, "IBAN": 300, "Solde": 110, "Statut": 80},
        )
        self.comptes.pack(fill="both", expand=True)
        barre_boutons(
            self.onglet_comptes,
            {
                "Tous les comptes": actions["tous_comptes"],
                "Bloquer": actions["bloquer"],
                "Débloquer": actions["debloquer"],
                "Historique": actions["historique"],
                "Annuler la dernière opération": actions["annuler"],
            },
        ).pack(anchor="w", pady=8)
        self.historique = Tableau(self.onglet_comptes, COLONNES_HISTORIQUE, 7)
        self.historique.pack(fill="both", expand=True)

        statistiques = ttk.Frame(self.onglets, padding=12)
        self.onglets.add(statistiques, text="Statistiques")
        self.statistiques = ttk.Label(statistiques, font=("Segoe UI", 14), justify="left")
        self.statistiques.pack(anchor="w")

    def montrer_comptes(self) -> None:
        """Affiche l'onglet des comptes."""
        self.onglets.select(self.onglet_comptes)  # type: ignore[no-untyped-call]


class DialogueClient(tk.Toplevel):
    """Fenêtre de modification d'un client."""

    def __init__(
        self,
        parent: tk.Misc,
        valeurs: dict[str, str],
        enregistrer: Callable[[dict[str, str]], bool],
    ) -> None:
        super().__init__(parent)
        self.title("Modifier le client")
        formulaire = Formulaire(self, CHAMPS_PERSONNELS)
        formulaire.remplir(valeurs)
        formulaire.pack(padx=12, pady=12)

        def valider() -> None:
            if enregistrer(formulaire.valeurs()):
                self.destroy()

        barre_boutons(self, {"Enregistrer": valider, "Annuler": self.destroy}).pack(pady=(0, 12))
