"""Écrans de connexion et d'inscription."""

import tkinter as tk
from collections.abc import Callable
from tkinter import ttk

from kampusbank.ihm.vues.composants import Formulaire, Vue, barre_boutons

CHAMPS_PERSONNELS = {
    "nom": "Nom",
    "prenom": "Prénom",
    "email": "Email",
    "telephone": "Téléphone (10 chiffres)",
    "adresse": "Adresse",
    "date_naissance": "Date de naissance (JJ/MM/AAAA)",
}


class VueConnexion(Vue):
    """Écran de connexion."""
    def __init__(
        self,
        parent: tk.Misc,
        connecter: Callable[[], None],
        inscription: Callable[[], None],
    ) -> None:
        super().__init__(parent)
        centre = ttk.Frame(self)
        centre.place(relx=0.5, rely=0.45, anchor="center")
        ttk.Label(centre, text="KampusBank", style="Titre.TLabel").pack(pady=16)
        self.formulaire = Formulaire(
            centre, {"email": "Email", "mot_de_passe": "Mot de passe"}, ("mot_de_passe",)
        )
        self.formulaire.pack()
        barre_boutons(
            centre, {"Se connecter": connecter, "Créer un compte client": inscription}
        ).pack(pady=14)


class VueInscription(Vue):
    """Écran d'inscription."""
    def __init__(
        self,
        parent: tk.Misc,
        valider: Callable[[], None],
        retour: Callable[[], None],
    ) -> None:
        super().__init__(parent)
        centre = ttk.Frame(self)
        centre.place(relx=0.5, rely=0.45, anchor="center")
        ttk.Label(centre, text="Inscription", style="Titre.TLabel").pack(pady=16)
        self.formulaire = Formulaire(
            centre,
            {**CHAMPS_PERSONNELS, "mot_de_passe": "Mot de passe"},
            ("mot_de_passe",),
        )
        self.formulaire.pack()
        barre_boutons(centre, {"S'inscrire": valider, "Retour": retour}).pack(pady=14)
