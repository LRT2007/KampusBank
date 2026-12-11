"""Espace client : onglets d'affichage et de saisie."""

import tkinter as tk
from collections.abc import Callable
from tkinter import ttk

from kampusbank.ihm.vues.accueil import CHAMPS_PERSONNELS
from kampusbank.ihm.vues.composants import Formulaire, Liste, Tableau, Vue, barre_boutons

COLONNES_COMPTES = {"Type": 130, "IBAN": 300, "Solde": 110, "Statut": 80, "Créé le": 100}
COLONNES_HISTORIQUE = {
    "Date": 130, "Type": 130, "Montant": 100, "Source": 270, "Destinataire": 270, "Libellé": 180,
}


class VueClient(Vue):
    """Fenêtre principale d'un client connecté."""

    def __init__(self, parent: tk.Misc, actions: dict[str, Callable[[], None]]) -> None:
        super().__init__(parent)
        entete = ttk.Frame(self)
        entete.pack(fill="x")
        self.titre = ttk.Label(entete, style="Titre.TLabel")
        self.titre.pack(side="left")
        ttk.Button(entete, text="Déconnexion", command=actions["deconnexion"]).pack(side="right")
        onglets = ttk.Notebook(self)
        onglets.pack(fill="both", expand=True, pady=(10, 0))

        def onglet(nom: str) -> ttk.Frame:
            cadre = ttk.Frame(onglets, padding=12)
            onglets.add(cadre, text=nom)
            return cadre

        bord = onglet("Tableau de bord")
        self.informations = ttk.Label(bord, justify="left")
        self.informations.pack(anchor="w", pady=(0, 10))
        self.resume = Tableau(bord, COLONNES_COMPTES)
        self.resume.pack(fill="both", expand=True)

        comptes = onglet("Mes comptes")
        self.comptes = Tableau(comptes, COLONNES_COMPTES)
        self.comptes.pack(fill="both", expand=True)
        barre_boutons(
            comptes,
            {"Voir le détail": actions["detail"], "Supprimer": actions["supprimer"]},
        ).pack(anchor="w", pady=8)
        ouverture = ttk.Frame(comptes)
        ouverture.pack(anchor="w")
        self.type_compte = Liste(ouverture, 20)
        self.type_compte.pack(side="left", padx=(0, 8))
        ttk.Button(ouverture, text="Ouvrir ce compte", command=actions["ouvrir"]).pack(side="left")

        operations = onglet("Opérations")
        self.source = Liste(operations, 60)
        self.destinataire = Liste(operations, 60)
        self.saisie = Formulaire(
            operations,
            {"montant": "Montant (€)", "libelle": "Libellé", "iban": "IBAN du bénéficiaire"},
        )
        ttk.Label(operations, text="Compte (source)").pack(anchor="w")
        self.source.pack(anchor="w", pady=(0, 8))
        self.saisie.pack(anchor="w")
        ttk.Label(operations, text="Compte destinataire (virement interne)").pack(
            anchor="w", pady=(8, 0)
        )
        self.destinataire.pack(anchor="w")
        barre_boutons(
            operations,
            {
                "Déposer": actions["deposer"],
                "Retirer": actions["retirer"],
                "Virer entre mes comptes": actions["virer"],
                "Virer vers cet IBAN": actions["virer_iban"],
            },
        ).pack(anchor="w", pady=14)

        historique = onglet("Historique")
        filtres = ttk.Frame(historique)
        filtres.pack(fill="x")
        self.filtre_compte = Liste(filtres, 45)
        self.filtre_type = Liste(filtres, 18)
        self.filtre_compte.grid(row=0, column=0, columnspan=2, sticky="w")
        self.filtre_type.grid(row=0, column=2, padx=8)
        self.periode = Formulaire(
            historique, {"debut": "Du (JJ/MM/AAAA)", "fin": "Au (JJ/MM/AAAA)"}
        )
        self.periode.pack(anchor="w", pady=6)
        ttk.Button(historique, text="Filtrer", command=actions["filtrer"]).pack(anchor="w")
        self.historique = Tableau(historique, COLONNES_HISTORIQUE)
        self.historique.pack(fill="both", expand=True, pady=(8, 0))

        profil = onglet("Profil")
        self.profil = Formulaire(
            profil,
            {**CHAMPS_PERSONNELS, "mot_de_passe": "Nouveau mot de passe (facultatif)"},
            ("mot_de_passe",),
        )
        self.profil.pack(anchor="w")
        ttk.Button(profil, text="Enregistrer", command=actions["profil"]).pack(
            anchor="w", pady=12
        )
