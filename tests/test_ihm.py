"""Parcours dans la vraie interface Tkinter (ignorés si aucun écran n'est disponible)."""

import time
import tkinter as tk
from collections.abc import Iterator
from decimal import Decimal
from tkinter import messagebox, ttk

import pytest
from conftest import MDP

from kampusbank.config.assemblage import Services
from kampusbank.config.configuration import Configuration
from kampusbank.domaine.compte import CompteBancaire
from kampusbank.domaine.montants import euros
from kampusbank.ihm.application import Application
from kampusbank.ihm.vues.accueil import VueConnexion
from kampusbank.ihm.vues.admin import VueAdmin
from kampusbank.ihm.vues.client import VueClient


@pytest.fixture
def messages(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """Remplace les boîtes de dialogue par une liste de messages."""
    recus: list[str] = []

    def noter(_titre: str, message: str, **_options: object) -> None:
        recus.append(message)

    monkeypatch.setattr(messagebox, "showerror", noter)
    monkeypatch.setattr(messagebox, "showinfo", noter)
    return recus


def ouvrir(services: Services) -> Application:
    """Ouvre la fenêtre ; Windows refuse parfois un instant la lecture des fichiers de Tk."""
    for essai in range(6):
        try:
            return Application(services)
        except tk.TclError as erreur:
            if "display" in str(erreur):
                pytest.skip("aucun écran disponible")
            if essai == 5:
                raise
            time.sleep(0.2)
    raise AssertionError("inaccessible")


@pytest.fixture
def application(services: Services, messages: list[str]) -> Iterator[Application]:
    app = ouvrir(services)
    yield app
    app.destroy()


def descendants(widget: tk.Misc) -> Iterator[tk.Misc]:
    for enfant in widget.winfo_children():
        yield enfant
        yield from descendants(enfant)


def cliquer(app: Application, texte: str) -> None:
    for widget in descendants(app):
        if isinstance(widget, ttk.Button) and str(widget["text"]) == texte:
            widget.invoke()
            return
    raise AssertionError(f"bouton absent : {texte}")


def se_connecter(app: Application, email: str, mot_de_passe: str) -> None:
    assert isinstance(app.vue, VueConnexion)
    app.vue.formulaire.remplir({"email": email, "mot_de_passe": mot_de_passe})
    cliquer(app, "Se connecter")


def test_depot_reussi_malgre_un_filtre_invalide(
    compte: CompteBancaire, application: Application, services: Services, messages: list[str]
) -> None:
    se_connecter(application, "alice@exemple.fr", MDP)
    vue = application.vue
    assert isinstance(vue, VueClient)
    vue.periode.remplir({"debut": "abc"})
    vue.saisie.remplir({"montant": "10"})
    cliquer(application, "Déposer")
    assert messages == ["Dépôt effectué."]
    assert services.comptes.mon_compte(compte.id).solde == Decimal("2010.00")


def test_admin_modifie_son_mot_de_passe(
    application: Application, config: Configuration, messages: list[str]
) -> None:
    se_connecter(application, config.admin.email, config.admin_mot_de_passe)
    vue = application.vue
    assert isinstance(vue, VueAdmin)
    cliquer(application, "Mon profil")
    assert vue.menu.page_visible() == "Mon profil"
    vue.profil.remplir({
        **vue.profil.valeurs(),
        "mot_de_passe_actuel": config.admin_mot_de_passe,
        "mot_de_passe": "NouvelAdmin1",
    })
    cliquer(application, "Enregistrer")
    assert messages == ["Profil mis à jour."]
    cliquer(application, "Déconnexion")
    se_connecter(application, config.admin.email, "NouvelAdmin1")
    assert isinstance(application.vue, VueAdmin)


def test_touche_entree_connecte(compte: CompteBancaire, application: Application) -> None:
    vue = application.vue
    assert isinstance(vue, VueConnexion)
    vue.formulaire.remplir({"email": "alice@exemple.fr", "mot_de_passe": MDP})
    application.update()
    champ = next(w for w in descendants(vue) if isinstance(w, ttk.Entry))
    champ.focus_force()
    champ.event_generate("<Return>")
    application.update()
    assert isinstance(application.vue, VueClient)


def test_montants_a_la_francaise() -> None:
    assert euros(Decimal("1500")) == "1\u00a0500,00\u00a0€"
