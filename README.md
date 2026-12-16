# KampusBank

Application de bureau pour gérer les comptes d'une banque fictive. Les clients déposent, retirent
et virent de l'argent. L'administrateur supervise les clients et les comptes.

Chacun peut enregistrer ses documents en PDF.

Écrite en Python avec Tkinter. Les données sont dans un fichier JSON ou, au choix, dans MySQL.

![Espace client : tableau de bord](docs/captures/client_tableau_de_bord.png)

## Démarrer

### Avec l'exécutable (Windows, sans rien installer)

Téléchargez `KampusBank.exe` depuis la page
[Releases](https://github.com/LRT2007/KampusBank/releases), puis double-cliquez dessus. L'ouverture prend quelques secondes.

Le fichier n'est pas signé : Windows peut afficher « Windows a protégé votre ordinateur ». Cliquez
sur **Informations complémentaires**, puis sur **Exécuter quand même**.

Chaque ordinateur garde ses propres données dans `%LOCALAPPDATA%\KampusBank`. Pour revenir à la
démonstration, fermez l'application et supprimez ce dossier.

### Avec le code source

Il faut **Python 3.12 ou plus récent**.

Windows (PowerShell) :

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python -m pip install -e ".[dev]"
.venv\Scripts\python -m kampusbank
```

macOS ou Linux :

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -e ".[dev]"
.venv/bin/python -m kampusbank
```

Lancez ces commandes depuis la racine du projet.

## Se connecter

Au premier lancement, l'application copie un jeu de démonstration : 1 administrateur, 5 clients,
10 comptes et 180 transactions sur six mois.

| Rôle | Email | Mot de passe |
|---|---|---|
| Administrateur | `admin@kampusbank.fr` | `Admin1234` |
| Client | `alice@exemple.fr` | `Client1234` |
| Client | `moussa@exemple.fr` | `Client1234` |
| Client | `linh@exemple.fr` | `Client1234` |
| Client | `hugo@exemple.fr` | `Client1234` |
| Client | `sara@exemple.fr` | `Client1234` |

Ces mots de passe sont publics. Pour un autre usage qu'une démonstration, changez celui de
l'administrateur dans la page **Mon profil**.

## Ce que l'on peut faire

| Client | Administrateur |
|---|---|
| Ouvrir un compte courant, un Livret A ou un PEL | Rechercher, modifier ou supprimer un client |
| Déposer, retirer, virer entre ses comptes ou vers un IBAN | Bloquer ou débloquer un compte |
| Consulter et filtrer son historique | Consulter l'historique de chaque compte |
| Supprimer un compte vide, sans perdre son historique | Annuler la dernière opération d'un compte |
| Modifier son profil et son mot de passe | Suivre l'activité avec quatre graphiques |
| Enregistrer ses documents en PDF | Enregistrer des listes et un rapport en PDF |

![Espace administrateur : statistiques et graphiques](docs/captures/admin_statistiques.png)

### Documents PDF

| Espace | Page | Bouton | Contenu |
|---|---|---|---|
| Client | Tableau de bord | **Bilan PDF** | Solde total, comptes, courbe et dernières opérations |
| Client | Mes comptes | **Télécharger le RIB** | Titulaire et IBAN du compte choisi |
| Client | Historique | **Reçu PDF** | L'opération choisie |
| Client | Historique | **Relevé PDF** | Les opérations affichées, avec les filtres en cours |
| Administrateur | Clients | **Liste PDF** | Les clients affichés |
| Administrateur | Clients | **PDF** | La fiche du client choisi |
| Administrateur | Comptes | **Liste PDF** | Les comptes affichés |
| Administrateur | Comptes | **Relevé PDF** | L'historique du compte choisi |
| Administrateur | Statistiques | **Rapport PDF** | Chiffres clés et graphiques |

L'application demande où enregistrer le fichier, puis l'ouvre. Ces documents contiennent des
informations personnelles : ne les publiez pas avec le code.

## Données

| Fichier | Rôle | Suivi par Git |
|---|---|---|
| `data/demo.json` | Jeu de démonstration fictif | Oui |
| `data/kampusbank.json` | Vos données de travail | **Non** : elles peuvent être personnelles |

- **Revenir à la démonstration** : supprimez `data/kampusbank.json`, puis relancez l'application.
- **Partir de zéro** : mettez `donnees_initiales = ""` dans `kampusbank.toml` avant le premier
  lancement. Seul l'administrateur est alors créé.
- **Régénérer la démonstration** : `python scripts/generer_donnees_demo.py --sql`.

## Configuration

[`kampusbank.toml`](kampusbank.toml) contient le mode de stockage, les montants limites, les seuils
de blocage et l'administrateur initial. Le code n'a pas besoin d'être modifié.

### Utiliser MySQL

```bash
mysql -u root -p -e "CREATE USER 'kampus'@'localhost' IDENTIFIED BY 'kampus'; GRANT ALL ON kampusbank.* TO 'kampus'@'localhost';"
mysql -u root -p -e "source sql/schema.sql"
mysql -u root -p -e "source sql/donnees_demo.sql"
```

Mettez ensuite `type = "mysql"` dans `kampusbank.toml`.

`schema.sql` **efface les tables existantes**. Pour une base créée avant l'ajout du statut
« clôturé », exécutez plutôt :

```sql
ALTER TABLE comptes_bancaires
  MODIFY statut ENUM('ACTIF','BLOQUE','CLOTURE') NOT NULL DEFAULT 'ACTIF';
```

Les tests automatisés ne couvrent que le stockage JSON.

## Tests et qualité

Avec l'environnement activé (`.venv\Scripts\Activate.ps1` sous Windows, `source .venv/bin/activate`
ailleurs) :

