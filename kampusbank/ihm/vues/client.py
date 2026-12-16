"""Espace client : pages d'affichage et de saisie."""

import tkinter as tk
from collections.abc import Callable
from tkinter import ttk

from kampusbank.ihm.vues.accueil import carte_profil
from kampusbank.ihm.vues.composants import (
    Avis,
    Details,
    Formulaire,
    Liste,
    Menu,
    Segments,
    Vue,
    barre_filtres,
    bouton,
    carte,
    entete_carte,
)
from kampusbank.ihm.vues.graphiques import CourbeSolde
from kampusbank.ihm.vues.style import px
from kampusbank.ihm.vues.tableau import Colonne, Tableau
from kampusbank.ihm.vues.visuels import (
    GRANDE_CARTE,
    CarteCompte,
    FicheCompte,
    RangeeComptes,
)

COLONNE_COMPTE = Colonne("Compte", 310, poids=1)
COLONNE_STATUT = Colonne("Statut", 100)
COLONNE_SOLDE = Colonne("Solde", 125, a_droite=True)
COLONNES_HISTORIQUE = (
    Colonne("Opération", 230, poids=1),
    Colonne("Date", 110),
    Colonne("Comptes", 310),
    Colonne("Montant", 130, a_droite=True),
)
COLONNES_DERNIERES = (
    Colonne("Opération", 200, poids=1),
    Colonne("Montant", 120, a_droite=True),
)
OPERATIONS = {"depot": "Dépôt", "retrait": "Retrait", "virement": "Virement"}
BOUTONS_OPERATIONS = {"depot": "Déposer", "retrait": "Retirer", "virement": "Virer"}
DESTINATIONS = {"interne": "Un de mes comptes", "externe": "Un autre compte KampusBank"}
Actions = dict[str, Callable[[], None]]


