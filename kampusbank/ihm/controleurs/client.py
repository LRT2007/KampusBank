"""Contrôleur de l'espace client."""

import tkinter as tk
from collections.abc import Callable
from decimal import Decimal
from functools import partial

from kampusbank.config.assemblage import Services
from kampusbank.domaine.exceptions import ValidationError
from kampusbank.domaine.montants import euros
from kampusbank.domaine.transaction import Transaction, TypeTransaction
from kampusbank.domaine.validation import valider_montant
from kampusbank.ihm.controleurs.base import (
    cellules_compte,
    enregistrer_profil,
    fiche_compte,
    ligne_courte,
    ligne_historique,
    proteger,
    valeurs_personnelles,
)
from kampusbank.ihm.vues.client import VueClient
from kampusbank.ihm.vues.graphiques import PointSolde

OPERATIONS_RECENTES = 8
PALIERS_COURBE = 12


def _identifiant(valeur: str | int | None) -> int:
    if valeur is None or valeur == "":
        raise ValidationError("Veuillez d'abord sélectionner un compte.")
    return int(valeur)


def filtres(vue: VueClient) -> tuple[int | None, TypeTransaction | None, str, str]:
    """Filtres choisis sur la page Historique."""
    compte, type_choisi = vue.filtre_compte.cle(), vue.filtre_type.cle()
    periode = vue.periode.valeurs()
    return (
        int(compte) if compte else None,
        TypeTransaction[type_choisi] if type_choisi else None,
        periode["debut"],
        periode["fin"],
    )


def points_solde(
    operations: list[Transaction], comptes: set[int], total: Decimal
) -> list[PointSolde]:
    """Solde total après chaque opération, retrouvé en remontant depuis le solde actuel.

    Les deux lignes d'un virement entre ses propres comptes s'annulent : elles sont ignorées.
    """
    points: list[PointSolde] = []
    for operation in operations:
        if {operation.compte_source_id, operation.compte_destinataire_id} <= comptes:
            continue
        points.append(PointSolde(
            f"{operation.date:%d/%m/%Y}",
            operation.libelle or operation.type.libelle,
            total,
        ))
        total -= operation.effet(comptes)
    return points[:PALIERS_COURBE][::-1]


