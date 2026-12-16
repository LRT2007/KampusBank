---
title: "KampusBank — Dossier de conception"
subtitle: "Noms des membres du groupe : à compléter"
lang: fr
---

# 1. Vue d'ensemble

KampusBank est une application de bureau écrite en Python 3.12. Elle propose un espace client
(comptes, dépôts, retraits, virements, historique, profil) et un espace administrateur (clients,
comptes, blocage, annulation, statistiques). Chaque espace propose des documents PDF. Les données sont enregistrées dans un fichier JSON
ou, au choix, dans une base MySQL.

L'idée directrice est que chaque décision n'a qu'un seul endroit : une règle bancaire est dans le
domaine ou dans un service, une règle de saisie dans le module de validation, un détail de
stockage dans la persistance, un détail d'affichage dans une vue.

## 1.1 Parcours d'une opération

Pour un retrait, les couches collaborent ainsi :

1. La vue `VueClient` collecte le montant saisi, sans le vérifier.
2. Le contrôleur `ControleurClient._retirer` appelle `OperationService.retirer`.
3. Le service vérifie que le compte appartient au client connecté, puis que le montant respecte
   le format (RG17) et les limites (RG9).
4. L'objet `CompteBancaire` vérifie qu'il est actif et que le solde suffit (`debiter`).
5. Le service enregistre le compte et la transaction dans une même unité de travail.
6. Le contrôleur rafraîchit l'écran. En cas d'erreur métier, il affiche le message.

## 1.2 Diagrammes UML

Les diagrammes sont regroupés à la fin du dossier (partie 5) :

- **Cas d'utilisation** (figure 1) : ce que chaque acteur peut faire. Les bulles bleues sont lancées
  par un acteur ; les rouges en dépendent (`<<include>>` : toujours, `<<extend>>` : si besoin).
- **Classes** (figures 2 et 3) : le détail du domaine, puis la façon dont les couches s'appuient les
  unes sur les autres.
- **Séquence** (figures 4 à 6) : les trois scénarios les plus délicats, c'est-à-dire la connexion avec
  blocage, le virement atomique et l'annulation.

# 2. Exigences de conception

## EC1 — Découpage en couches

| Paquet | Rôle | Dépend de |
|---|---|---|
| `domaine` | `User`, comptes, `Transaction`, validation, exceptions | rien d'autre |
| `service` | cas d'utilisation et règles de gestion | domaine, abstraction `Depot` |
| `persistance` | `Depot`, `DepotJSON`, `DepotMySQL` | domaine |
| `documents` | mise en page des PDF | domaine, résultats des services |
| `ihm` | vues et contrôleurs | services, documents (et types du domaine) |
| `config` | lecture du TOML, assemblage | toutes les couches sauf l'interface |

Le domaine n'importe ni `tkinter` ni `json`. Les services ne connaissent que la classe abstraite
`Depot`. L'interface n'accède jamais à la persistance : elle passe par l'objet `Services`.

Cette règle est vérifiée automatiquement par `test_ec1_decoupage_en_couches`, qui analyse les
instructions `import` de chaque fichier avec le module `ast`.

**Injection de dépendances.** Les services reçoivent leurs collaborateurs par le constructeur
(dépôt, session, horloge, hacheur, limites). Un seul module, `config/assemblage.py`, construit
ces objets. Les tests peuvent ainsi remplacer l'horloge pour simuler le passage de 15 minutes
sans attendre.

## EC2 — Hiérarchie de comptes

Fichier : `domaine/compte.py`.

`CompteBancaire` hérite de `ABC` et déclare la méthode de classe abstraite `libelle`.
`CompteCourant`, `LivretA` et `PEL` définissent leur code et leur libellé. La méthode
`__init_subclass__` inscrit chaque sous-classe dans un registre au moment de sa définition. La
fabrique `CompteBancaire.creer` et la liste déroulante de l'interface utilisent ce registre.

Ajouter un type se limite donc à écrire une classe :

```python
class LivretJeune(CompteBancaire):
    CODE = "LIVRET_JEUNE"

    @classmethod
    def libelle(cls) -> str:
        return "Livret jeune"
```

Aucun service, aucune vue et aucun dépôt ne contient de test sur le type de compte. La colonne
MySQL `type` est un `VARCHAR`, ce qui évite aussi de modifier le schéma. La classe doit être
placée dans `compte.py`, ou dans un module importé au démarrage.

Le cahier des charges ne fixe pas de règle propre au Livret A ou au PEL : les trois types
partagent donc le même comportement. Une règle particulière (un plafond, par exemple) se
placerait en redéfinissant `crediter` ou `debiter` dans la sous-classe.

## EC3 — Encapsulation

Les attributs de `CompteBancaire` (`_solde`, `_statut`, `_iban`, etc.) sont préfixés par `_` et
exposés par des propriétés sans mutateur. Écrire `compte.solde = 100` lève `AttributeError`.

Un compte supprimé par son propriétaire passe au statut `CLOTURE` avec la méthode `cloturer`, qui
vérifie qu'il est actif et vide. Aucune méthode ne permet de le rouvrir.

