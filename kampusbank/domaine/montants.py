"""Présentation des montants à la française."""

from decimal import Decimal

_ESPACE_INSECABLE = " "


def euros(montant: Decimal) -> str:
    """Formate un montant : Decimal("1500") devient « 1 500,00 € »."""
    texte = f"{montant:,.2f}".replace(",", _ESPACE_INSECABLE).replace(".", ",")
    return f"{texte}{_ESPACE_INSECABLE}€"