class ControleurClient:
    """Relie la vue client aux services."""

    def __init__(
        self, parent: tk.Misc, services: Services, deconnecter: Callable[[], None]
    ) -> None:
        self._services = services
        actions: dict[str, Callable[[], None]] = {
            "deconnexion": deconnecter,
            "choisir_compte": self._choisir_compte,
            "apercu": self._apercu,
        }
        for nom in ("copier", "historique", "supprimer", "ouvrir", "deposer", "retirer",
                    "virer", "virer_iban", "filtrer", "effacer_filtres", "profil"):
            actions[nom] = self._action(getattr(self, f"_{nom}"))
        for nom in ("bilan", "rib", "recu", "releve"):
            actions[nom] = self._action(partial(self._exporter, nom))
        self._prete = False
        self.vue = VueClient(
            parent,
            actions,
            services.comptes.types_disponibles(),
            {"": "Tous les types", **{t.name: t.libelle for t in TypeTransaction}},
        )
        self._prete = True
        self.rafraichir()

    def _action(self, methode: Callable[[], None]) -> Callable[[], None]:
        def executer() -> None:
            proteger(self.vue, methode)

        return executer

    def rafraichir(self) -> None:
        """Recharge les données affichées."""
        user = self._services.utilisateurs.profil()
        comptes = self._services.comptes.mes_comptes()
        tous = self._services.comptes.mes_comptes_et_clotures()
        self.vue.menu.identifier(user.nom_complet, "Client")
        self.vue.titre.configure(text=f"Bonjour {user.prenom}")
        self._remplir_tableau_de_bord({c.id for c in tous})
        self.vue.comptes.remplir([(c.id, cellules_compte(c)) for c in comptes])
        choix = {str(c.id): f"{c.libelle_type} — {c.iban} ({euros(c.solde)})" for c in comptes}
        self.vue.source.definir(choix)
        clotures = {
            str(c.id): f"{c.libelle_type} — {c.iban} (clôturé)" for c in tous if c.est_cloture
        }
        self.vue.filtre_compte.definir({"": "Tous mes comptes", **choix, **clotures})
        self.vue.profil.remplir(valeurs_personnelles(user))
        self._apercu()
        try:
            self._filtrer()
        except ValidationError:
            # Une période mal saisie ne doit pas faire croire que l'opération a échoué.
            self.vue.periode.vider()
            self._filtrer()

    def _remplir_tableau_de_bord(self, ids: set[int]) -> None:
        comptes = self._services.comptes.mes_comptes()
        operations = self._services.operations.historique()
        total = sum((c.solde for c in comptes), Decimal(0))
        self.vue.solde_total.configure(text=euros(total))
        pluriel = "s" if len(comptes) > 1 else ""
        self.vue.nombre_comptes.configure(
            text=f"sur {len(comptes)} compte{pluriel}" if comptes else "Aucun compte ouvert"
        )
        self.vue.cartes.definir([fiche_compte(c) for c in comptes])
        self.vue.dernieres.remplir(
            [(t.id, ligne_courte(t, ids)) for t in operations[:OPERATIONS_RECENTES]]
        )
        self.vue.courbe.definir(points_solde(operations, ids, total))

    # --- comptes ---

    def _choisir_compte(self) -> None:
        compte_id = self.vue.comptes.selection()
        self.vue.montrer_detail(
            None if compte_id is None
            else fiche_compte(self._services.comptes.mon_compte(compte_id))
        )

    def _copier(self) -> None:
        compte = self._services.comptes.mon_compte(_identifiant(self.vue.comptes.selection()))
        self.vue.clipboard_clear()
        self.vue.clipboard_append(compte.iban)
        self.vue.afficher_info("IBAN copié.")

    def _historique(self) -> None:
        compte_id = _identifiant(self.vue.comptes.selection())
        self._vider_filtres()
        self.vue.filtre_compte.choisir(str(compte_id))
        self._filtrer()
        self.vue.menu.montrer("Historique")

    def _ouvrir(self) -> None:
        compte = self._services.comptes.ouvrir(self.vue.type_compte.cle())
        self.rafraichir()
        self.vue.comptes.selectionner(compte.id)
        self.vue.afficher_info(f"{compte.libelle_type} ouvert.")

    def _supprimer(self) -> None:
        compte = self._services.comptes.mon_compte(_identifiant(self.vue.comptes.selection()))
        if self.vue.confirmer(
            "Supprimer ce compte ?",
            f"{compte.libelle_type} {compte.iban}\n\n"
            "Le compte doit être vide. Son historique restera consultable.",
            "Supprimer le compte",
        ):
            self._services.comptes.supprimer(compte.id)
            self.rafraichir()
            self.vue.afficher_info("Compte supprimé.")

    # --- opérations ---

    def _apercu(self) -> None:
        """Met à jour le compte utilisé, les destinataires possibles et le solde prévu."""
        if not self._prete:
            return
        source = self.vue.source.cle()
        self.vue.destinataire.definir({
            str(c.id): f"{c.libelle_type} — {c.iban} ({euros(c.solde)})"
            for c in self._services.comptes.mes_comptes() if str(c.id) != source
        })
        if not source:
            self.vue.montrer_apercu(None, "—", True)
            return
        compte = self._services.comptes.mon_compte(int(source))
        try:
            montant = valider_montant(self.vue.saisie.valeurs()["montant"])
        except ValidationError:
            montant = Decimal(0)
        solde = compte.solde
        solde += montant if self.vue.operation.cle() == "depot" else -montant
        self.vue.montrer_apercu(
            fiche_compte(compte), euros(solde) if solde >= 0 else "Solde insuffisant", solde >= 0
        )

    def _terminer(self, message: str) -> None:
        self.vue.saisie.vider()
        self.vue.beneficiaire.vider()
        self.rafraichir()
        self.vue.afficher_info(message)

    def _deposer(self) -> None:
        s = self.vue.saisie.valeurs()
        operation = self._services.operations.deposer(
            _identifiant(self.vue.source.cle()), s["montant"], s["libelle"]
        )
        self._terminer(f"Dépôt de {euros(operation.montant)} effectué.")

    def _retirer(self) -> None:
        s = self.vue.saisie.valeurs()
        operation = self._services.operations.retirer(
            _identifiant(self.vue.source.cle()), s["montant"], s["libelle"]
        )
        self._terminer(f"Retrait de {euros(operation.montant)} effectué.")

    def _virer(self) -> None:
        s = self.vue.saisie.valeurs()
        destinataire = self.vue.destinataire.cle()
        if not destinataire:
            raise ValidationError("Ouvrez un second compte pour virer entre vos comptes.")
        self._services.operations.virer(
            _identifiant(self.vue.source.cle()), int(destinataire), s["montant"], s["libelle"]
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

    # --- historique, documents et profil ---

    def _exporter(self, document: str) -> None:
        # Import tardif : la bibliothèque PDF met plus d'une seconde à se charger.
        from kampusbank.ihm.controleurs.export import ExportClient

        self.vue.configure(cursor="watch")
        self.vue.update_idletasks()
        try:
            ExportClient(self._services, self.vue).exporter(document)
        finally:
            self.vue.configure(cursor="")

    def _filtrer(self) -> None:
        compte = self.vue.filtre_compte.cle()
        transactions = self._services.operations.historique(*filtres(self.vue))
        ibans = {c.id: c.iban for c in self._services.comptes.mes_comptes_et_clotures()}
        vus = {int(compte)} if compte else set(ibans)
        self.vue.historique.remplir(
            [(t.id, ligne_historique(t, ibans, vus)) for t in transactions]
        )

    def _vider_filtres(self) -> None:
        self.vue.periode.vider()
        self.vue.filtre_compte.choisir("")
        self.vue.filtre_type.choisir("")

    def _effacer_filtres(self) -> None:
        self._vider_filtres()
        self._filtrer()

    def _profil(self) -> None:
        enregistrer_profil(self.vue.profil, self._services.utilisateurs)
        self.rafraichir()
        self.vue.afficher_info("Profil mis à jour.")
