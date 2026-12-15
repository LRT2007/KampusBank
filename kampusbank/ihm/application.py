"""Fenêtre principale et navigation entre les écrans."""

import tkinter as tk

from kampusbank.config.assemblage import Services
from kampusbank.domaine.validation import SaisiePersonnelle
from kampusbank.ihm.controleurs.admin import ControleurAdmin
from kampusbank.ihm.controleurs.base import proteger
from kampusbank.ihm.controleurs.client import ControleurClient
from kampusbank.ihm.vues.accueil import VueConnexion, VueInscription
from kampusbank.ihm.vues.composants import Vue
from kampusbank.ihm.vues.dessin import logo
from kampusbank.ihm.vues.style import BLANC, BLEU, FOND, Theme, activer_nettete, px

TAILLE = (1280, 690)
TAILLE_MINIMALE = (1220, 640)


class Application(tk.Tk):
    """Contrôleur de navigation (connexion, inscription, espaces)."""

    def __init__(self, services: Services) -> None:
        activer_nettete()
        super().__init__()
        self.title("KampusBank")
        self.geometry("x".join(str(px(self, t)) for t in TAILLE))
        self.minsize(*(px(self, t) for t in TAILLE_MINIMALE))
        self.configure(background=FOND)
        self._theme = Theme(self)
        self.iconphoto(True, logo(self, 64, BLEU, BLANC))
        self._services = services
        self._types = services.comptes.types_disponibles()
        self.vue: Vue | None = None
        self.afficher_connexion()

    def _remplacer(self, vue: Vue) -> None:
        if self.vue is not None:
            self.vue.destroy()
        self.vue = vue
        vue.pack(fill="both", expand=True)

    def afficher_connexion(self, email: str = "", message: str = "") -> None:
        """Déconnecte et affiche la connexion."""
        self._services.utilisateurs.deconnecter()

        def connecter() -> None:
            saisie = vue.formulaire.valeurs()

            def action() -> None:
                user = self._services.utilisateurs.connecter(
                    saisie["email"], saisie["mot_de_passe"]
                )
                self.afficher_espace(user.admin)

            proteger(vue, action)

        vue = VueConnexion(self, self._types, connecter, self.afficher_inscription, email)
        self._remplacer(vue)
        if message:
            vue.afficher_info(message)

    def afficher_inscription(self) -> None:
        """Affiche l'inscription."""
        def valider() -> None:
            valeurs = vue.formulaire.valeurs()
            mot_de_passe = valeurs.pop("mot_de_passe")

            def action() -> None:
                self._services.utilisateurs.inscrire(SaisiePersonnelle(**valeurs), mot_de_passe)
                self.afficher_connexion(
                    valeurs["email"], "Compte créé, vous pouvez vous connecter."
                )

            proteger(vue, action)

        vue = VueInscription(self, self._types, valider, self.afficher_connexion)
        self._remplacer(vue)

    def afficher_espace(self, admin: bool) -> None:
        """Affiche l'espace correspondant au rôle."""
        controleur = ControleurAdmin if admin else ControleurClient
        self._remplacer(controleur(self, self._services, self.afficher_connexion).vue)
