"""Parcours dans la vraie interface Tkinter (ignorés si aucun écran n'est disponible)."""

import time
import tkinter as tk
from collections.abc import Iterator
from decimal import Decimal
from pathlib import Path
from tkinter import ttk

import pytest
from conftest import MDP

from kampusbank.config.assemblage import Services
from kampusbank.config.configuration import Configuration
from kampusbank.domaine.compte import CompteBancaire
from kampusbank.domaine.montants import euros
from kampusbank.ihm.application import Application
from kampusbank.ihm.controleurs import export
from kampusbank.ihm.controleurs.client import points_solde
from kampusbank.ihm.vues.accueil import VueConnexion
from kampusbank.ihm.vues.admin import VueAdmin
from kampusbank.ihm.vues.client import VueClient
from kampusbank.ihm.vues.composants import Vue


@pytest.fixture
def messages(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """Note les messages affichés dans la page."""
    recus: list[str] = []

    def noter(_vue: Vue, message: str) -> None:
        recus.append(message)

    monkeypatch.setattr(Vue, "afficher_erreur", noter)
    monkeypatch.setattr(Vue, "afficher_info", noter)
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
    assert messages == [f"Dépôt de {euros(Decimal(10))} effectué."]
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


def test_courbe_du_solde(client: Services, compte: CompteBancaire) -> None:
    livret = client.comptes.ouvrir("LIVRET_A")
    client.operations.virer(compte.id, livret.id, "500")  # ne change pas le total
    client.operations.retirer(compte.id, "100", "Courses")
    points = points_solde(client.operations.historique(), {compte.id, livret.id}, Decimal(1900))
    assert [(p.libelle, p.solde) for p in points][-1] == ("Courses", Decimal(1900))
    assert [p.solde for p in points] == [Decimal(2000), Decimal(1900)]


def test_virement_ne_propose_pas_le_compte_source(
    compte: CompteBancaire, application: Application, services: Services, messages: list[str]
) -> None:
    se_connecter(application, "alice@exemple.fr", MDP)
    vue = application.vue
    assert isinstance(vue, VueClient)
    cliquer(application, "Ouvrir")
    livret = services.comptes.mes_comptes()[1]
    vue.preparer_operation("virement")
    assert vue.menu.page_visible() == "Opérations"
    vue.source.choisir(str(compte.id))
    vue.source.event_generate("<<ComboboxSelected>>")
    application.update()
    assert vue.destinataire.cle() == str(livret.id)
    vue.saisie.remplir({"montant": "25"})
    cliquer(application, "Virer")
    assert messages[-1] == "Virement effectué."
    assert services.comptes.mon_compte(livret.id).solde == Decimal("25.00")


def test_tableau_au_clavier(compte: CompteBancaire, application: Application) -> None:
    se_connecter(application, "alice@exemple.fr", MDP)
    vue = application.vue
    assert isinstance(vue, VueClient)
    cliquer(application, "Ouvrir")
    cliquer(application, "Mes comptes")
    application.update()
    toile = next(w for w in descendants(vue.comptes) if str(w.cget("takefocus")) == "1")
    toile.focus_force()
    vue.comptes.selectionner(compte.id)
    toile.event_generate("<Down>")
    application.update()
    assert vue.comptes.selection() not in (None, compte.id)


def test_export_depuis_l_interface(
    compte: CompteBancaire,
    application: Application,
    messages: list[str],
    config: Configuration,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    ouverts: list[str] = []
    monkeypatch.setattr(export, "ouvrir", lambda chemin: ouverts.append(chemin.name))
    monkeypatch.setattr(Vue, "choisir_pdf", lambda _vue, nom: tmp_path / nom)
    se_connecter(application, "alice@exemple.fr", MDP)
    for bouton in ("Bilan PDF", "Télécharger le RIB", "Reçu PDF", "Relevé PDF"):
        cliquer(application, bouton)
    assert isinstance(application.vue, VueClient)
    cliquer(application, "Déconnexion")
    se_connecter(application, config.admin.email, config.admin_mot_de_passe)
    assert isinstance(application.vue, VueAdmin)
    for bouton in ("Liste PDF", "PDF", "Relevé PDF", "Rapport PDF"):
        cliquer(application, bouton)
    assert len(ouverts) == len(set(ouverts)) == 8
    for nom in ouverts:
        assert (tmp_path / nom).read_bytes().startswith(b"%PDF")
    assert all(m.startswith("PDF enregistré") for m in messages)


def test_export_abandonne_ou_impossible(
    compte: CompteBancaire,
    application: Application,
    messages: list[str],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(export, "ouvrir", lambda _chemin: pytest.fail("rien à ouvrir"))
    se_connecter(application, "alice@exemple.fr", MDP)
    monkeypatch.setattr(Vue, "choisir_pdf", lambda _vue, _nom: None)
    cliquer(application, "Bilan PDF")
    assert messages == []
    monkeypatch.setattr(Vue, "choisir_pdf", lambda _vue, nom: tmp_path / "absent" / nom)
    cliquer(application, "Bilan PDF")
    assert messages[0].startswith("Impossible d'enregistrer")
