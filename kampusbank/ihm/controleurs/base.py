"""Outils communs aux contrôleurs."""

from collections.abc import Callable
from typing import Protocol

from kampusbank.domaine.compte import CompteBancaire, StatutCompte
from kampusbank.domaine.exceptions import KampusBankError
from kampusbank.domaine.montants import euros
from kampusbank.domaine.transaction import Transaction, TypeTransaction
from kampusbank.domaine.user import User
from kampusbank.domaine.validation import SaisiePersonnelle
from kampusbank.ihm.vues.composants import Formulaire
from kampusbank.ihm.vues.style import (
    BLEU,
    GRIS,
    GRIS_PALE,
    ROUGE,
    ROUGE_PALE,
    TEXTE,
    VERT,
    VERT_PALE,
)
from kampusbank.ihm.vues.tableau import Cellule
from kampusbank.ihm.vues.visuels import FicheCompte
from kampusbank.service.utilisateurs import UtilisateurService

LIBELLES_TYPES = {
    TypeTransaction.DEPOT: "Dépôt",
    TypeTransaction.RETRAIT: "Retrait",
    TypeTransaction.VIREMENT_EMIS: "Virement émis",
    TypeTransaction.VIREMENT_RECU: "Virement reçu",
    TypeTransaction.ANNULATION: "Annulation",
}
ICONES_TYPES = {
    TypeTransaction.DEPOT: "depot",
    TypeTransaction.RETRAIT: "retrait",
    TypeTransaction.VIREMENT_EMIS: "emis",
    TypeTransaction.VIREMENT_RECU: "recu",
    TypeTransaction.ANNULATION: "annuler",
}
LIBELLES_STATUTS = {
    StatutCompte.ACTIF: "Actif",
    StatutCompte.BLOQUE: "Bloqué",
    StatutCompte.CLOTURE: "Clôturé",
}
COULEURS_STATUTS = {
    StatutCompte.ACTIF: (VERT, VERT_PALE),
    StatutCompte.BLOQUE: (ROUGE, ROUGE_PALE),
    StatutCompte.CLOTURE: (GRIS, GRIS_PALE),
}


class AfficheErreurs(Protocol):
    """Écran capable de montrer une erreur."""

    def afficher_erreur(self, message: str) -> None:
        """Affiche un message d'erreur."""

    def effacer_messages(self) -> None:
        """Retire les messages précédents."""


def proteger(vue: AfficheErreurs, action: Callable[[], None]) -> bool:
    """Exécute une action et affiche l'éventuelle erreur métier (EC4)."""
    vue.effacer_messages()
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


def fiche_compte(compte: CompteBancaire, titulaire: str = "") -> FicheCompte:
    """Prépare l'affichage d'un compte."""
    return FicheCompte(
        id=compte.id,
        code=compte.type,
        type=compte.libelle_type,
        iban=compte.iban,
        solde=compte.solde,
        statut=LIBELLES_STATUTS[compte.statut],
        actif=compte.statut is StatutCompte.ACTIF,
        ouvert_le=f"{compte.date_creation:%d/%m/%Y}",
        titulaire=titulaire,
    )


def cellules_compte(compte: CompteBancaire) -> tuple[Cellule, ...]:
    """Cases « compte, statut, solde » d'un tableau."""
    fiche = fiche_compte(compte)
    couleur, fond = COULEURS_STATUTS[compte.statut]
    return (
        Cellule(fiche.type, fiche.iban, symbole="carte", teinte=fiche.couleur_type),
        Cellule(fiche.statut, couleur=couleur, pastille=fond),
        Cellule(euros(fiche.solde), gras=True),
    )


def _cellule_operation(transaction: Transaction, avec_date: bool) -> Cellule:
    """Case principale : le libellé saisi, ou à défaut le type d'opération."""
    type_operation = LIBELLES_TYPES[transaction.type]
    details = [type_operation] if transaction.libelle else []
    if avec_date:
        details.insert(0, f"{transaction.date:%d/%m/%Y}")
    recue = transaction.type in (TypeTransaction.DEPOT, TypeTransaction.VIREMENT_RECU)
    return Cellule(
        transaction.libelle or type_operation,
        " · ".join(details),
        symbole=ICONES_TYPES[transaction.type],
        teinte=VERT if recue else BLEU,
    )


def _cellule_comptes(transaction: Transaction, ibans: dict[int, str]) -> Cellule:
    """Case « de, vers »."""
    extremites = [
        f"{mot} {ibans[compte_id]}" if compte_id in ibans else inconnu
        for mot, inconnu, compte_id in (
            ("De", "D'un compte externe ou clos", transaction.compte_source_id),
            ("Vers", "Vers un compte externe ou clos", transaction.compte_destinataire_id),
        )
        if compte_id is not None
    ]
    return Cellule(extremites[0], couleur=TEXTE, detail=" ".join(extremites[1:]))


def _cellule_montant(transaction: Transaction, comptes: set[int]) -> Cellule:
    """Case du montant, avec son signe : une somme reçue est aussi en vert."""
    effet = transaction.effet(comptes)
    signe = "+ " if effet > 0 else "− " if effet < 0 else ""
    return Cellule(
        f"{signe}{euros(transaction.montant)}", gras=True, couleur=VERT if effet > 0 else TEXTE
    )


def ligne_courte(transaction: Transaction, comptes: set[int]) -> tuple[Cellule, ...]:
    """Opération en deux cases, pour un tableau étroit."""
    return (_cellule_operation(transaction, avec_date=True), _cellule_montant(transaction, comptes))


def ligne_operation(
    transaction: Transaction, ibans: dict[int, str], comptes: set[int]
) -> tuple[Cellule, ...]:
    """Opération en trois cases, vue depuis `comptes`."""
    operation, montant = ligne_courte(transaction, comptes)
    return (operation, _cellule_comptes(transaction, ibans), montant)


def ligne_historique(
    transaction: Transaction, ibans: dict[int, str], comptes: set[int]
) -> tuple[Cellule, ...]:
    """Opération en quatre cases, avec la date et l'heure à part."""
    return (
        _cellule_operation(transaction, avec_date=False),
        Cellule(f"{transaction.date:%d/%m/%Y}", f"{transaction.date:%H:%M}"),
        _cellule_comptes(transaction, ibans),
        _cellule_montant(transaction, comptes),
    )