Le solde ne change que par `crediter` et `debiter`. Les deux vérifient le statut du compte et la
validité du montant ; `debiter` refuse en plus tout montant supérieur au solde. Le constructeur
refuse un solde négatif. En base, une contrainte `CHECK (solde >= 0)` ajoute une protection.

`Transaction` est une `dataclass(frozen=True)` : une ligne d'historique ne se modifie jamais.
Corriger une erreur consiste à ajouter une ligne `ANNULATION`.

## EC4 — Exceptions métier

Fichier : `domaine/exceptions.py`. Toutes les erreurs dérivent de `KampusBankError`.

| Exception | Cas |
|---|---|
| `ValidationError`, `EmailDejaUtiliseError` | RG14 à RG17 |
| `AuthentificationError`, `UtilisateurBloqueError` | identifiants, RG3 |
| `AccesRefuseError` | RG2 |
| `SuppressionImpossibleError` | RG6 |
| `CompteBloqueError` | RG7 |
| `CompteClotureError` | opération sur un compte clôturé (RG6) |
| `SoldeInsuffisantError` | RG9, RG10 |
| `MontantHorsLimitesError` | RG8 à RG10 |
| `VirementInvalideError` | virement vers le même compte |
| `AnnulationImpossibleError` | RG13 |
| `PersistanceError`, `ConfigurationError` | stockage, configuration |

La fonction `proteger` (`ihm/controleurs/base.py`) intercepte uniquement `KampusBankError` et
affiche son message. Une erreur de programmation n'est pas masquée. Il n'existe aucun `except:`
vide.

## EC5 — Validation centralisée

Fichier : `domaine/validation.py`. Il contient `valider_email`, `valider_telephone`,
`valider_mot_de_passe`, `valider_montant` et `lire_date`.

L'inscription, la modification de profil et la modification d'un client par l'administrateur
appellent toutes `valider_donnees_personnelles`. Les opérations appellent `valider_montant`. Les
vues transmettent du texte brut, regroupé dans `SaisiePersonnelle` ; la validation renvoie des
données typées (`DonneesPersonnelles`, `Decimal`, `date`).

Un montant saisi est comparé à un format strict : « 1 500,50 » est accepté, mais « 1e2 » ou
« 1.000 » sont refusés, car leur lecture serait ambiguë.

L'unicité de l'email demande un accès aux données : elle est écrite une seule fois dans la
fonction de service `verifier_email_libre`. Les montants utilisent exclusivement
`decimal.Decimal`, et sont enregistrés sous forme de chaînes en JSON pour rester exacts.

## EC6 — Persistance isolée

Fichiers : `persistance/depot.py`, `json_depot.py`, `mysql_depot.py`.

`Depot` est une classe abstraite : enregistrer, lister, supprimer, réserver un identifiant et
ouvrir une **unité de travail**. Les recherches (par email, IBAN, propriétaire) sont écrites une
fois dans la classe de base.

**Atomicité (RG11).** Les deux soldes et les deux lignes d'historique d'un virement sont écrits
dans la même unité de travail.

- `DepotJSON` copie ses dictionnaires à l'entrée du bloc et les restaure en cas d'exception. Le
  fichier n'est écrit qu'à la fin, dans un fichier temporaire qui remplace ensuite l'ancien
  (`os.replace`) : il n'est jamais à moitié écrit. Si Windows verrouille le fichier un instant
  (antivirus, indexation), le remplacement est réessayé.
- `DepotMySQL` utilise `START TRANSACTION`, `commit` et `rollback`.

Les dépôts renvoient des **copies** des objets. Une modification qui échoue en cours de route ne
contamine donc pas les données enregistrées.

L'implémentation MySQL a été ajoutée sans modifier les services. Seul l'assemblage la choisit,
selon la configuration.

## EC7 — Configuration externalisée

`kampusbank.toml` est lu avec `tomllib` par `config/configuration.py`. Il contient le type de
persistance, le fichier de données et son contenu initial, les paramètres MySQL, les seuils de la RG3, le coût bcrypt,
les montants limites des RG8 à RG10 et l'administrateur initial.

L'administrateur n'est créé que si aucun n'existe, et son mot de passe est haché avant
enregistrement. Le mot de passe présent dans le fichier convient à une démonstration ;
l'administrateur peut le changer dans la page « Mon profil ».

Au premier lancement, `data/demo.json` est copié vers `data/kampusbank.json`. Seul le premier est
suivi par Git : les données saisies par de vrais utilisateurs ne sont donc pas publiées.

## EC8 — Interface séparée du métier (MVC)

- **Modèle** : domaine et services.
- **Vues** (`ihm/vues`) : widgets Tkinter. Elles affichent et fournissent les saisies ; les
  actions des boutons leur sont injectées sous forme de fonctions.
- **Contrôleurs** (`ihm/controleurs`) : lisent la vue, appellent un service, mettent en forme le
  résultat.

`ihm/application.py` gère la navigation entre connexion, inscription et espaces. Les composants
`Menu`, `Formulaire`, `Tableau` et `Liste` évitent de répéter le code graphique. Les couleurs, les
polices et les coins arrondis sont définis à un seul endroit : la classe `Theme` de
`ihm/vues/style.py`.

