"""Écrans de connexion et d'inscription."""

import tkinter as tk
from collections.abc import Callable
from tkinter import ttk

from kampusbank.ihm.vues.composants import Avis, Formulaire, Vue, bouton, carte
from kampusbank.ihm.vues.dessin import logo
from kampusbank.ihm.vues.style import BLANC, ENCRE, px
from kampusbank.ihm.vues.visuels import PileCartes

CHAMPS_PERSONNELS = {
    "nom": "Nom",
    "prenom": "Prénom",
    "email": "Email",
    "telephone": "Téléphone (10 chiffres)",
    "adresse": "Adresse",
    "date_naissance": "Date de naissance (JJ/MM/AAAA)",
}

CHAMPS_PROFIL = {
    **CHAMPS_PERSONNELS,
    "mot_de_passe_actuel": "Mot de passe actuel (pour le changer)",
    "mot_de_passe": "Nouveau mot de passe (facultatif)",
}
SECRETS_PROFIL = ("mot_de_passe_actuel", "mot_de_passe")


def carte_profil(parent: tk.Misc, enregistrer: Callable[[], None]) -> Formulaire:
    """Ajoute la carte de profil, commune au client et à l'administrateur."""
    bloc = carte(parent, "Informations personnelles")
    bloc.pack(fill="x")
    formulaire = Formulaire(bloc, CHAMPS_PROFIL, SECRETS_PROFIL, colonnes=2)
    formulaire.pack(fill="x")
    formulaire.valider_avec_entree(enregistrer)
    bouton(bloc, "Enregistrer", enregistrer).pack(anchor="w", pady=(px(parent, 4), 0))
    return formulaire


class VueAccueil(Vue):
    """Écran en deux parties : la marque à gauche, un formulaire à droite."""

    def __init__(self, parent: tk.Misc, types: dict[str, str], titre: str, aide: str) -> None:
        super().__init__(parent)
        marge = px(self, 44)
        marque = ttk.Frame(self, style="Encre.TFrame", padding=marge)
        marque.place(relx=0, rely=0, relwidth=0.42, relheight=1)
        ttk.Label(
            marque, text="KampusBank", compound="left", style="MarqueEncre.TLabel",
            image=logo(self, px(self, 40), BLANC, ENCRE),
        ).pack(anchor="w")
        ttk.Label(
            marque, text="Vos comptes, vos virements\net votre historique\nau même endroit.",
            style="Slogan.TLabel", justify="left",
        ).pack(side="bottom", anchor="w")
        milieu = ttk.Frame(marque, style="Encre.TFrame")
        milieu.pack(fill="both", expand=True)
        PileCartes(milieu, types).place(relx=0, rely=0.5, anchor="w")

        droite = ttk.Frame(self, style="Blanc.TFrame")
        droite.place(relx=0.42, rely=0, relwidth=0.58, relheight=1)
        self.centre = ttk.Frame(droite, style="Blanc.TFrame")
        self.centre.place(relx=0.5, rely=0.5, anchor="center")
        ttk.Label(self.centre, text=titre, style="Chiffre.TLabel").pack(anchor="w")
        ttk.Label(self.centre, text=aide, style="Corps.TLabel").pack(
            anchor="w", pady=(px(self, 2), px(self, 20))
        )
        self._bas = ttk.Frame(self.centre, style="Blanc.TFrame")
        self._avis = Avis(self._bas, lambda: self._avis.pack(
            fill="x", pady=(0, px(self, 12)), before=self._bas.winfo_children()[1]
        ))

    def avis_de_page(self) -> Avis:
        """Les erreurs s'affichent entre le formulaire et les boutons."""
        return self._avis

    def ajouter_boutons(
        self, principal: str, action: Callable[[], None], autre: str, retour: Callable[[], None]
    ) -> None:
        """Ajoute les deux boutons sous le formulaire, sur toute la largeur."""
        self._bas.pack(fill="x", pady=(px(self, 4), 0))
        bouton(self._bas, principal, action).pack(fill="x", pady=(0, px(self, 10)))
        bouton(self._bas, autre, retour, "Discret.TButton").pack(fill="x")


class VueConnexion(VueAccueil):
    """Écran de connexion."""

    def __init__(
        self,
        parent: tk.Misc,
        types: dict[str, str],
        connecter: Callable[[], None],
        inscription: Callable[[], None],
        email: str = "",
    ) -> None:
        super().__init__(
            parent, types, "Connexion", "Saisissez votre email et votre mot de passe."
        )
        self.formulaire = Formulaire(
            self.centre, {"email": "Email", "mot_de_passe": "Mot de passe"}, ("mot_de_passe",),
            largeur=40,
        )
        self.formulaire.pack(fill="x")
        self.ajouter_boutons("Se connecter", connecter, "Créer un compte client", inscription)
        self.formulaire.valider_avec_entree(connecter)
        self.formulaire.remplir({"email": email})
        self.formulaire.placer_curseur()


class VueInscription(VueAccueil):
    """Écran d'inscription."""

    def __init__(
        self,
        parent: tk.Misc,
        types: dict[str, str],
        valider: Callable[[], None],
        retour: Callable[[], None],
    ) -> None:
        super().__init__(
            parent, types, "Créer votre compte",
            "Mot de passe : 8 caractères au moins, dont 1 majuscule et 1 chiffre.",
        )
        self.formulaire = Formulaire(
            self.centre,
            {**CHAMPS_PERSONNELS, "mot_de_passe": "Mot de passe"},
            ("mot_de_passe",),
            colonnes=2,
            largeur=25,
        )
        self.formulaire.pack(fill="x")
        self.ajouter_boutons("S'inscrire", valider, "J'ai déjà un compte", retour)
        self.formulaire.valider_avec_entree(valider)
        self.formulaire.placer_curseur()
