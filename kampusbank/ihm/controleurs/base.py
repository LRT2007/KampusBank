"""Outils communs aux contrôleurs."""

from collections.abc import Callable

from kampusbank.domaine.compte import CompteBancaire, StatutCompte
from kampusbank.domaine.exceptions import KampusBankError
from kampusbank.domaine.montants import euros
from kampusbank.domaine.transaction import Transaction, TypeTransaction
from kampusbank.domaine.user import User
from kampusbank.domaine.validation import SaisiePersonnelle
from kampusbank.ihm.vues.composants import Formulaire, Vue
from kampusbank.service.utilisateurs import UtilisateurService

LIBELLES_TYPES = {
    TypeTransaction.DEPOT: "Dépôt",
    TypeTransaction.RETRAIT: "Retrait",
    TypeTransaction.VIREMENT_EMIS: "Virement émis",
    TypeTransaction.VIREMENT_RECU: "Virement reçu",
    TypeTransaction.ANNULATION: "Annulation",
}
LIBELLES_STATUTS = {
    StatutCompte.ACTIF: "Actif",
    StatutCompte.BLOQUE: "Bloqué",
    StatutCompte.CLOTURE: "Clôturé",
}


def proteger(vue: Vue, action: Callable[[], None]) -> bool:
    """Exécute une action et affiche l'éventuelle erreur métier (EC4)."""
    try:
        action()
    except KampusBankError as erreur:
        vue.afficher_erreur(str(erreur))
        return False
    return True


def valeurs_personnelles(user: User) -> dict[str, str]:
    """Prépare les champs d'un formulaire."""
    return {
        "nom": user.nom,
        "prenom": user.prenom,
        "email": user.email,
        "telephone": user.telephone,
        "adresse": user.adresse,
        "date_naissance": f"{user.date_naissance:%d/%m/%Y}",
    }


def enregistrer_profil(formulaire: Formulaire, utilisateurs: UtilisateurService) -> None:
    """Enregistre le formulaire de profil de l'utilisateur connecté."""
    valeurs = formulaire.valeurs()
    actuel, nouveau = valeurs.pop("mot_de_passe_actuel"), valeurs.pop("mot_de_passe")
    utilisateurs.modifier_profil(SaisiePersonnelle(**valeurs), nouveau, actuel)


def ligne_compte(compte: CompteBancaire) -> tuple[str, ...]:
    """Colonnes d'un compte."""
    return (
        compte.libelle_type,
        compte.iban,
        euros(compte.solde),
        LIBELLES_STATUTS[compte.statut],
        f"{compte.date_creation:%d/%m/%Y}",
    )


def lignes_historique(
    transactions: list[Transaction], ibans: dict[int, str]
) -> list[tuple[int, tuple[str, ...]]]:
    """Lignes du tableau d'historique."""
    def nom(compte_id: int | None) -> str:
        if compte_id is None:
            return "—"
        return ibans.get(compte_id, "compte externe ou clos")

    return [
        (
            t.id,
            (
                f"{t.date:%d/%m/%Y %H:%M}",
                LIBELLES_TYPES[t.type],
                euros(t.montant),
                t.libelle,
                nom(t.compte_source_id),
                nom(t.compte_destinataire_id),
            ),
        )
        for t in transactions
    ]
