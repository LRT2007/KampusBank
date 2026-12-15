"""Exceptions métier de KampusBank (EC4)."""


class KampusBankError(Exception):
    """Exception de base de toutes les erreurs métier."""


class ValidationError(KampusBankError):
    """Une donnée saisie est invalide (RG14 à RG17)."""


class EmailDejaUtiliseError(ValidationError):
    """L'adresse email appartient déjà à un autre utilisateur (RG14)."""


class AuthentificationError(KampusBankError):
    """Email ou mot de passe incorrect."""


class UtilisateurBloqueError(AuthentificationError):
    """Connexion bloquée après trop d'échecs (RG3)."""


class AccesRefuseError(KampusBankError):
    """L'utilisateur n'a pas le droit d'effectuer cette action (RG2)."""


class IntrouvableError(KampusBankError):
    """L'élément demandé n'existe pas."""


class SuppressionImpossibleError(KampusBankError):
    """La suppression est interdite (RG6)."""


class CompteBloqueError(KampusBankError):
    """Le compte bancaire est bloqué (RG7)."""


class CompteClotureError(KampusBankError):
    """Le compte bancaire est clôturé : seul son historique reste consultable (RG6)."""


class SoldeInsuffisantError(KampusBankError):
    """Le solde ne permet pas l'opération (RG9, RG10)."""


class MontantHorsLimitesError(KampusBankError):
    """Le montant ne respecte pas le minimum ou le maximum (RG8 à RG10)."""


class VirementInvalideError(KampusBankError):
    """Le virement demandé n'a pas de sens ou n'est pas autorisé."""


class AnnulationImpossibleError(KampusBankError):
    """Aucune opération annulable (RG13)."""


class PersistanceError(KampusBankError):
    """Les données ne peuvent pas être lues ou enregistrées."""


class ConfigurationError(KampusBankError):
    """Le fichier de configuration est absent ou incorrect."""
