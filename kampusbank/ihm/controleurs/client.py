"""Contrôleur de l'espace client."""

import tkinter as tk
from collections.abc import Callable
from decimal import Decimal

from kampusbank.config.assemblage import Services
from kampusbank.domaine.exceptions import ValidationError
from kampusbank.domaine.montants import euros
from kampusbank.domaine.transaction import TypeTransaction
from kampusbank.ihm.controleurs.base import (
    LIBELLES_STATUTS,
    LIBELLES_TYPES,
    enregistrer_profil,
    ligne_compte,
    lignes_historique,
    proteger,
    valeurs_personnelles,
)
from kampusbank.ihm.vues.client import VueClient


def _identifiant(valeur: str | int | None) -> int:
    if valeur is None or valeur == "":
        raise ValidationError("Veuillez d'abord sélectionner un compte.")
    return int(valeur)


class ControleurClient:
    """Relie la vue client aux services."""

    def __init__(
        self, parent: tk.Misc, services: Services, deconnecter: Callable[[], None]
    ) -> None:
        self._services = services
        actions: dict[str, Callable[[], None]] = {"deconnexion": deconnecter}
        for nom in ("detail", "supprimer", "ouvrir", "deposer", "retirer", "virer",
                    "virer_iban", "filtrer", "profil"):
            actions[nom] = self._action(getattr(self, f"_{nom}"))
        self.vue = VueClient(parent, actions)
        self.vue.type_compte.definir(services.comptes.types_disponibles())
        self.vue.filtre_type.definir(
            {"": "Tous les types", **{t.name: LIBELLES_TYPES[t] for t in TypeTransaction}}
        )
        self.rafraichir()

    def _action(self, methode: Callable[[], None]) -> Callable[[], None]:
        def executer() -> None:
            proteger(self.vue, methode)

        return executer

    def rafraichir(self) -> None:
        """Recharge les données affichées."""
        user = self._services.utilisateurs.profil()
        comptes = self._services.comptes.mes_comptes()
        self.vue.titre.configure(text=f"Bonjour {user.nom_complet}")
        self.vue.informations.configure(
            text=f"{user.email}   •   {user.telephone}\n"
            f"{user.adresse}   •   Né(e) le {user.date_naissance:%d/%m/%Y}"
        )
        operations = self._services.operations.historique()
        self.vue.indicateurs.definir(
            euros(sum((c.solde for c in comptes), Decimal(0))),
            str(len(comptes)),
            f"{operations[0].date:%d/%m/%Y}" if operations else "Aucune",
        )
        lignes = [(c.id, ligne_compte(c)) for c in comptes]
        self.vue.resume.remplir(lignes)
        self.vue.comptes.remplir(lignes)
        choix = {str(c.id): f"{c.libelle_type} — {c.iban} ({euros(c.solde)})" for c in comptes}
        self.vue.source.definir(choix)
        self.vue.destinataire.definir(choix)
        clotures = {
            str(c.id): f"{c.libelle_type} — {c.iban} (clôturé)"
            for c in self._services.comptes.mes_comptes_et_clotures() if c.est_cloture
        }
        self.vue.filtre_compte.definir({"": "Tous mes comptes", **choix, **clotures})
        self.vue.profil.remplir(valeurs_personnelles(user))
        try:
            self._filtrer()
        except ValidationError:
            # Une période mal saisie ne doit pas faire croire que l'opération a échoué.
            self.vue.periode.vider()
            self._filtrer()

    def _detail(self) -> None:
        compte = self._services.comptes.mon_compte(_identifiant(self.vue.comptes.selection()))
        self.vue.afficher_info(
            f"{compte.libelle_type}\nIBAN : {compte.iban}\nSolde : {euros(compte.solde)}\n"
            f"Statut : {LIBELLES_STATUTS[compte.statut]}\n"
            f"Créé le {compte.date_creation:%d/%m/%Y à %H:%M}"
        )

    def _ouvrir(self) -> None:
        self._services.comptes.ouvrir(self.vue.type_compte.cle())
        self.rafraichir()
        self.vue.afficher_info("Compte ouvert.")

    def _supprimer(self) -> None:
        compte_id = _identifiant(self.vue.comptes.selection())
        if self.vue.confirmer("Supprimer ce compte ? Son historique restera consultable."):
            self._services.comptes.supprimer(compte_id)
            self.rafraichir()

    def _terminer(self, message: str) -> None:
        self.vue.saisie.vider()
        self.vue.beneficiaire.vider()
        self.rafraichir()
        self.vue.afficher_info(message)

    def _deposer(self) -> None:
        s = self.vue.saisie.valeurs()
        self._services.operations.deposer(
            _identifiant(self.vue.source.cle()), s["montant"], s["libelle"]
        )
        self._terminer("Dépôt effectué.")

    def _retirer(self) -> None:
        s = self.vue.saisie.valeurs()
        self._services.operations.retirer(
            _identifiant(self.vue.source.cle()), s["montant"], s["libelle"]
        )
        self._terminer("Retrait effectué.")

    def _virer(self) -> None:
        s = self.vue.saisie.valeurs()
        self._services.operations.virer(
            _identifiant(self.vue.source.cle()),
            _identifiant(self.vue.destinataire.cle()),
            s["montant"],
            s["libelle"],
        )
        self._terminer("Virement effectué.")

    def _virer_iban(self) -> None:
        s = self.vue.saisie.valeurs()
        self._services.operations.virer_par_iban(
            _identifiant(self.vue.source.cle()),
            self.vue.beneficiaire.valeurs()["iban"],
            s["montant"],
            s["libelle"],
        )
        self._terminer("Virement effectué.")

    def _filtrer(self) -> None:
        compte = self.vue.filtre_compte.cle()
        type_choisi = self.vue.filtre_type.cle()
        periode = self.vue.periode.valeurs()
        transactions = self._services.operations.historique(
            int(compte) if compte else None,
            TypeTransaction[type_choisi] if type_choisi else None,
            periode["debut"],
            periode["fin"],
        )
        ibans = {c.id: c.iban for c in self._services.comptes.mes_comptes_et_clotures()}
        self.vue.historique.remplir(lignes_historique(transactions, ibans))

    def _profil(self) -> None:
        enregistrer_profil(self.vue.profil, self._services.utilisateurs)
        self.rafraichir()
        self.vue.afficher_info("Profil mis à jour.")
