"""Les documents proposés : relevé, RIB, reçu, bilan, fiche client, listes et rapport."""

from collections.abc import Mapping, Sequence
from datetime import datetime
from decimal import Decimal

from kampusbank.documents.base import BLEU, COULEURS_COMPTES, ENCRE, Colonne, Document
from kampusbank.documents.graphiques import barres, courbe, repartition
from kampusbank.domaine.compte import CompteBancaire
from kampusbank.domaine.montants import euros
from kampusbank.domaine.transaction import Transaction
from kampusbank.domaine.user import User
from kampusbank.service.administration import Statistiques
from kampusbank.service.statistiques import Activite

COMPTE_INCONNU = "Compte externe ou clos"
COLONNES_COMPTES = (
    Colonne("Type", 32), Colonne("IBAN", 66), Colonne("Ouvert le", 24), Colonne("Statut", 20),
    Colonne("Solde", 32, a_droite=True),
)


def _somme(montants: Sequence[Decimal]) -> Decimal:
    return sum(montants, Decimal("0.00"))


def _signe(effet: Decimal, montant: Decimal) -> str:
    return f"{'+ ' if effet > 0 else '- ' if effet < 0 else ''}{euros(montant)}"


def _nombre_et_solde(nombre: int, solde: Decimal) -> str:
    return f"{nombre} compte{'s' if nombre > 1 else ''}, {euros(solde)}"


def _lignes_comptes(comptes: Sequence[CompteBancaire]) -> list[tuple[str, ...]]:
    return [
        (c.libelle_type, c.iban, f"{c.date_creation:%d/%m/%Y}", c.statut.libelle, euros(c.solde))
        for c in comptes
    ]


def _tableau_operations(
    document: Document,
    operations: Sequence[Transaction],
    ibans: Mapping[int, str],
    vus: set[int],
) -> None:
    """Liste des opérations, vues depuis les comptes `vus`."""
    lignes = []
    for t in operations:
        extremites = [
            f"{mot} : {ibans.get(compte_id, COMPTE_INCONNU)}"
            for mot, compte_id in (
                ("De", t.compte_source_id), ("Vers", t.compte_destinataire_id)
            )
            if compte_id is not None
        ]
        nom = f"{t.libelle}\n{t.type.libelle}" if t.libelle else t.type.libelle
        lignes.append((
            f"{t.date:%d/%m/%Y}", nom, "\n".join(extremites), _signe(t.effet(vus), t.montant)
        ))
    document.tableau(
        (Colonne("Date", 22), Colonne("Opération", 48), Colonne("Comptes", 74),
         Colonne("Montant", 30, a_droite=True)),
        lignes, "Aucune opération.",
    )


def releve(
    titulaire: User,
    comptes: Sequence[CompteBancaire],
    operations: Sequence[Transaction],
    ibans: Mapping[int, str],
    selection: str,
    edite_le: datetime,
) -> Document:
    """Relevé d'opérations d'un ou plusieurs comptes ; `selection` décrit les filtres."""
    document = Document("Relevé d'opérations", selection, edite_le)
    vus = {c.id for c in comptes}
    # Un virement entre deux comptes du relevé n'est ni une entrée ni une sortie d'argent.
    effets = [
        t.effet(vus) for t in operations
        if not {t.compte_source_id, t.compte_destinataire_id} <= vus
    ]
    renseignements = {"Titulaire": titulaire.nom_complet, "Adresse": titulaire.adresse}
    if len(comptes) == 1:
        renseignements["Compte"] = f"{comptes[0].libelle_type} - {comptes[0].iban}"
    document.informations(renseignements)
    document.chiffres({
        f"Solde au {edite_le:%d/%m/%Y}": euros(_somme([c.solde for c in comptes])),
        "Total reçu": euros(_somme([e for e in effets if e > 0])),
        "Total sorti": euros(_somme([-e for e in effets if e < 0])),
        "Opérations": str(len(operations)),
    })
    _tableau_operations(document, operations, ibans, vus)
    return document


def rib(titulaire: User, compte: CompteBancaire, edite_le: datetime) -> Document:
    """Relevé d'identité bancaire, à transmettre pour recevoir un virement."""
    document = Document(
        "Relevé d'identité bancaire", "À transmettre pour recevoir un virement KampusBank.",
        edite_le,
    )
    document.carte_compte(compte.type, compte.libelle_type, titulaire.nom_complet, compte.iban)
    document.informations({
        "Titulaire": titulaire.nom_complet,
        "Adresse": titulaire.adresse,
        "Type de compte": compte.libelle_type,
        "IBAN": compte.iban,
        "Ouvert le": f"{compte.date_creation:%d/%m/%Y}",
    })
    return document


