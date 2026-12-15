"""Espace administrateur : affichage et saisie."""

import tkinter as tk
from collections.abc import Callable
from tkinter import ttk

from kampusbank.ihm.vues.accueil import CHAMPS_PERSONNELS, carte_profil
from kampusbank.ihm.vues.client import COLONNE_COMPTE, COLONNE_SOLDE, COLONNE_STATUT, Actions
from kampusbank.ihm.vues.composants import (
    Avis,
    Details,
    Fenetre,
    Formulaire,
    Indicateurs,
    Menu,
    Vue,
    barre_filtres,
    bouton,
    carte,
)
from kampusbank.ihm.vues.style import px
from kampusbank.ihm.vues.tableau import Colonne, Tableau
from kampusbank.ihm.vues.visuels import PETITE_CARTE, CarteCompte, FicheCompte, Repartition

LARGEUR_PANNEAU = 230
COLONNES_CLIENTS = (
    Colonne("Client", 280, poids=1),
    Colonne("Téléphone", 130),
    Colonne("Comptes", 90, a_droite=True),
)
COLONNES_COMPTES = (
    Colonne("Titulaire", 200, poids=1), COLONNE_COMPTE, COLONNE_STATUT, COLONNE_SOLDE,
)
COLONNES_OPERATIONS = (
    Colonne("Opération", 240, poids=1),
    Colonne("Comptes", 302),
    Colonne("Montant", 106, a_droite=True),
)