class VueClient(Vue):
    """Fenêtre principale d'un client connecté."""

    def __init__(
        self,
        parent: tk.Misc,
        actions: Actions,
        types_comptes: dict[str, str],
        types_operations: dict[str, str],
    ) -> None:
        super().__init__(parent)
        self._actions = actions
        self._espace = px(self, 16)
        self.menu = Menu(self, actions["deconnexion"])
        self.menu.bind("<<PageChangee>>", lambda _evenement: self.effacer_messages())
        self.menu.pack(fill="both", expand=True)
        self._creer_tableau_de_bord()
        self._creer_comptes(types_comptes)
        self._creer_operations()
        self._creer_historique(types_operations)
        profil = self.menu.ajouter(
            "Profil", "Vos coordonnées et votre mot de passe.", "personne"
        )
        self.profil = carte_profil(profil, actions["profil"])

    def avis_de_page(self) -> Avis | None:
        """Sur la page Opérations, les erreurs s'affichent au-dessus du bouton."""
        return self._avis if self.menu.page_visible() == "Opérations" else None

    # --- tableau de bord ---

    def _creer_tableau_de_bord(self) -> None:
        page = self.menu.ajouter("Tableau de bord", "Voici l'état de vos comptes.", "accueil")
        self.titre = page.titre
        bouton(
            page.actions, "Bilan PDF", self._actions["bilan"], "PageDiscret.TButton", "document"
        ).pack(side="left", padx=(0, px(self, 8)))
        bouton(
            page.actions, "Faire un dépôt", lambda: self.preparer_operation("depot"),
            "PageDiscret.TButton", "depot",
        ).pack(side="left", padx=(0, px(self, 8)))
        bouton(
            page.actions, "Faire un virement", lambda: self.preparer_operation("virement"),
            "Page.TButton", "echange",
        ).pack(side="left")

        haut = ttk.Frame(page)
        haut.pack(fill="x", pady=(0, self._espace))
        total = ttk.Frame(haut)
        total.pack(side="left", anchor="center")
        ttk.Label(total, text="Solde total", style="Aide.TLabel").pack(anchor="w")
        self.solde_total = ttk.Label(total, style="Total.TLabel")
        self.solde_total.pack(anchor="w")
        self.nombre_comptes = ttk.Label(total, style="Aide.TLabel")
        self.nombre_comptes.pack(anchor="w")
        self.cartes = RangeeComptes(
            haut, lambda: self.menu.montrer("Mes comptes"),
            lambda: self.menu.montrer("Mes comptes"), self.montrer_compte,
        )
        self.cartes.pack(side="right")

        bas = ttk.Frame(page)
        bas.pack(fill="both", expand=True)
        bas.columnconfigure(0, weight=1, uniform="bas")
        bas.columnconfigure(1, weight=1, uniform="bas")
        bas.rowconfigure(0, weight=1)
        evolution = carte(bas, "Évolution du solde")
        evolution.grid(row=0, column=0, sticky="nsew", padx=(0, self._espace))
        ttk.Label(
            evolution, text="Un palier par opération, de la plus ancienne à la plus récente.",
            style="Discret.TLabel",
        ).pack(anchor="w", pady=(0, px(self, 10)))
        self.courbe = CourbeSolde(
            evolution, "La courbe apparaîtra après votre première opération."
        )
        self.courbe.pack(fill="both", expand=True)
        dernieres = carte(bas)
        dernieres.grid(row=0, column=1, sticky="nsew")
        bouton(
            entete_carte(dernieres, "Dernières opérations"), "Tout voir",
            lambda: self.menu.montrer("Historique"), "Lien.TButton",
        ).pack(side="right")
        self.dernieres = Tableau(
            dernieres, COLONNES_DERNIERES, "Vos opérations s'afficheront ici."
        )
        self.dernieres.pack(fill="both", expand=True)

    def preparer_operation(self, operation: str) -> None:
        """Ouvre la page Opérations sur l'opération demandée."""
        self.operation.choisir(operation)
        self.menu.montrer("Opérations")
        self.saisie.placer_curseur()

    def montrer_compte(self, compte_id: int) -> None:
        """Ouvre la page des comptes sur un compte."""
        self.menu.montrer("Mes comptes")
        self.update_idletasks()
        self.comptes.selectionner(compte_id)

    # --- comptes ---

    def _creer_comptes(self, types: dict[str, str]) -> None:
        page = self.menu.ajouter(
            "Mes comptes", "Sélectionnez un compte pour voir son détail.", "carte"
        )
        self._panneau = carte(page)
        self._panneau.pack(side="right", fill="y", padx=(self._espace, 0))
        self._gauche = ttk.Frame(page)
        self._gauche.pack(side="left", fill="both", expand=True)
        ouverture = carte(self._gauche, "Ouvrir un compte")
        ouverture.pack(side="bottom", fill="x", pady=(self._espace, 0))
        bouton(ouverture, "Ouvrir", self._actions["ouvrir"], image="plus").pack(
            side="right", padx=(px(self, 12), 0)
        )
        self.type_compte = Segments(ouverture, types)
        self.type_compte.pack(side="left", fill="x", expand=True)
        self.carte_compte = CarteCompte(self._panneau, GRANDE_CARTE)
        self.carte_compte.pack()
        self.detail_compte = Details(self._panneau, GRANDE_CARTE[0])
        self.detail_compte.pack(fill="x", pady=(px(self, 12), px(self, 4)))
        for texte, action, style, image in (
            ("Copier l'IBAN", "copier", "Discret.TButton", "copier"),
            ("Télécharger le RIB", "rib", "Discret.TButton", "document"),
            ("Voir l'historique", "historique", "Discret.TButton", "horloge"),
            ("Supprimer", "supprimer", "Danger.TButton", "poubelle"),
        ):
            bouton(self._panneau, texte, self._actions[action], style, image).pack(
                fill="x", pady=(px(self, 6), 0)
            )
        liste = carte(self._gauche)
        liste.pack(fill="both", expand=True)
        self.comptes = Tableau(
            liste, (COLONNE_COMPTE, COLONNE_STATUT, COLONNE_SOLDE),
            "Vous n'avez pas encore de compte. Ouvrez le premier ci-dessous.",
            self._actions["choisir_compte"],
        )
        self.comptes.pack(fill="both", expand=True)

    def montrer_detail(self, fiche: FicheCompte | None) -> None:
        """Affiche le compte sélectionné, ou rien s'il n'y a aucun compte."""
        if fiche is None:
            self._panneau.pack_forget()
            return
        if not self._panneau.winfo_manager():
            self._panneau.pack(
                side="right", fill="y", padx=(self._espace, 0), before=self._gauche
            )
        self.carte_compte.definir(fiche)
        self.detail_compte.definir({"IBAN": fiche.iban, "Ouvert le": fiche.ouvert_le})

    # --- opérations ---

    def _creer_operations(self) -> None:
        page = self.menu.ajouter(
            "Opérations", "Choisissez l'opération, puis le compte et le montant.", "echange"
        )
        apercu = carte(page, "Compte utilisé")
        apercu.pack(side="right", anchor="n", padx=(self._espace, 0))
        self.carte_source = CarteCompte(apercu, GRANDE_CARTE)
        self.carte_source.pack()
        ttk.Label(apercu, text="Solde après l'opération", style="Discret.TLabel").pack(
            anchor="w", pady=(px(self, 14), 0)
        )
        self.solde_apres = ttk.Label(apercu, style="Chiffre.TLabel")
        self.solde_apres.pack(anchor="w")

        bloc = carte(page)
        bloc.pack(side="left", fill="x", expand=True, anchor="n")
        self.operation = Segments(bloc, OPERATIONS, self._adapter_operation)
        self.operation.pack(fill="x", pady=(0, px(self, 18)))
        self._titre_source = ttk.Label(bloc, style="Champ.TLabel")
        self._titre_source.pack(anchor="w")
        self.source = Liste(bloc, action=self._actions["apercu"])
        self.source.pack(fill="x", pady=(px(self, 4), px(self, 12)))

        self._virement = ttk.Frame(bloc, style="Blanc.TFrame")
        ttk.Label(self._virement, text="Vers", style="Champ.TLabel").pack(anchor="w")
        self.destination = Segments(self._virement, DESTINATIONS, self._adapter_operation)
        self.destination.pack(fill="x", pady=(px(self, 4), px(self, 12)))
        self.destinataire = Liste(self._virement)
        self.beneficiaire = Formulaire(self._virement, {"iban": "IBAN du bénéficiaire"})

        self.saisie = Formulaire(
            bloc, {"montant": "Montant (€)", "libelle": "Libellé (facultatif)"}, colonnes=2
        )
        self.saisie.agrandir(0)
        self.saisie.suivre(self._actions["apercu"])
        self.saisie.pack(fill="x")
        self._valider = bouton(bloc, "", self._lancer_operation)
        self._avis = Avis(bloc, lambda: self._avis.pack(
            fill="x", pady=(0, px(self, 12)), before=self._valider
        ), largeur=470)
        self._valider.pack(fill="x", pady=(px(self, 4), 0))
        for formulaire in (self.saisie, self.beneficiaire):
            formulaire.valider_avec_entree(self._lancer_operation)
        self._adapter_operation()

    def _adapter_operation(self) -> None:
        """N'affiche que les champs utiles à l'opération choisie."""
        operation = self.operation.cle()
        self._avis.cacher()
        self._titre_source.configure(
            text="Vers le compte" if operation == "depot" else "Depuis le compte"
        )
        self._valider.configure(text=BOUTONS_OPERATIONS[operation])
        if operation == "virement":
            self._virement.pack(fill="x", before=self.saisie)
        else:
            self._virement.pack_forget()
        self.destinataire.pack_forget()
        self.beneficiaire.pack_forget()
        if self.destination.cle() == "interne":
            self.destinataire.pack(fill="x", pady=(0, px(self, 12)))
        else:
            self.beneficiaire.pack(fill="x")
        self._actions["apercu"]()

    def _lancer_operation(self) -> None:
        action = {"depot": "deposer", "retrait": "retirer"}.get(self.operation.cle())
        if action is None:
            action = "virer" if self.destination.cle() == "interne" else "virer_iban"
        self._actions[action]()

    def montrer_apercu(self, fiche: FicheCompte | None, solde: str, possible: bool) -> None:
        """Affiche le compte utilisé et son solde une fois l'opération faite."""
        self.carte_source.definir(fiche)
        self.solde_apres.configure(
            text=solde, style="Chiffre.TLabel" if possible else "ChiffreErreur.TLabel"
        )

    # --- historique ---

    def _creer_historique(self, types: dict[str, str]) -> None:
        page = self.menu.ajouter(
            "Historique", "Filtrez vos opérations, ou sélectionnez-en une pour son reçu.",
            "horloge",
        )
        for texte, action in (("Reçu PDF", "recu"), ("Relevé PDF", "releve")):
            bouton(
                page.actions, texte, self._actions[action], "PageDiscret.TButton", "document"
            ).pack(side="left", padx=(px(self, 8), 0))
        filtres = barre_filtres(page)
        filtres.pack(fill="x", pady=(0, self._espace))
        filtres.columnconfigure(0, weight=1)
        ecart, marge = px(self, 16), px(self, 12)

        def filtre(colonne: int, texte: str, largeur: int) -> Liste:
            bloc = ttk.Frame(filtres, style="Blanc.TFrame")
            bloc.grid(row=0, column=colonne, sticky="ew", padx=(0, ecart))
            ttk.Label(bloc, text=texte, style="Champ.TLabel").pack(anchor="w")
            liste = Liste(bloc, largeur, self._actions["filtrer"])
            liste.pack(fill="x", pady=(px(self, 4), marge))
            return liste

        self.filtre_compte = filtre(0, "Compte", 18)
        self.filtre_type = filtre(1, "Type", 13)
        self.filtre_type.definir(types)
        self.periode = Formulaire(
            filtres, {"debut": "Du (JJ/MM/AAAA)", "fin": "Au (JJ/MM/AAAA)"},
            colonnes=2, largeur=11,
        )
        self.periode.grid(row=0, column=2)
        self.periode.valider_avec_entree(self._actions["filtrer"])
        for colonne, (texte, action, style) in enumerate(
            (("Filtrer", "filtrer", "TButton"), ("Effacer", "effacer_filtres", "Discret.TButton")),
            start=3,
        ):
            bouton(filtres, texte, self._actions[action], style).grid(
                row=0, column=colonne, sticky="s", pady=(0, marge),
                padx=(ecart if colonne == 3 else px(self, 8), 0),
            )
        resultats = carte(page)
        resultats.pack(fill="both", expand=True)
        self.historique = Tableau(
            resultats, COLONNES_HISTORIQUE,
            "Aucune opération ne correspond. Modifiez les filtres, ou effacez-les.",
            au_choix=lambda: None,
        )
        self.historique.pack(fill="both", expand=True)
