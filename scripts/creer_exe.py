"""Crée dist/KampusBank.exe, utilisable sans installer Python : python scripts/creer_exe.py."""

import os
import subprocess
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent


def main() -> None:
    """Lance PyInstaller. Seules les données de démonstration sont incluses."""
    commande = [
        sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean",
        "--onefile", "--windowed", "--name", "KampusBank",
        "--icon", str(RACINE / "scripts" / "kampusbank.ico"),
        "--add-data", f"{RACINE / 'kampusbank.toml'}{os.pathsep}.",
        "--add-data", f"{RACINE / 'data' / 'demo.json'}{os.pathsep}data",
        # Formats d'image chargés avec fpdf2, dont aucun PDF ne se sert : 4 Mo de moins.
        "--exclude-module", "PIL._avif", "--exclude-module", "PIL._webp",
        "--paths", str(RACINE),
        "--distpath", str(RACINE / "dist"),
        "--workpath", str(RACINE / "build"),
        "--specpath", str(RACINE / "build"),
        str(RACINE / "kampusbank" / "__main__.py"),
    ]
    subprocess.run(commande, check=True)


if __name__ == "__main__":
    main()
