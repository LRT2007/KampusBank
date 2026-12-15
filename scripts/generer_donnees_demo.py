"""Génère le jeu de démonstration : 1 admin, 5 clients, 10 comptes, 30+ transactions.

Usage : python scripts/generer_donnees_demo.py [--sql]
Remplace data/demo.json, sans toucher aux données de travail (data/kampusbank.json).
"""

import sys
from dataclasses import replace
from datetime import datetime, timedelta
from pathlib import Path

from kampusbank.config.assemblage import assembler
from kampusbank.config.configuration import Configuration, charger_configuration
from kampusbank.domaine.validation import SaisiePersonnelle
from kampusbank.persistance.json_depot import DepotJSON

RACINE = Path(__file__).resolve().parent.parent
MOT_DE_PASSE = "Client1234"
CLIENTS = [
    ("Martin", "Alice", "alice@exemple.fr", "0611111111", "3 rue des Lilas, Paris", "14/03/2001"),
    ("Diallo", "Moussa", "moussa@exemple.fr", "0622222222", "8 rue Victor Hugo, Lyon",
     "02/07/1999"),
    ("Nguyen", "Linh", "linh@exemple.fr", "0633333333", "21 avenue Foch, Lille", "25/11/2000"),
    ("Bernard", "Hugo", "hugo@exemple.fr", "0644444444", "5 quai Sud, Nantes", "09/01/2002"),
    ("Haddad", "Sara", "sara@exemple.fr", "0655555555", "12 cours Julien, Marseille",
     "30/05/1998"),
]


class Horloge:
    """Horloge simulée qui avance à chaque lecture."""

    def __init__(self) -> None:
        self._instant = datetime(2026, 9, 1, 9, 0)

    def __call__(self) -> datetime:
        self._instant += timedelta(hours=19, minutes=7)
        return self._instant


def generer(config: Configuration) -> None:
    """Crée les données de démonstration."""
    config.fichier_donnees.unlink(missing_ok=True)
    s = assembler(config, DepotJSON(config.fichier_donnees), Horloge())
    for infos in CLIENTS:
        s.utilisateurs.inscrire(SaisiePersonnelle(*infos), MOT_DE_PASSE)
    precedent_iban = ""
    for rang, infos in enumerate(CLIENTS):
        s.utilisateurs.connecter(infos[2], MOT_DE_PASSE)
        courant = s.comptes.ouvrir("COURANT")
        epargne = s.comptes.ouvrir("PEL" if rang % 2 else "LIVRET_A")
        s.operations.deposer(courant.id, str(1500 + 250 * rang), "Salaire")
        s.operations.deposer(epargne.id, "300", "Épargne initiale")
        s.operations.retirer(courant.id, "60", "Distributeur")
        s.operations.virer(courant.id, epargne.id, "150", "Mise de côté")
        if precedent_iban:
            s.operations.virer_par_iban(courant.id, precedent_iban, "45.50", "Remboursement")
        precedent_iban = courant.iban
        s.utilisateurs.deconnecter()


def exporter_sql(config: Configuration, destination: Path) -> None:
    """Écrit les INSERT correspondant aux données de démonstration."""
    depot = DepotJSON(config.fichier_donnees)

    def sql(valeur: object) -> str:
        if valeur is None:
            return "NULL"
        if isinstance(valeur, bool):
            return "TRUE" if valeur else "FALSE"
        texte = str(valeur).replace("\\", "\\\\").replace("'", "''")
        return f"'{texte}'"

    def insert(table: str, ligne: dict[str, object]) -> str:
        return (f"INSERT INTO {table} ({', '.join(ligne)}) VALUES "
                f"({', '.join(sql(v) for v in ligne.values())});")

    lignes = ["-- Données de test (à exécuter après schema.sql)", "USE kampusbank;"]
    for u in depot.users():
        lignes.append(insert("users", vars(u)))
    for c in depot.comptes():
        lignes.append(insert("comptes_bancaires", {
            "id": c.id, "proprietaire_id": c.proprietaire_id, "iban": c.iban, "type": c.type,
            "solde": c.solde, "statut": c.statut.value, "date_creation": c.date_creation}))
    for t in depot.transactions():
        lignes.append(insert("transactions", {**vars(t), "type": t.type.value}))
    for nom, valeur in (("users", len(depot.users())), ("comptes", len(depot.comptes())),
                        ("transactions", len(depot.transactions()))):
        lignes.append(insert("sequences", {"nom": nom, "valeur": valeur}))
    destination.write_text("\n".join(lignes) + "\n", encoding="utf-8")


if __name__ == "__main__":
    configuration = replace(
        charger_configuration(RACINE / "kampusbank.toml"),
        fichier_donnees=RACINE / "data" / "demo.json",
    )
    generer(configuration)
    if "--sql" in sys.argv:
        exporter_sql(configuration, RACINE / "sql" / "donnees_demo.sql")
    print("Données de démonstration générées.")
