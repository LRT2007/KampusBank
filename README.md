# KampusBank

Application de bureau de gestion bancaire (Python 3.12+, Tkinter, JSON ou MySQL).

## Installation

Windows (PowerShell) :

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
```

Si PowerShell refuse d'activer l'environnement, lancer d'abord
`Set-ExecutionPolicy -Scope Process RemoteSigned`.

macOS / Linux :

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

## Lancement, tests, qualité

Depuis la racine du projet :

```bash
python -m kampusbank      # lance l'application
pytest                    # tests
mypy                      # vérification des types
ruff check .              # style PEP 8
```

## Comptes de démonstration

| Rôle   | Email                | Mot de passe |
|--------|----------------------|--------------|
| Admin  | admin@kampusbank.fr  | Admin1234    |
| Client | alice@exemple.fr     | Client1234   |
| Client | moussa@exemple.fr    | Client1234   |
| Client | linh@exemple.fr      | Client1234   |
| Client | hugo@exemple.fr      | Client1234   |
| Client | sara@exemple.fr      | Client1234   |

Jeu fourni dans `data/kampusbank.json` : 1 administrateur, 5 clients, 10 comptes,
33 transactions. Pour le régénérer (remplace les données) :

```bash
python scripts/generer_donnees_demo.py
```

## MySQL (option)

```bash
mysql -u root -p -e "CREATE USER 'kampus'@'localhost' IDENTIFIED BY 'kampus'; GRANT ALL ON kampusbank.* TO 'kampus'@'localhost';"
mysql -u root -p -e "source sql/schema.sql"
mysql -u root -p -e "source sql/donnees_demo.sql"
```

Puis mettre `type = "mysql"` dans `kampusbank.toml`.

## Organisation

```
kampusbank/
  domaine/       modèle métier, validation, exceptions
  service/       règles de gestion et opérations
  persistance/   Depot (abstrait), JSON, MySQL
  ihm/           vues et contrôleurs Tkinter (MVC)
  config/        lecture du TOML et assemblage
tests/  scripts/  sql/  data/  docs/
```