**Graphiques.** `StatistiqueService.activite` calcule les chiffres : six derniers mois, total des
soldes jour par jour, comptes par type et plus gros soldes. Les opérations annulées ne comptent pas
dans les dépôts et les retraits. Les graphiques (`ihm/vues/graphiques.py`) sont dessinés sur un
`Canvas` Tkinter, sans bibliothèque supplémentaire ; le survol affiche la valeur exacte.

**Documents PDF.** Le contrôleur `ihm/controleurs/export.py` demande les données aux services, donc
avec les mêmes contrôles d'accès que l'écran. Il les passe à une fonction de
`documents/modeles.py`, qui renvoie un document sans savoir où il sera enregistré. Les en-têtes, les
tableaux et les pieds de page sont communs à tous les modèles (classe `Document`). fpdf2 n'est
chargé qu'au premier export, pour ne pas ralentir le démarrage.

Masquer un écran ne suffit pas à protéger une fonction : le contrôle d'accès (RG2) est fait dans
les services par `Session.exiger_client` et `Session.exiger_admin`. Un client ne peut agir que
sur ses propres comptes (`CompteService.mon_compte`). Changer de mot de passe exige le mot de passe
actuel.

## EC9 — Tests automatisés

| Fichier | Contenu |
|---|---|
| `tests/test_authentification.py` | RG1 à RG3, RG14 à RG16, profil |
| `tests/test_operations.py` | RG4 à RG12, RG17, encapsulation |
| `tests/test_administration.py` | RG13, recherche, persistance, configuration, couches |
| `tests/test_documents.py` | contenu des PDF, reçus, chiffres des graphiques |
| `tests/test_ihm.py` | parcours dans la vraie interface : connexion, dépôt, profil, export |

Chaque test utilise son propre dossier `tmp_path` : le vrai fichier de données n'est jamais
touché et les tests sont indépendants. L'horloge est simulée et le coût bcrypt réduit pour une
exécution rapide. Les noms des tests reprennent le numéro de la règle vérifiée.

Le test d'atomicité provoque volontairement une panne entre les deux écritures d'un virement,
puis vérifie que les soldes et l'historique n'ont pas changé.

`DepotMySQL` n'est pas couvert par les tests automatisés : il demande un serveur MySQL.

## EC10 — Lisibilité

Le code suit la PEP 8 (vérifiée par `ruff`), porte des annotations de type partout (`mypy` en
mode strict) et des docstrings pour les classes et méthodes publiques. La configuration de ces
outils est dans `pyproject.toml`.

# 3. Choix d'interprétation

Le cahier des charges laisse certains points ouverts. Voici les décisions prises.

| Sujet | Décision |
|---|---|
| Dernière opération (RG13) | Opération la plus récente du compte. Si c'est déjà une annulation, on refuse. |
| Annulation d'un virement | Les deux comptes sont restaurés. Refus si le destinataire a dépensé l'argent ou si un compte est bloqué ou supprimé. |
| Champ `reference_id` | Ajouté à `Transaction` pour relier les deux lignes d'un virement et l'annulation à son origine. |
| Champs ajoutés à `User` | `echecs_connexion` et `bloque_jusqu_a`, nécessaires à la RG3. |
| Suppression d'un client | Autorisée seulement si tous ses comptes sont à 0,00 € (cohérent avec la RG6). |
| Compte supprimé | Il est clôturé. Son historique reste consultable par le client et l'administrateur. |
| Compte bloqué | Son propriétaire ne peut pas le supprimer, même vide. |
| Nombre de comptes | Les comptes clôturés sont exclus. |
| Total des dépôts | Les dépôts annulés sont exclus. |
| Critères de recherche | Combinés par un ET logique, recherche partielle. |

# 4. Limites et évolutions possibles

- L'application suppose un seul utilisateur à la fois, comme demandé. Avec plusieurs postes sur
  la même base MySQL, il faudrait verrouiller les lignes (`SELECT ... FOR UPDATE`).
- Les recherches chargent toutes les données en mémoire : suffisant pour ce volume, à remplacer
  par des requêtes ciblées pour une grande base.
- Les PDF utilisent les polices standard : un caractère qu'elles ne contiennent pas (un nom en
  arabe ou en chinois, par exemple) est remplacé par « ? ».
- Évolutions envisageables : plafonds par type de compte, changement
  obligatoire du mot de passe administrateur.

# 5. Diagrammes UML

Dans les diagrammes de séquence, la réservation des identifiants (`prochain_id`) n'est pas
représentée.

![Diagramme de cas d'utilisation](diagrammes/cas_utilisation.png)

![Diagramme de classes du domaine](diagrammes/classes_domaine.png)

![Diagramme de classes de l'architecture](diagrammes/classes_architecture.png)

![Diagramme de séquence : se connecter](diagrammes/sequence_connexion.png)

![Diagramme de séquence : virer vers un IBAN](diagrammes/sequence_virement.png)

![Diagramme de séquence : annuler la dernière opération](diagrammes/sequence_annulation.png)
