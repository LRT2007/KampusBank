"""Création des documents PDF demandés depuis l'interface."""

import os
import re
import subprocess
import sys
from collections.abc import Callable
from decimal import Decimal
from pathlib import Path

from fpdf.errors import FPDFException

from kampusbank.config.assemblage import Services
from kampusbank.documents import modeles
from kampusbank.documents.base import Document
from kampusbank.domaine.exceptions import PersistanceError, ValidationError
from kampusbank.ihm.controleurs.client import filtres, points_solde
from kampusbank.ihm.vues.admin import VueAdmin
from kampusbank.ihm.vues.client import VueClient
from kampusbank.ihm.vues.composants import Vue

OPERATIONS_BILAN = 10


def ouvrir(chemin: Path) -> None:
    """Ouvre le document avec l'application habituelle, s'il y en a une."""
    try:
        if sys.platform == "win32":
            os.startfile(chemin)
        else:
            commande = "open" if sys.platform == "darwin" else "xdg-open"
            subprocess.Popen([commande, str(chemin)])
    except OSError:
        pass  # Le document est enregistré : le message affiché dit où le trouver.


def _selection(identifiant: int | None, quoi: str) -> int:
    if identifiant is None:
        raise ValidationError(f"Veuillez d'abord sélectionner {quoi}.")
    return identifiant


class Export:
    """Fait choisir un emplacement, enregistre le document puis l'ouvre."""

    def __init__(self, services: Services, vue: Vue) -> None:
        self._services = services
        self._page = vue
        self._edite_le = services.horloge()

    def _documents(self) -> dict[str, Callable[[], tuple[str, Document]]]:
        """Associe chaque action à la fonction qui prépare « nom du fichier, document »."""
        raise NotImplementedError

    def exporter(self, document: str) -> None:
        """Crée un document. Rien n'est écrit si l'utilisateur renonce."""
        nom, pdf = self._documents()[document]()
        nom = re.sub(r'[\\/:*?"<>|]', " ", f"KampusBank - {nom}.pdf")
        chemin = self._page.choisir_pdf(nom)
        if chemin is None:
            return
        try:
            pdf.output(str(chemin))
        except (OSError, FPDFException) as erreur:
            raise PersistanceError(
                f"Impossible d'enregistrer {chemin.name}. S'il est déjà ouvert, fermez-le."
            ) from erreur
        self._page.afficher_info(f"PDF enregistré : {chemin.name}")
        ouvrir(chemin)


class ExportClient(Export):
    """Documents du client connecté."""

    def __init__(self, services: Services, vue: VueClient) -> None:
        super().__init__(services, vue)
        self._vue = vue
        self._titulaire = services.utilisateurs.profil()
        self._tous = services.comptes.mes_comptes_et_clotures()
        self._ibans = {c.id: c.iban for c in self._tous}

    def _documents(self) -> dict[str, Callable[[], tuple[str, Document]]]:
        return {
            "bilan": self._bilan, "rib": self._rib, "recu": self._recu, "releve": self._releve,
        }

    def _bilan(self) -> tuple[str, Document]:
        operations = self._services.operations.historique()
        comptes = self._services.comptes.mes_comptes()
        total = sum((c.solde for c in comptes), Decimal("0.00"))
        points = points_solde(operations, set(self._ibans), total)
        return f"Bilan {self._titulaire.nom_complet}", modeles.bilan(
            self._titulaire, comptes, [(p.date, p.solde) for p in points],
            operations[:OPERATIONS_BILAN], self._ibans, self._edite_le,
        )

    def _rib(self) -> tuple[str, Document]:
        compte = self._services.comptes.mon_compte(
            _selection(self._vue.comptes.selection(), "un compte")
        )
        return f"RIB {compte.libelle_type} {compte.iban[-3:]}", modeles.rib(
            self._titulaire, compte, self._edite_le
        )

    def _recu(self) -> tuple[str, Document]:
        operation, annulee = self._services.operations.recu(
            _selection(self._vue.historique.selection(), "une opération")
        )
        return f"Reçu {operation.id}", modeles.recu(
            self._titulaire, operation, self._ibans, annulee, self._edite_le
        )

    def _releve(self) -> tuple[str, Document]:
        compte_id, type_operation, debut, fin = filtres(self._vue)
        operations = self._services.operations.historique(compte_id, type_operation, debut, fin)
        selection = [
            "Tous les comptes" if compte_id is None else "Un compte",
            type_operation.libelle if type_operation else "toutes les opérations",
        ]
        if debut.strip():
            selection.append(f"du {debut.strip()}")
        if fin.strip():
            selection.append(f"jusqu'au {fin.strip()}")
        return f"Relevé {self._titulaire.nom_complet}", modeles.releve(
            self._titulaire, [c for c in self._tous if compte_id in (None, c.id)],
            operations, self._ibans, ", ".join(selection), self._edite_le,
        )


class ExportAdmin(Export):
    """Documents de l'administrateur."""

    def __init__(self, services: Services, vue: VueAdmin) -> None:
        super().__init__(services, vue)
        self._vue = vue
        self._admin = services.administration

    def _documents(self) -> dict[str, Callable[[], tuple[str, Document]]]:
        return {
            "liste_clients": self._liste_clients,
            "fiche_client": self._fiche_client,
            "liste_comptes": self._liste_comptes,
            "releve": self._releve,
            "rapport": self._rapport,
        }

    def _liste_clients(self) -> tuple[str, Document]:
        """Les clients affichés : la recherche en cours est respectée."""
        lignes = []
        for client_id in self._vue.clients.identifiants():
            ouverts = [c for c in self._admin.comptes_du_client(client_id) if not c.est_cloture]
            lignes.append((
                self._admin.client(client_id), len(ouverts),
                sum((c.solde for c in ouverts), Decimal("0.00")),
            ))
        tous = len(lignes) == len(self._admin.clients())
        titre = f"{'Tous les clients' if tous else 'Résultat de la recherche'} : {len(lignes)}"
        return "Clients", modeles.liste_clients(lignes, titre, self._edite_le)

    def _fiche_client(self) -> tuple[str, Document]:
        client = self._admin.client(_selection(self._vue.clients.selection(), "un client"))
        return f"Fiche {client.nom_complet}", modeles.fiche_client(
            client, self._admin.comptes_du_client(client.id), self._edite_le
        )

    def _liste_comptes(self) -> tuple[str, Document]:
        """Les comptes affichés : tous, ou ceux d'un seul client."""
        noms = {u.id: u.nom_complet for u in self._admin.clients()}
        comptes = [self._admin.compte(i) for i in self._vue.comptes.identifiants()]
        return "Comptes", modeles.liste_comptes(
            [(noms.get(c.proprietaire_id, "?"), c) for c in comptes],
            f"Nombre de comptes : {len(comptes)}", self._edite_le,
        )

    def _releve(self) -> tuple[str, Document]:
        compte = self._admin.compte(_selection(self._vue.comptes.selection(), "un compte"))
        titulaire = self._admin.client(compte.proprietaire_id)
        return f"Relevé {titulaire.nom_complet} {compte.iban[-3:]}", modeles.releve(
            titulaire, [compte], self._admin.historique_compte(compte.id),
            {c.id: c.iban for c in self._admin.comptes()}, "Toutes les opérations du compte",
            self._edite_le,
        )

    def _rapport(self) -> tuple[str, Document]:
        return "Rapport d'activité", modeles.rapport(
            self._admin.statistiques(), self._services.statistiques.activite(),
            self._services.comptes.types_disponibles(), self._edite_le,
        )
