"""Génère le jeu de démonstration : 1 admin, 5 clients, 10 comptes, plus de 100 transactions.

Usage : python scripts/generer_donnees_demo.py [--sql]
Remplace data/demo.json, sans toucher aux données de travail (data/kampusbank.json).
"""

import sys
from dataclasses import replace
from datetime import datetime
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


MOIS = (7, 8, 9, 10, 11, 12)  # six mois de 2026, pour que les graphiques aient du contenu
BOURSES = (620, 540, 700, 480, 590)
LOYERS = (410, 385, 450, 330, 395)
JOBS = {7: 420, 8: 460, 9: 190, 10: 210, 11: 230, 12: 340}  # plus d'heures pendant les vacances
COURSES = {7: 130, 8: 165, 9: 290, 10: 140, 11: 155, 12: 245}  # rentrée et fêtes


class Horloge:
    """Horloge simulée, réglée avant chaque opération."""

    def __init__(self) -> None:
        self.instant = datetime(2026, 7, 1, 9, 0)

    def __call__(self) -> datetime:
        return self.instant

    def regler(self, mois: int, jour: int, client: int) -> None:
        """Chaque client agit à une heure différente."""
        self.instant = datetime(2026, mois, jour, 9 + client, 7 * client + jour)


def generer(config: Configuration) -> None:
    """Crée les données de démonstration."""
    config.fichier_donnees.unlink(missing_ok=True)
    horloge = Horloge()
    s = assembler(config, DepotJSON(config.fichier_donnees), horloge)
    comptes = []
    for rang, infos in enumerate(CLIENTS):
        horloge.regler(7, 1, rang)
        s.utilisateurs.inscrire(SaisiePersonnelle(*infos), MOT_DE_PASSE)
        s.utilisateurs.connecter(infos[2], MOT_DE_PASSE)
        comptes.append((s.comptes.ouvrir("COURANT"),
                        s.comptes.ouvrir("PEL" if rang % 2 else "LIVRET_A")))
        s.utilisateurs.deconnecter()
    # Les opérations sont enregistrées dans l'ordre des dates, comme dans la vraie vie.
    for mois in MOIS:
        for rang, infos in enumerate(CLIENTS):
            courant, epargne = comptes[rang]
            s.utilisateurs.connecter(infos[2], MOT_DE_PASSE)
            horloge.regler(mois, 2, rang)
            s.operations.deposer(courant.id, str(BOURSES[rang]), "Bourse")
            horloge.regler(mois, 3, rang)
            s.operations.retirer(courant.id, str(LOYERS[rang]), "Loyer")
            s.utilisateurs.deconnecter()
        for rang, infos in enumerate(CLIENTS):
            courant, epargne = comptes[rang]
            s.utilisateurs.connecter(infos[2], MOT_DE_PASSE)
            horloge.regler(mois, 5, rang)
            s.operations.deposer(courant.id, str(JOBS[mois] + 15 * rang), "Job étudiant")
            if (mois + rang) % 2:
                s.operations.virer(courant.id, epargne.id, str(60 + 15 * rang), "Mise de côté")
            else:
                voisin = comptes[(rang + 1) % len(comptes)][0]
                s.operations.virer_par_iban(courant.id, voisin.iban, "22.50", "Remboursement")
            s.utilisateurs.deconnecter()
        for rang, infos in enumerate(CLIENTS):
            s.utilisateurs.connecter(infos[2], MOT_DE_PASSE)
            horloge.regler(mois, 9, rang)
            s.operations.retirer(
                comptes[rang][0].id, str(COURSES[mois] + 10 * (4 - rang)), "Courses"
            )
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
