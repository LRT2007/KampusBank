"""Fenêtre principale et navigation entre les écrans."""

import tkinter as tk

from kampusbank.config.assemblage import Services
from kampusbank.domaine.validation import SaisiePersonnelle
from kampusbank.ihm.controleurs.admin import ControleurAdmin
from kampusbank.ihm.controleurs.base import proteger
from kampusbank.ihm.controleurs.client import ControleurClient
from kampusbank.ihm.vues.accueil import VueConnexion, VueInscription
from kampusbank.ihm.vues.composants import Vue
from kampusbank.ihm.vues.style import (
    BLANC,
    BLEU,
    FOND,
    Theme,
    activer_nettete,
    echelle,
    logo,
)


class Application(tk.Tk):
    """Contrôleur de navigation (connexion, inscription, espaces)."""

    def __init__(self, services: Services) -> None:
        activer_nettete()
        super().__init__()
        self.title("KampusBank")
        zoom = echelle(self)
        self.geometry(f"{round(1230 * zoom)}x{round(690 * zoom)}")
        self.minsize(round(1080 * zoom), round(640 * zoom))
        self.configure(background=FOND)
        self._theme = Theme(self)
        self._icone = logo(self, 64, BLEU, BLANC)
        self.iconphoto(True, self._icone)
        self._services = services
        self.vue: Vue | None = None
        self.afficher_connexion()

    def _remplacer(self, vue: Vue) -> None:
        if self.vue is not None:
            self.vue.destroy()
        self.vue = vue
        vue.pack(fill="both", expand=True)

    def afficher_connexion(self) -> None:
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

        vue = VueConnexion(self, connecter, self.afficher_inscription)
        self._remplacer(vue)

    def afficher_inscription(self) -> None:
        """Affiche l'inscription."""
        def valider() -> None:
            valeurs = vue.formulaire.valeurs()
            mot_de_passe = valeurs.pop("mot_de_passe")

            def action() -> None:
                self._services.utilisateurs.inscrire(SaisiePersonnelle(**valeurs), mot_de_passe)
                vue.afficher_info("Compte créé, vous pouvez vous connecter.")
                self.afficher_connexion()

            proteger(vue, action)

        vue = VueInscription(self, valider, self.afficher_connexion)
        self._remplacer(vue)

    def afficher_espace(self, admin: bool) -> None:
        """Affiche l'espace correspondant au rôle."""
        controleur = ControleurAdmin if admin else ControleurClient
        self._remplacer(controleur(self, self._services, self.afficher_connexion).vue)