def recu(
    titulaire: User,
    operation: Transaction,
    ibans: Mapping[int, str],
    annulee: bool,
    edite_le: datetime,
) -> Document:
    """Reçu d'une seule opération."""
    document = Document(
        "Reçu d'opération", f"{operation.type.libelle} n°{operation.id}", edite_le
    )
    document.chiffres({"Montant": euros(operation.montant)})
    renseignements = {
        "Client": titulaire.nom_complet,
        "Date": f"{operation.date:%d/%m/%Y à %H:%M}",
        "Type": operation.type.libelle,
        "Libellé": operation.libelle or "Aucun",
    }
    for nom, compte_id in (
        ("Compte débité", operation.compte_source_id),
        ("Compte crédité", operation.compte_destinataire_id),
    ):
        if compte_id is not None:
            renseignements[nom] = ibans.get(compte_id, COMPTE_INCONNU)
    renseignements["État"] = "Annulée par la banque" if annulee else "Effectuée"
    document.informations(renseignements)
    return document


def bilan(
    titulaire: User,
    comptes: Sequence[CompteBancaire],
    points: Sequence[tuple[str, Decimal]],
    operations: Sequence[Transaction],
    ibans: Mapping[int, str],
    edite_le: datetime,
) -> Document:
    """Situation d'un client : ses comptes, la courbe de son solde, ses dernières opérations."""
    document = Document("Bilan de mes comptes", titulaire.nom_complet, edite_le)
    document.chiffres({
        "Solde total": euros(_somme([c.solde for c in comptes])),
        "Comptes ouverts": str(len(comptes)),
    })
    document.section("Mes comptes")
    document.tableau(COLONNES_COMPTES, _lignes_comptes(comptes), "Aucun compte ouvert.")
    document.section("Évolution du solde", hauteur=80)
    courbe(document, points)
    document.section("Dernières opérations")
    _tableau_operations(document, operations, ibans, set(ibans))
    return document


def liste_clients(
    clients: Sequence[tuple[User, int, Decimal]], selection: str, edite_le: datetime
) -> Document:
    """Liste « client, nombre de comptes, solde total »."""
    document = Document("Liste des clients", selection, edite_le)
    document.tableau(
        (Colonne("Client", 42), Colonne("Email", 54), Colonne("Téléphone", 26),
         Colonne("Comptes", 20, a_droite=True), Colonne("Solde total", 32, a_droite=True)),
        [(u.nom_complet, u.email, u.telephone, str(nombre), euros(solde))
         for u, nombre, solde in clients],
        "Aucun client.",
    )
    return document


def fiche_client(
    client: User, comptes: Sequence[CompteBancaire], edite_le: datetime
) -> Document:
    """Coordonnées et comptes d'un client."""
    document = Document("Fiche client", client.nom_complet, edite_le)
    document.informations({
        "Email": client.email,
        "Téléphone": client.telephone,
        "Adresse": client.adresse,
        "Date de naissance": f"{client.date_naissance:%d/%m/%Y}",
    })
    document.section("Comptes")
    document.tableau(COLONNES_COMPTES, _lignes_comptes(comptes), "Aucun compte.")
    document.informations({"Solde total": euros(_somme([c.solde for c in comptes]))})
    return document


def liste_comptes(
    comptes: Sequence[tuple[str, CompteBancaire]], selection: str, edite_le: datetime
) -> Document:
    """Liste « titulaire, compte »."""
    document = Document("Liste des comptes", selection, edite_le)
    document.tableau(
        (Colonne("Titulaire", 36), Colonne("Type", 28), Colonne("IBAN", 64),
         Colonne("Statut", 18), Colonne("Solde", 28, a_droite=True)),
        [(nom, c.libelle_type, c.iban, c.statut.libelle, euros(c.solde)) for nom, c in comptes],
        "Aucun compte.",
    )
    return document


def rapport(
    chiffres: Statistiques, activite: Activite, types: Mapping[str, str], edite_le: datetime
) -> Document:
    """Rapport d'activité de la banque, avec les graphiques de la page Statistiques."""
    document = Document("Rapport d'activité", "Clients, comptes et mouvements.", edite_le)
    document.chiffres({
        "Clients": str(chiffres.nombre_clients),
        "Comptes ouverts": str(chiffres.nombre_comptes),
        "Total des soldes": euros(chiffres.total_soldes),
        "Total des dépôts": euros(chiffres.total_depots),
    })
    document.section("Dépôts et retraits par mois", hauteur=80)
    barres(document, [(f"{m.debut:%m/%Y}", m.depots, m.retraits) for m in activite.mois])
    document.section("Argent confié à la banque", hauteur=80)
    courbe(document, [(f"{jour:%d/%m/%Y}", total) for jour, total in activite.totaux])
    document.section("Comptes ouverts par type")
    repartition(document, [
        (types[t.code], Decimal(t.nombre), _nombre_et_solde(t.nombre, t.solde),
         COULEURS_COMPTES.get(t.code, ENCRE))
        for t in activite.types
    ])
    document.section("Plus gros soldes")
    repartition(document, [
        (client.nom_complet, solde, euros(solde), BLEU) for client, solde in activite.clients
    ])
    document.section("Détail par mois")
    document.tableau(
        (Colonne("Mois", 54), Colonne("Dépôts", 60, a_droite=True),
         Colonne("Retraits", 60, a_droite=True)),
        [(f"{m.debut:%m/%Y}", euros(m.depots), euros(m.retraits)) for m in activite.mois],
        "Aucune opération.",
    )
    return document
