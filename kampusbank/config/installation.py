"""Emplacement de la configuration, selon que l'on lance le code ou l'exécutable."""

import os
import shutil
import sys
from pathlib import Path

from kampusbank.domaine.exceptions import ConfigurationError

NOM_CONFIGURATION = "kampusbank.toml"
FICHIERS_FOURNIS = (NOM_CONFIGURATION, "data/demo.json")


def installer(source: Path, cible: Path) -> Path:
    """Copie les fichiers fournis qui manquent dans `cible` et renvoie la configuration."""
    try:
        for nom in FICHIERS_FOURNIS:
            fichier = cible / nom
            if not fichier.exists():
                fichier.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(source / nom, fichier)
    except OSError as erreur:
        raise ConfigurationError(f"Impossible de préparer le dossier {cible}") from erreur
    return cible / NOM_CONFIGURATION


def chemin_configuration() -> Path:
    """Configuration par défaut.

    L'exécutable se décompresse dans un dossier temporaire, effacé à la fermeture : les données
    doivent donc vivre dans le dossier personnel de l'utilisateur.
    """
    if not getattr(sys, "frozen", False):
        return Path(NOM_CONFIGURATION)
    personnel = Path(os.environ.get("LOCALAPPDATA") or Path.home())
    return installer(Path(__file__).resolve().parents[2], personnel / "KampusBank")