```bash
pytest          # 86 tests, dont 9 sur l'interface
mypy            # types, en mode strict
ruff check .    # style PEP 8
```

## Créer l'exécutable

Sous Windows :

```powershell
.venv\Scripts\python -m pip install -e ".[exe]"
.venv\Scripts\python scripts\creer_exe.py
```

Le résultat est `dist\KampusBank.exe`. Il contient les données de démonstration, jamais celles de
`data/kampusbank.json`. Git l'ignore : partagez-le par clé USB, Drive ou dans une *release* GitHub.

## Organisation du code

```
kampusbank/
  domaine/       comptes, utilisateurs, transactions, validation, exceptions
  service/       règles de gestion et contrôle d'accès
  persistance/   contrat Depot, versions JSON et MySQL
  documents/     modèles des PDF (bibliothèque fpdf2)
  ihm/           vues et contrôleurs Tkinter (MVC)
  config/        lecture du TOML, assemblage et dossier de données
tests/           tests automatisés
scripts/         jeu de démonstration et création de l'exécutable
sql/             schéma et données MySQL
docs/            documents, diagrammes et captures
```

## Documentation

| Document | Contenu |
|---|---|
| [Cahier des charges](docs/cahier_des_charges.md) ([Word](docs/cahier_des_charges.docx)) | Besoins, 17 règles de gestion, recette |
| [Dossier de conception](docs/dossier_conception.md) ([Word](docs/dossier_conception.docx)) | Choix techniques et diagrammes |
| [Présentation](docs/presentation_kampusbank.pptx) | Diapositives de soutenance, avec notes |
| [MCD et MLD](docs/mcd_mld.md) | Modèle de données MySQL |

### Diagrammes UML

Chaque diagramme existe en PNG et en SVG modifiable dans [`docs/diagrammes`](docs/diagrammes).

| Type | Diagrammes |
|---|---|
| Cas d'utilisation | [Vue d'ensemble](docs/diagrammes/cas_utilisation.png) |
| Classes | [Domaine](docs/diagrammes/classes_domaine.png) · [Architecture](docs/diagrammes/classes_architecture.png) |
| Séquence | [Connexion](docs/diagrammes/sequence_connexion.png) · [Virement](docs/diagrammes/sequence_virement.png) · [Annulation](docs/diagrammes/sequence_annulation.png) |
