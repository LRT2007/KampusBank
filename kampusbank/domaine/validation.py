"""Validation centralisée des saisies (EC5, RG14 à RG17)."""

import re
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from kampusbank.domaine.exceptions import ValidationError

_EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}")
_TELEPHONE = re.compile(r"[0-9]{10}")
_MONTANT = re.compile(r"([0-9]+|[0-9]{1,3}( [0-9]{3})+)([.,][0-9]+)?")
_CENTIME = Decimal("0.01")
_MONTANT_TECHNIQUE_MAX = Decimal("999999999999.99")


@dataclass(frozen=True)
class SaisiePersonnelle:
    """Informations personnelles telles que saisies (texte brut)."""

    nom: str
    prenom: str
    email: str
    telephone: str
    adresse: str
    date_naissance: str


@dataclass(frozen=True)
class DonneesPersonnelles:
    """Informations personnelles validées et normalisées."""

    nom: str
    prenom: str
    email: str
    telephone: str
    adresse: str
    date_naissance: date


def valider_obligatoire(valeur: str, champ: str) -> str:
    """Retourne la valeur sans espaces superflus, qui ne doit pas être vide."""
    valeur = valeur.strip()
    if not valeur:
        raise ValidationError(f"Le champ « {champ} » est obligatoire.")
    return valeur


def valider_email(email: str) -> str:
    """RG14 : vérifie le format et met l'email en minuscules."""
    email = email.strip().lower()
    if not _EMAIL.fullmatch(email):
        raise ValidationError("Format d'email invalide.")
    return email


def valider_telephone(telephone: str) -> str:
    """RG15 : exactement 10 chiffres."""
    telephone = telephone.strip()
    if not _TELEPHONE.fullmatch(telephone):
        raise ValidationError("Le téléphone doit contenir exactement 10 chiffres.")
    return telephone


def valider_mot_de_passe(mot_de_passe: str) -> str:
    """RG16 : au moins 8 caractères, 1 majuscule et 1 chiffre."""
    if (
        len(mot_de_passe) < 8
        or not any(c.isupper() for c in mot_de_passe)
        or not any(c.isdigit() for c in mot_de_passe)
    ):
        raise ValidationError(
            "Le mot de passe doit contenir au moins 8 caractères, 1 majuscule et 1 chiffre."
        )
    if len(mot_de_passe.encode("utf-8")) > 72:
        raise ValidationError("Le mot de passe est trop long (72 octets maximum).")
    return mot_de_passe


def _lire_montant(texte: str) -> Decimal:
    """Lit un montant saisi : « 1500 », « 1 500,50 » ou « 1500.50 »."""
    # split() reconnaît aussi les espaces insécables.
    texte = " ".join(texte.split())
    if not _MONTANT.fullmatch(texte):
        raise ValidationError("Le montant doit être un nombre positif, par exemple 1 500,50.")
    entiers, _, decimales = texte.replace(" ", "").replace(",", ".").partition(".")
    if len(decimales) > 2:
        # « 1.000 » est refusé plutôt que compris comme 1 €.
        raise ValidationError("Le montant ne peut pas avoir plus de 2 décimales.")
    return Decimal(f"{entiers}.{decimales or '00'}")


def valider_montant(montant: str | Decimal) -> Decimal:
    """RG17 : nombre positif avec 2 décimales au maximum."""
    valeur = _lire_montant(montant) if isinstance(montant, str) else montant
    if not valeur.is_finite() or valeur <= 0 or valeur > _MONTANT_TECHNIQUE_MAX:
        raise ValidationError("Le montant doit être un nombre positif raisonnable.")
    if valeur != valeur.quantize(_CENTIME):
        raise ValidationError("Le montant ne peut pas avoir plus de 2 décimales.")
    return valeur.quantize(_CENTIME)


def lire_date(texte: str) -> date:
    """Convertit une date saisie au format JJ/MM/AAAA ou AAAA-MM-JJ."""
    texte = texte.strip()
    correspondance = re.fullmatch(r"(\d{2})/(\d{2})/(\d{4})", texte)
    if correspondance:
        jour, mois, annee = correspondance.groups()
        texte = f"{annee}-{mois}-{jour}"
    try:
        return date.fromisoformat(texte)
    except ValueError:
        raise ValidationError("Date invalide (format attendu : JJ/MM/AAAA).") from None


def valider_donnees_personnelles(saisie: SaisiePersonnelle) -> DonneesPersonnelles:
    """Valide d'un bloc les informations d'inscription ou de profil."""
    naissance = lire_date(valider_obligatoire(saisie.date_naissance, "date de naissance"))
    if naissance >= date.today():
        raise ValidationError("La date de naissance doit être dans le passé.")
    return DonneesPersonnelles(
        nom=valider_obligatoire(saisie.nom, "nom"),
        prenom=valider_obligatoire(saisie.prenom, "prénom"),
        email=valider_email(saisie.email),
        telephone=valider_telephone(saisie.telephone),
        adresse=valider_obligatoire(saisie.adresse, "adresse"),
        date_naissance=naissance,
    )
