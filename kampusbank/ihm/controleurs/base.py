"""Outils communs aux contrôleurs."""

from collections.abc import Callable

from kampusbank.domaine.compte import CompteBancaire
from kampusbank.domaine.exceptions import KampusBankError
from kampusbank.domaine.transaction import Transaction
from kampusbank.domaine.user import User
from kampusbank.ihm.vues.composants import Vue


def proteger(vue: Vue, action: Callable[[], None]) -> bool:
    """Exécute une action et affiche l'éventuelle erreur métier (EC4)."""
    try:
        action()
    except KampusBankError as erreur:
        vue.afficher_erreur(str(erreur))
        return False
    return True


def euros(montant: object) -> str:
    """Formate un montant."""
    return f"{montant} €"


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


def ligne_compte(compte: CompteBancaire) -> tuple[str, ...]:
    """Colonnes d'un compte."""
    return (
        compte.libelle_type,
        compte.iban,
        euros(compte.solde),
        compte.statut.value,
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
                t.type.value,
                euros(t.montant),
                nom(t.compte_source_id),
                nom(t.compte_destinataire_id),
                t.libelle,
            ),
        )
        for t in transactions
    ]
