"""Chiffres des graphiques de l'administrateur."""

from collections import defaultdict
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal

from kampusbank.domaine.compte import CompteBancaire
from kampusbank.domaine.transaction import TypeTransaction
from kampusbank.domaine.user import User
from kampusbank.persistance.depot import Depot
from kampusbank.service.historique import sans_annulations
from kampusbank.service.securite import Session

NOMBRE_MOIS = 6
NOMBRE_CLIENTS = 5
ZERO = Decimal("0.00")


@dataclass(frozen=True)
class Mois:
    """Argent entré et sorti de la banque pendant un mois."""

    debut: date
    depots: Decimal
    retraits: Decimal


@dataclass(frozen=True)
class TypeOuvert:
    """Comptes ouverts d'un même type."""

    code: str
    nombre: int
    solde: Decimal


@dataclass(frozen=True)
class Activite:
    """Données des graphiques."""

    mois: list[Mois]
    totaux: list[tuple[date, Decimal]]
    types: list[TypeOuvert]
    clients: list[tuple[User, Decimal]]


def _mois_precedent(debut: date) -> date:
    return (debut - timedelta(days=1)).replace(day=1)


class StatistiqueService:
    """Activité de la banque, réservée à l'administrateur (RG2)."""

    def __init__(self, depot: Depot, session: Session) -> None:
        self._depot = depot
        self._session = session

    def activite(self) -> Activite:
        """Les six derniers mois d'activité et la situation actuelle."""
        self._session.exiger_admin()
        dates = [t.date.date() for t in self._depot.transactions()]
        debuts = [max(dates).replace(day=1)] if dates else []
        while debuts and len(debuts) < NOMBRE_MOIS and debuts[0] > min(dates):
            debuts.insert(0, _mois_precedent(debuts[0]))
        return Activite(
            mois=self._mois(debuts),
            totaux=self._totaux(max(min(dates), debuts[0]), max(dates)) if dates else [],
            types=self._types(),
            clients=self._clients(),
        )

    def _mois(self, debuts: list[date]) -> list[Mois]:
        """Les opérations annulées ne comptent pas, comme pour la somme des dépôts."""
        sommes: defaultdict[tuple[date, TypeTransaction], Decimal] = defaultdict(lambda: ZERO)
        for t in sans_annulations(self._depot.transactions()):
            sommes[t.date.date().replace(day=1), t.type] += t.montant
        return [
            Mois(m, sommes[m, TypeTransaction.DEPOT], sommes[m, TypeTransaction.RETRAIT])
            for m in debuts
        ]

    def _totaux(self, debut: date, fin: date) -> list[tuple[date, Decimal]]:
        """Total des soldes à la fin de chaque jour, en remontant depuis le total actuel."""
        transactions = self._depot.transactions()
        comptes = {
            i for t in transactions for i in (t.compte_source_id, t.compte_destinataire_id)
            if i is not None
        }
        effets: defaultdict[date, Decimal] = defaultdict(lambda: ZERO)
        for t in transactions:
            effets[t.date.date()] += t.effet(comptes)
        total = sum((c.solde for c in self._depot.comptes()), ZERO)
        totaux = []
        jour = fin
        while jour >= debut:
            totaux.append((jour, total))
            total -= effets[jour]
            jour -= timedelta(days=1)
        return totaux[::-1]

    def _types(self) -> list[TypeOuvert]:
        ouverts = [c for c in self._depot.comptes() if not c.est_cloture]
        return [
            TypeOuvert(
                code,
                sum(c.type == code for c in ouverts),
                sum((c.solde for c in ouverts if c.type == code), ZERO),
            )
            for code in CompteBancaire.types_disponibles()
        ]

    def _clients(self) -> list[tuple[User, Decimal]]:
        """Clients dont les soldes cumulés sont les plus élevés."""
        soldes: defaultdict[int, Decimal] = defaultdict(lambda: ZERO)
        for compte in self._depot.comptes():
            soldes[compte.proprietaire_id] += compte.solde
        clients = [(u, soldes[u.id]) for u in self._depot.users() if not u.admin]
        return sorted(clients, key=lambda c: c[1], reverse=True)[:NOMBRE_CLIENTS]
