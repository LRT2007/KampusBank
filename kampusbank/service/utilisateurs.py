"""Inscription, connexion et profil."""

from collections.abc import Callable
from datetime import datetime, timedelta

from kampusbank.domaine.exceptions import (
    AuthentificationError,
    EmailDejaUtiliseError,
    UtilisateurBloqueError,
)
from kampusbank.domaine.user import User
from kampusbank.domaine.validation import (
    SaisiePersonnelle,
    valider_donnees_personnelles,
    valider_mot_de_passe,
)
from kampusbank.persistance.depot import Depot
from kampusbank.service.securite import Hacheur, Session


def verifier_email_libre(depot: Depot, email: str, user_id: int | None = None) -> None:
    """RG14 : l'email ne doit pas appartenir à un autre utilisateur."""
    existant = depot.user_par_email(email)
    if existant is not None and existant.id != user_id:
        raise EmailDejaUtiliseError("Cet email est déjà utilisé.")


class UtilisateurService:
    """Gestion de l'identité et de l'authentification."""

    def __init__(
        self,
        depot: Depot,
        session: Session,
        hacheur: Hacheur,
        horloge: Callable[[], datetime],
        max_echecs: int,
        duree_blocage: timedelta,
    ) -> None:
        self._depot = depot
        self._session = session
        self._hacheur = hacheur
        self._horloge = horloge
        self._max_echecs = max_echecs
        self._duree_blocage = duree_blocage

    def inscrire(
        self, saisie: SaisiePersonnelle, mot_de_passe: str, admin: bool = False
    ) -> User:
        """Crée un utilisateur. La création d'un admin est réservée à l'assemblage."""
        donnees = valider_donnees_personnelles(saisie)
        valider_mot_de_passe(mot_de_passe)
        verifier_email_libre(self._depot, donnees.email)
        empreinte = self._hacheur.hacher(mot_de_passe)
        with self._depot.unite_de_travail():
            user = User(
                id=self._depot.prochain_id("users"),
                nom=donnees.nom,
                prenom=donnees.prenom,
                email=donnees.email,
                telephone=donnees.telephone,
                adresse=donnees.adresse,
                date_naissance=donnees.date_naissance,
                mot_de_passe_hash=empreinte,
                admin=admin,
            )
            self._depot.sauver_user(user)
        return user

    def connecter(self, email: str, mot_de_passe: str) -> User:
        """Authentifie un utilisateur et applique la RG3."""
        self._session.fermer()
        user = self._depot.user_par_email(email.strip().lower())
        if user is None:
            raise AuthentificationError("Email ou mot de passe incorrect.")
        maintenant = self._horloge()
        if user.est_bloque(maintenant):
            raise self._erreur_blocage(user)
        if user.bloque_jusqu_a is not None:
            user.reinitialiser_echecs()
        if not self._hacheur.verifier(mot_de_passe, user.mot_de_passe_hash):
            user.enregistrer_echec(maintenant, self._max_echecs, self._duree_blocage)
            self._depot.sauver_user(user)
            if user.est_bloque(maintenant):
                raise self._erreur_blocage(user)
            raise AuthentificationError("Email ou mot de passe incorrect.")
        user.reinitialiser_echecs()
        self._depot.sauver_user(user)
        self._session.ouvrir(user)
        return user

    def deconnecter(self) -> None:
        """Ferme la session."""
        self._session.fermer()

    def profil(self) -> User:
        """Utilisateur connecté."""
        return self._session.utilisateur()

    def modifier_profil(
        self,
        saisie: SaisiePersonnelle,
        nouveau_mot_de_passe: str = "",
        mot_de_passe_actuel: str = "",
    ) -> User:
        """Modifie ses informations ; changer de mot de passe exige l'actuel."""
        user = self._session.utilisateur()
        donnees = valider_donnees_personnelles(saisie)
        verifier_email_libre(self._depot, donnees.email, user.id)
        if nouveau_mot_de_passe:
            if not self._hacheur.verifier(mot_de_passe_actuel, user.mot_de_passe_hash):
                raise AuthentificationError("Le mot de passe actuel est incorrect.")
            valider_mot_de_passe(nouveau_mot_de_passe)
            user.mot_de_passe_hash = self._hacheur.hacher(nouveau_mot_de_passe)
        user.modifier(donnees)
        self._depot.sauver_user(user)
        return user

    @staticmethod
    def _erreur_blocage(user: User) -> UtilisateurBloqueError:
        assert user.bloque_jusqu_a is not None
        return UtilisateurBloqueError(
            f"Trop d'échecs : connexion bloquée jusqu'à {user.bloque_jusqu_a:%H:%M:%S}."
        )
