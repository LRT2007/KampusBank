"""Utilisateur de la banque (client ou administrateur)."""

from dataclasses import dataclass
from datetime import date, datetime, timedelta

from kampusbank.domaine.validation import DonneesPersonnelles


@dataclass
class User:
    """Client ou administrateur de KampusBank."""

    id: int
    nom: str
    prenom: str
    email: str
    telephone: str
    adresse: str
    date_naissance: date
    mot_de_passe_hash: str
    admin: bool = False
    echecs_connexion: int = 0
    bloque_jusqu_a: datetime | None = None

    @property
    def nom_complet(self) -> str:
        """Prénom suivi du nom."""
        return f"{self.prenom} {self.nom}"

    def modifier(self, donnees: DonneesPersonnelles) -> None:
        """Remplace les informations personnelles par des données validées."""
        self.nom = donnees.nom
        self.prenom = donnees.prenom
        self.email = donnees.email
        self.telephone = donnees.telephone
        self.adresse = donnees.adresse
        self.date_naissance = donnees.date_naissance

    def est_bloque(self, maintenant: datetime) -> bool:
        """Indique si la connexion est actuellement bloquée."""
        return self.bloque_jusqu_a is not None and maintenant < self.bloque_jusqu_a

    def enregistrer_echec(self, maintenant: datetime, maximum: int, duree: timedelta) -> None:
        """RG3 : compte un échec et bloque l'utilisateur au seuil."""
        self.echecs_connexion += 1
        if self.echecs_connexion >= maximum:
            self.bloque_jusqu_a = maintenant + duree
            self.echecs_connexion = 0

    def reinitialiser_echecs(self) -> None:
        """Efface le compteur d'échecs et le blocage."""
        self.echecs_connexion = 0
        self.bloque_jusqu_a = None
