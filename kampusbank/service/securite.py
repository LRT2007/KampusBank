"""Hachage des mots de passe, session et contrôle d'accès (RG1, RG2)."""

import bcrypt

from kampusbank.domaine.exceptions import AccesRefuseError, IntrouvableError
from kampusbank.domaine.user import User
from kampusbank.persistance.depot import Depot


class Hacheur:
    """Encapsule bcrypt."""

    def __init__(self, tours: int) -> None:
        self._tours = tours

    def hacher(self, mot_de_passe: str) -> str:
        """Retourne l'empreinte bcrypt."""
        sel = bcrypt.gensalt(rounds=self._tours)
        return bcrypt.hashpw(mot_de_passe.encode("utf-8"), sel).decode("ascii")

    def verifier(self, mot_de_passe: str, empreinte: str) -> bool:
        """Compare un mot de passe à son empreinte."""
        donnees = mot_de_passe.encode("utf-8")
        if len(donnees) > 72:
            return False
        return bcrypt.checkpw(donnees, empreinte.encode("ascii"))


class Session:
    """Mémorise l'unique utilisateur connecté."""

    def __init__(self, depot: Depot) -> None:
        self._depot = depot
        self._user_id: int | None = None

    def ouvrir(self, user: User) -> None:
        """Ouvre une session ou un compte."""
        self._user_id = user.id

    def fermer(self) -> None:
        """Ferme la session ou la connexion."""
        self._user_id = None

    def utilisateur(self) -> User:
        """Retourne l'utilisateur connecté, relu depuis le dépôt."""
        if self._user_id is None:
            raise AccesRefuseError("Vous devez être connecté.")
        user = self._depot.user_par_id(self._user_id)
        if user is None:
            self.fermer()
            raise IntrouvableError("Cet utilisateur n'existe plus.")
        return user

    def exiger_client(self) -> User:
        """RG2 : exige un client connecté."""
        user = self.utilisateur()
        if user.admin:
            raise AccesRefuseError("Fonction réservée aux clients.")
        return user

    def exiger_admin(self) -> User:
        """RG2 : exige un administrateur connecté."""
        user = self.utilisateur()
        if not user.admin:
            raise AccesRefuseError("Fonction réservée aux administrateurs.")
        return user