class VueAdmin(Vue):
    """Fenêtre principale de l'administrateur."""

    def __init__(self, parent: tk.Misc, actions: Actions) -> None:
        super().__init__(parent)
        self._actions = actions
        self._espace = px(self, 16)
        self.menu = Menu(self, actions["deconnexion"])
        self.menu.bind("<<PageChangee>>", lambda _evenement: self.effacer_messages())
        self.menu.pack(fill="both", expand=True)
        self._creer_clients()
        self._creer_comptes()
        self._creer_statistiques()
        profil = self.menu.ajouter(
            "Mon profil", "Vos coordonnées et votre mot de passe.", "personne"
        )
        self.profil = carte_profil(profil, actions["profil"])

    # --- clients ---

    def _creer_clients(self) -> None:
        page = self.menu.ajouter(
            "Clients", "Recherchez un client, puis sélectionnez-le pour agir.", "clients"
        )
        recherche = barre_filtres(page)
        recherche.pack(fill="x", pady=(0, self._espace))
        recherche.columnconfigure(0, weight=1)
        self.recherche = Formulaire(
            recherche,
            {"nom": "Nom", "email": "Email", "numero": "Numéro de compte (IBAN)"},
            colonnes=3,
            largeur=14,
        )
        self.recherche.grid(row=0, column=0, sticky="ew")
        self.recherche.valider_avec_entree(self._actions["rechercher"])
        # Les boutons s'alignent sur les champs, pas sur leurs libellés.
        marge = (0, px(self, 12))
        bouton(recherche, "Rechercher", self._actions["rechercher"], image="recherche").grid(
            row=0, column=1, sticky="s", padx=(self._espace, px(self, 8)), pady=marge
        )
        bouton(
            recherche, "Tout afficher", self._actions["tous_clients"], "Discret.TButton"
        ).grid(row=0, column=2, sticky="s", pady=marge)

        self._fiche = carte(page)
        self._fiche.pack(side="right", fill="y", padx=(self._espace, 0))
        self.nom_client = ttk.Label(
            self._fiche, style="Section.TLabel", wraplength=px(self, LARGEUR_PANNEAU)
        )
        self.nom_client.pack(anchor="w", pady=(0, px(self, 8)))
        self.detail_client = Details(self._fiche, LARGEUR_PANNEAU)
        self.detail_client.pack(fill="x")
        ttk.Frame(self._fiche, style="Blanc.TFrame", width=px(self, LARGEUR_PANNEAU)).pack()
        for texte, action, style, image in (
            ("Supprimer", "supprimer_client", "Danger.TButton", "poubelle"),
            ("Modifier", "modifier_client", "Discret.TButton", "crayon"),
            ("Voir ses comptes", "comptes_client", "Discret.TButton", "carte"),
        ):
            bouton(self._fiche, texte, self._actions[action], style, image).pack(
                side="bottom", fill="x", pady=(px(self, 6), 0)
            )
        liste = carte(page)
        liste.pack(side="left", fill="both", expand=True)
        self.clients = Tableau(
            liste, COLONNES_CLIENTS, "Aucun client ne correspond à cette recherche.",
            self._actions["choisir_client"],
        )
        self.clients.pack(fill="both", expand=True)

    def montrer_client(self, nom: str, renseignements: dict[str, str]) -> None:
        """Affiche le client sélectionné, ou rien si la liste est vide."""
        if not nom:
            self._fiche.pack_forget()
            return
        if not self._fiche.winfo_manager():
            self._fiche.pack(
                side="right", fill="y", padx=(self._espace, 0), before=self.clients.master
            )
        self.nom_client.configure(text=nom)
        self.detail_client.definir(renseignements)

    # --- comptes ---

    def _creer_comptes(self) -> None:
        page = self.menu.ajouter("Comptes", "Sélectionnez un compte pour agir.", "carte")
        self._titre_comptes = page.titre
        self._tous: ttk.Button = bouton(
            page.actions, "Tous les comptes", self._actions["tous_comptes"],
            "PageDiscret.TButton",
        )
        page_comptes = ttk.Frame(page)
        page_comptes.pack(fill="both", expand=True)
        page_comptes.columnconfigure(0, weight=1)
        page_comptes.rowconfigure(0, weight=1)
        liste = carte(page_comptes)
        liste.grid(row=0, column=0, columnspan=2, sticky="nsew", pady=(0, self._espace))
        self.comptes = Tableau(
            liste, COLONNES_COMPTES, "Ce client n'a aucun compte.",
            self._actions["choisir_compte"],
        )
        self.comptes.pack(fill="both", expand=True)

        operations = carte(page_comptes, "Historique du compte")
        operations.grid(row=1, column=0, sticky="nsew")
        self.historique = Tableau(
            operations, COLONNES_OPERATIONS, "Ce compte n'a aucune opération."
        )
        self.historique.pack(fill="both", expand=True)
        panneau = carte(page_comptes)
        panneau.grid(row=1, column=1, sticky="ns", padx=(self._espace, 0))
        self.carte_compte = CarteCompte(panneau, PETITE_CARTE)
        self.carte_compte.pack(pady=(0, px(self, 6)))
        self._gestion = ttk.Frame(panneau, style="Blanc.TFrame")
        self._gestion.pack(fill="x")
        self._bloquer, self._debloquer, self._annuler = (
            bouton(self._gestion, texte, self._actions[action], style, image)
            for texte, action, style, image in (
                ("Bloquer", "bloquer", "Discret.TButton", "cadenas"),
                ("Débloquer", "debloquer", "Discret.TButton", "valide"),
                ("Annuler la dernière\nopération", "annuler", "Danger.TButton", "annuler"),
            )
        )

    def montrer_compte(self, fiche: FicheCompte | None, bloque: bool, cloture: bool) -> None:
        """Affiche le compte sélectionné et les actions possibles."""
        self.carte_compte.definir(fiche)
        for ancien in (self._bloquer, self._debloquer, self._annuler):
            ancien.pack_forget()
        if fiche is None or cloture:
            return
        for choix in (self._debloquer if bloque else self._bloquer, self._annuler):
            choix.pack(fill="x", pady=(px(self, 6), 0))

    def montrer_filtre(self, client: str) -> None:
        """Indique de qui viennent les comptes affichés ; vide pour tous."""
        self._titre_comptes.configure(text=f"Comptes de {client}" if client else "Comptes")
        if client:
            self._tous.pack()
        else:
            self._tous.pack_forget()

    # --- statistiques ---

    def _creer_statistiques(self) -> None:
        page = self.menu.ajouter("Statistiques", "L'activité de la banque.", "barres")
        self.statistiques = Indicateurs(
            page,
            {"Clients": "clients", "Comptes ouverts": "carte",
             "Somme totale des dépôts": "depot"},
        )
        self.statistiques.pack(fill="x", pady=(0, self._espace))
        bloc = carte(page, "Comptes ouverts par type")
        bloc.pack(fill="x")
        self.repartition = Repartition(bloc)
        self.repartition.pack(fill="x")


class DialogueClient(Fenetre):
    """Fenêtre de modification d'un client."""

    def __init__(
        self,
        parent: tk.Misc,
        valeurs: dict[str, str],
        enregistrer: Callable[[], None],
    ) -> None:
        super().__init__(parent, "Modifier le client")
        self.formulaire = Formulaire(self, CHAMPS_PERSONNELS, colonnes=2, largeur=26)
        self.formulaire.remplir(valeurs)
        self.formulaire.pack(pady=(px(self, 12), 0))
        self.formulaire.valider_avec_entree(enregistrer)
        boutons = ttk.Frame(self, style="Blanc.TFrame")
        self._avis = Avis(self, lambda: self._avis.pack(
            fill="x", pady=(0, px(self, 12)), before=boutons
        ))
        boutons.pack(anchor="e", pady=(px(self, 4), 0))
        bouton(boutons, "Annuler", self.destroy, "Discret.TButton").pack(
            side="left", padx=(0, px(self, 8))
        )
        bouton(boutons, "Enregistrer", enregistrer).pack(side="left")
        self.ouvrir()
        self.formulaire.placer_curseur()

    def afficher_erreur(self, message: str) -> None:
        """Affiche une erreur dans la fenêtre."""
        self._avis.montrer(message, erreur=True)

    def effacer_messages(self) -> None:
        """Retire l'erreur précédente."""
        self._avis.cacher()
