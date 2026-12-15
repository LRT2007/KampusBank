"""Point d'entrée : python -m kampusbank [chemin/kampusbank.toml]."""

import sys
from pathlib import Path
from tkinter import messagebox

from kampusbank.config.assemblage import assembler
from kampusbank.config.configuration import charger_configuration
from kampusbank.config.installation import chemin_configuration
from kampusbank.domaine.exceptions import KampusBankError
from kampusbank.ihm.application import Application


def main() -> None:
    """Charge la configuration et lance l'application."""
    try:
        chemin = Path(sys.argv[1]) if len(sys.argv) > 1 else chemin_configuration()
        services = assembler(charger_configuration(chemin))
    except KampusBankError as erreur:
        messagebox.showerror("KampusBank", str(erreur))
        sys.exit(1)
    Application(services).mainloop()


if __name__ == "__main__":
    main()
