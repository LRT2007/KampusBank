"""Écrans de connexion et d'inscription."""

import tkinter as tk
from collections.abc import Callable
from tkinter import ttk

from kampusbank.ihm.vues.composants import Formulaire, Vue, carte
from kampusbank.ihm.vues.style import BLANC, BLEU, echelle, logo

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
    ttk.Button(bloc, text="Enregistrer", command=enregistrer).pack(anchor="w", pady=(6, 0))
    return formulaire


class VueAccueil(Vue):
    """Écran en deux parties : la marque à gauche, un formulaire à droite."""

    def __init__(self, parent: tk.Misc, titre: str, aide: str) -> None:
        super().__init__(parent)
        marque = ttk.Frame(self, style="Bleu.TFrame")
        marque.place(relx=0, rely=0, relwidth=0.4, relheight=1)
        bloc = ttk.Frame(marque, style="Bleu.TFrame")
        bloc.place(relx=0.5, rely=0.5, anchor="center")
        self._logo = logo(self, round(72 * echelle(self)), BLANC, BLEU)
        ttk.Label(bloc, image=self._logo, background=BLEU).pack(anchor="w", pady=(0, 18))
        ttk.Label(bloc, text="KampusBank", style="GrandeMarque.TLabel").pack(anchor="w")
        ttk.Label(
            bloc,
            text="Vos comptes, vos virements\net votre historique au même endroit.",
            style="Slogan.TLabel",
        ).pack(anchor="w", pady=(6, 0))

        droite = ttk.Frame(self, style="Blanc.TFrame")
        droite.place(relx=0.4, rely=0, relwidth=0.6, relheight=1)
        self.centre = ttk.Frame(droite, style="Blanc.TFrame")
        self.centre.place(relx=0.5, rely=0.5, anchor="center")
        ttk.Label(self.centre, text=titre, style="Chiffre.TLabel").pack(anchor="w")
        ttk.Label(self.centre, text=aide, style="CarteAide.TLabel").pack(
            anchor="w", pady=(2, 20)
        )

    def ajouter_boutons(
        self, principal: str, action: Callable[[], None], autre: str, retour: Callable[[], None]
    ) -> None:
        """Ajoute les deux boutons sous le formulaire, sur toute la largeur."""
        ttk.Button(self.centre, text=principal, command=action).pack(fill="x", pady=8)
        ttk.Button(self.centre, text=autre, style="Discret.TButton", command=retour).pack(
            fill="x"
        )


class VueConnexion(VueAccueil):
    """Écran de connexion."""

    def __init__(
        self,
        parent: tk.Misc,
        connecter: Callable[[], None],
        inscription: Callable[[], None],
    ) -> None:
        super().__init__(parent, "Connexion", "Saisissez votre email et votre mot de passe.")
        self.formulaire = Formulaire(
            self.centre, {"email": "Email", "mot_de_passe": "Mot de passe"}, ("mot_de_passe",)
        )
        self.formulaire.pack(fill="x")
        self.ajouter_boutons("Se connecter", connecter, "Créer un compte client", inscription)
        self.formulaire.valider_avec_entree(connecter)
        self.formulaire.placer_curseur()


class VueInscription(VueAccueil):
    """Écran d'inscription."""

    def __init__(
        self,
        parent: tk.Misc,
        valider: Callable[[], None],
        retour: Callable[[], None],
    ) -> None:
        super().__init__(
            parent,
            "Inscription",
            "Mot de passe : 8 caractères au moins, dont 1 majuscule et 1 chiffre.",
        )
        self.formulaire = Formulaire(
            self.centre,
            {**CHAMPS_PERSONNELS, "mot_de_passe": "Mot de passe"},
            ("mot_de_passe",),
            colonnes=2,
            largeur=27,
        )
        self.formulaire.pack(fill="x")
        self.ajouter_boutons("S'inscrire", valider, "Retour", retour)
        self.formulaire.valider_avec_entree(valider)
        self.formulaire.placer_curseur()
