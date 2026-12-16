"""Présentation des montants à la française."""

import math
from decimal import Decimal

_ESPACE_INSECABLE = " "


def euros(montant: Decimal) -> str:
    """Formate un montant : Decimal("1500") devient « 1 500,00 € »."""
    texte = f"{montant:,.2f}".replace(",", _ESPACE_INSECABLE).replace(".", ",")
    return f"{texte}{_ESPACE_INSECABLE}€"


def graduations(maximum: Decimal) -> list[int]:
    """Repères d'un axe, de 0 à `maximum` : l'écart vaut 1, 2 ou 5 fois une puissance de 10."""
    ecart = 1
    while ecart * 4 < maximum:
        ecart = ecart * 5 // 2 if str(ecart)[0] == "2" else ecart * 2
    return [rang * ecart for rang in range(max(1, math.ceil(maximum / ecart)) + 1)]
