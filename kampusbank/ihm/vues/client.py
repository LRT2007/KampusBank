"""Espace client : pages d'affichage et de saisie."""

import tkinter as tk
from collections.abc import Callable
from tkinter import ttk

from kampusbank.ihm.vues.accueil import carte_profil
from kampusbank.ihm.vues.composants import (
    Formulaire,
    Indicateurs,
    Liste,
    Menu,
    Tableau,
    Vue,
    barre_boutons,
    carte,
)

COLONNES_COMPTES = {"Type": 130, "IBAN": 260, "Solde": 110, "Statut": 90, "Créé le": 90}
COLONNES_HISTORIQUE = {
    "Date": 120, "Type": 100, "Montant": 90, "Libellé": 130, "Source": 235, "Destinataire": 235,
}
AUCUN_COMPTE = "Vous n'avez pas encore de compte."


class VueClient(Vue):
    """Fenêtre principale d'un client connecté."""

    def __init__(self, parent: tk.Misc, actions: dict[str, Callable[[], None]]) -> None:
        super().__init__(parent)
        self.menu = Menu(self, actions["deconnexion"])
        self.menu.pack(fill="both", expand=True)
        self._creer_tableau_de_bord()
        self._creer_comptes(actions)
        self._creer_operations(actions)
        self._creer_historique(actions)
        profil, _ = self.menu.ajouter("Profil", "Vos coordonnées et votre mot de passe.")
        self.profil = carte_profil(profil, actions["profil"])

    def _creer_tableau_de_bord(self) -> None:
        page, self.titre = self.menu.ajouter("Tableau de bord", "Voici l'état de vos comptes.")
        self.indicateurs = Indicateurs(page, ("Solde total", "Comptes", "Dernière opération"))
        self.indicateurs.pack(fill="x", pady=(0, 14))
        coordonnees = carte(page, "Mes informations")
        coordonnees.pack(side="bottom", fill="x", pady=(14, 0))
        self.informations = ttk.Label(coordonnees, style="Carte.TLabel", justify="left")
        self.informations.pack(anchor="w")
        comptes = carte(page, "Mes comptes")
        comptes.pack(fill="both", expand=True)
        self.resume = Tableau(comptes, COLONNES_COMPTES, 4, AUCUN_COMPTE)
        self.resume.pack(fill="both", expand=True)

    def _creer_comptes(self, actions: dict[str, Callable[[], None]]) -> None:
        page, _ = self.menu.ajouter(
            "Mes comptes", "Sélectionnez un compte pour voir son détail ou le supprimer."
        )
        ouverture = carte(page, "Ouvrir un compte")
        ouverture.pack(side="bottom", fill="x", pady=(14, 0))
        self.type_compte = Liste(ouverture, 24)
        self.type_compte.pack(side="left", padx=(0, 10))
        ttk.Button(ouverture, text="Ouvrir ce compte", command=actions["ouvrir"]).pack(
            side="left"
        )
        liste = carte(page)
        liste.pack(fill="both", expand=True)
        barre_boutons(
            liste,
            {"Voir le détail": actions["detail"], "Supprimer": actions["supprimer"]},
            danger="Supprimer",
        ).pack(side="bottom", anchor="w", pady=(12, 0))
        self.comptes = Tableau(liste, COLONNES_COMPTES, vide=AUCUN_COMPTE)
        self.comptes.pack(fill="both", expand=True)

    def _creer_operations(self, actions: dict[str, Callable[[], None]]) -> None:
        page, _ = self.menu.ajouter(
            "Opérations", "Indiquez le compte et le montant, puis choisissez l'opération."
        )
        operation = carte(page, "Compte et montant")
        operation.pack(fill="x", pady=(0, 14))
        ttk.Label(operation, text="Compte (source)", style="Champ.TLabel").pack(anchor="w")
        self.source = Liste(operation)
        self.source.pack(fill="x", pady=(2, 10))
        self.saisie = Formulaire(
            operation, {"montant": "Montant (€)", "libelle": "Libellé"}, colonnes=2
        )
        self.saisie.pack(fill="x")
        barre_boutons(
            operation, {"Déposer": actions["deposer"], "Retirer": actions["retirer"]}, "Déposer"
        ).pack(anchor="w", pady=(4, 0))

        virements = ttk.Frame(page)
        virements.pack(fill="x")
        virements.columnconfigure((0, 1), weight=1, uniform="virements")
        interne = carte(virements, "Virer vers un de mes comptes")
        interne.grid(row=0, column=0, sticky="nsew", padx=(0, 14))
        ttk.Label(interne, text="Compte destinataire", style="Champ.TLabel").pack(anchor="w")
        self.destinataire = Liste(interne)
        self.destinataire.pack(fill="x", pady=(2, 10))
        ttk.Button(interne, text="Virer entre mes comptes", command=actions["virer"]).pack(
            anchor="w", pady=(4, 0)
        )
        externe = carte(virements, "Virer vers un autre compte KampusBank")
        externe.grid(row=0, column=1, sticky="nsew")
        self.beneficiaire = Formulaire(externe, {"iban": "IBAN du bénéficiaire"})
        self.beneficiaire.pack(fill="x")
        ttk.Button(externe, text="Virer vers cet IBAN", command=actions["virer_iban"]).pack(
            anchor="w", pady=(4, 0)
        )

    def _creer_historique(self, actions: dict[str, Callable[[], None]]) -> None:
        page, _ = self.menu.ajouter(
            "Historique", "Vos opérations, à filtrer par compte, par type ou par période."
        )
        filtres = carte(page)
        filtres.pack(fill="x", pady=(0, 14))
        filtres.columnconfigure(0, weight=1)
        filtres.rowconfigure(1, weight=1)
        self.filtre_compte = Liste(filtres, 24)
        self.filtre_type = Liste(filtres, 14)
        for colonne, (texte, liste) in enumerate(
            (("Compte", self.filtre_compte), ("Type", self.filtre_type))
        ):
            ttk.Label(filtres, text=texte, style="Champ.TLabel").grid(
                row=0, column=colonne, sticky="w"
            )
            liste.grid(row=1, column=colonne, sticky="new", padx=(0, 16), pady=(2, 0))
        self.periode = Formulaire(
            filtres, {"debut": "Du (JJ/MM/AAAA)", "fin": "Au (JJ/MM/AAAA)"},
            colonnes=2, largeur=13,
        )
        self.periode.grid(row=0, column=2, rowspan=2, sticky="n")
        self.periode.valider_avec_entree(actions["filtrer"])
        ttk.Button(filtres, text="Filtrer", command=actions["filtrer"]).grid(
            row=1, column=3, sticky="n", padx=(16, 0), pady=(1, 0)
        )
        resultats = carte(page)
        resultats.pack(fill="both", expand=True)
        self.historique = Tableau(
            resultats, COLONNES_HISTORIQUE, vide="Aucune opération ne correspond."
        )
        self.historique.pack(fill="both", expand=True)
