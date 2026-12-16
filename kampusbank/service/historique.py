"""Filtrage de l'historique des transactions."""

from collections.abc import Iterable
from datetime import date

from kampusbank.domaine.exceptions import ValidationError
from kampusbank.domaine.transaction import Transaction, TypeTransaction
from kampusbank.domaine.validation import lire_date


def sans_annulations(transactions: Iterable[Transaction]) -> list[Transaction]:
    """Retire les annulations et les opérations qu'elles ont annulées."""
    toutes = list(transactions)
    annulees = {t.reference_id for t in toutes if t.type is TypeTransaction.ANNULATION}
    return [
        t
        for t in toutes
        if t.type is not TypeTransaction.ANNULATION
        and t.id not in annulees
        and (t.reference_id is None or t.reference_id not in annulees)
    ]


def filtrer(
    transactions: Iterable[Transaction],
    comptes_ids: set[int],
    type_transaction: TypeTransaction | None = None,
    debut: str = "",
    fin: str = "",
) -> list[Transaction]:
    """Transactions des comptes donnés, de la plus récente à la plus ancienne."""
    date_debut: date | None = lire_date(debut) if debut.strip() else None
    date_fin: date | None = lire_date(fin) if fin.strip() else None
    if date_debut and date_fin and date_debut > date_fin:
        raise ValidationError("La date de début doit précéder la date de fin.")
    resultat = [
        t
        for t in transactions
        if any(t.concerne(c) for c in comptes_ids)
        and (type_transaction is None or t.type is type_transaction)
        and (date_debut is None or t.date.date() >= date_debut)
        and (date_fin is None or t.date.date() <= date_fin)
    ]
    return sorted(resultat, key=lambda t: (t.date, t.id), reverse=True)
