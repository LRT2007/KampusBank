"""Module d'assemblage : seul endroit où les dépendances sont construites."""

import shutil
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime

from kampusbank.config.configuration import Configuration
from kampusbank.domaine.exceptions import ConfigurationError, PersistanceError
from kampusbank.persistance.depot import Depot
from kampusbank.persistance.json_depot import DepotJSON
from kampusbank.service.administration import AdministrationService
from kampusbank.service.comptes import CompteService
from kampusbank.service.operations import OperationService
from kampusbank.service.securite import Hacheur, Session
from kampusbank.service.statistiques import StatistiqueService
from kampusbank.service.utilisateurs import UtilisateurService


@dataclass(frozen=True)
class Services:
    """Services mis à la disposition de l'interface."""

    utilisateurs: UtilisateurService
    comptes: CompteService
    operations: OperationService
    administration: AdministrationService
    statistiques: StatistiqueService
    horloge: Callable[[], datetime]


def _copier_donnees_initiales(config: Configuration) -> None:
    """Au premier lancement, part d'une copie du jeu de démonstration."""
    source, cible = config.donnees_initiales, config.fichier_donnees
    if source is None or cible.exists() or not source.exists():
        return
    try:
        cible.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, cible)
    except OSError as erreur:
        raise PersistanceError(f"Impossible de créer {cible}") from erreur


def creer_depot(config: Configuration) -> Depot:
    """Choisit la persistance selon la configuration."""
    if config.type_persistance == "json":
        _copier_donnees_initiales(config)
        return DepotJSON(config.fichier_donnees)
    if config.type_persistance == "mysql" and config.mysql is not None:
        # Import tardif : PyMySQL n'est requis que pour cette option.
        from kampusbank.persistance.mysql_depot import DepotMySQL

        m = config.mysql
        return DepotMySQL(m.hote, m.port, m.utilisateur, m.mot_de_passe, m.base)
    raise ConfigurationError(f"Persistance inconnue ou incomplète : {config.type_persistance}")


def assembler(
    config: Configuration,
    depot: Depot | None = None,
    horloge: Callable[[], datetime] = datetime.now,
) -> Services:
    """Construit les services et crée l'administrateur initial si besoin."""
    depot = depot or creer_depot(config)
    session = Session(depot)
    utilisateurs = UtilisateurService(
        depot, session, Hacheur(config.bcrypt_tours), horloge,
        config.max_echecs, config.duree_blocage,
    )
    comptes = CompteService(depot, session, horloge)
    if not any(u.admin for u in depot.users()):
        utilisateurs.inscrire(config.admin, config.admin_mot_de_passe, admin=True)
    return Services(
        utilisateurs=utilisateurs,
        comptes=comptes,
        operations=OperationService(depot, session, comptes, horloge, config.limites),
        administration=AdministrationService(depot, session, horloge),
        statistiques=StatistiqueService(depot, session),
        horloge=horloge,
    )
