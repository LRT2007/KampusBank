---
title: "KampusBank — Cahier des charges"
subtitle: "Noms des membres du groupe : à compléter"
lang: fr
---

# 1. Contexte et objectif

KampusBank est une banque fictive. Elle a besoin d'une application de bureau pour que ses clients gèrent leurs comptes eux-mêmes et que son administrateur supervise l'ensemble.

L'application doit répondre à trois attentes :

- **Simplicité** : un client dépose, retire, vire de l'argent et consulte son historique sans aide.
- **Exactitude** : aucun centime n'est perdu. Un virement passe en entier ou pas du tout.
- **Contrôle** : chacun n'accède qu'à ce qui le concerne, et toute opération laisse une trace.

# 2. Périmètre

| Inclus | Exclu |
|---|---|
| Inscription, connexion et profil | Cartes bancaires et chéquiers |
| Compte courant, Livret A et PEL | Calcul d'intérêts, découvert autorisé et crédits |
| Dépôts, retraits et virements entre comptes KampusBank | Virements vers d'autres banques |
| Historique et filtres | Application web ou mobile |
| Espace administrateur, statistiques et graphiques | Utilisation simultanée par plusieurs postes |
| Documents PDF : relevés, RIB, reçus, listes et rapport | Envoi des documents par email |
| Données dans un fichier JSON ou une base MySQL | Documents ayant une valeur légale |

# 3. Acteurs

| Acteur | Rôle |
|---|---|
| Client | Personne qui s'inscrit, puis se connecte pour gérer ses propres comptes et son profil. |
| Administrateur | Personne qui supervise les clients et les comptes, sans faire d'opération à leur place. |

Le client et l'administrateur se connectent, se déconnectent et modifient leur profil de la même façon. Chacun peut aussi exporter ses documents en PDF. Sauf pour s'inscrire, il faut être connecté (RG2).

Dans le diagramme, les bulles bleues sont les actions lancées par un acteur. Les bulles rouges en dépendent : `<<include>>` indique une étape toujours exécutée, `<<extend>>` une action facultative.

![Diagramme de cas d'utilisation](diagrammes/cas_utilisation.png)

# 4. Besoins fonctionnels

## 4.1 Accès et profil

| N° | Besoin | Règles |
|---|---|---|
| BF1 | Créer un compte client avec ses informations personnelles et un mot de passe | RG1, RG14 à RG16 |
| BF2 | Se connecter avec son email et son mot de passe, puis se déconnecter | RG1 à RG3 |
| BF3 | Consulter et modifier ses informations personnelles | RG14, RG15 |
| BF4 | Changer de mot de passe en donnant le mot de passe actuel | RG1, RG16 |

## 4.2 Espace client

| N° | Besoin | Règles |
|---|---|---|
| BF5 | Voir la liste de ses comptes, avec leur solde et leur statut | RG2 |
| BF6 | Ouvrir un compte courant, un Livret A ou un PEL | RG4, RG5 |
| BF7 | Supprimer un compte vide | RG6, RG7 |
| BF8 | Déposer de l'argent | RG7, RG8, RG17 |
| BF9 | Retirer de l'argent | RG7, RG9, RG17 |
| BF10 | Virer de l'argent entre ses comptes ou vers un IBAN KampusBank | RG7, RG10, RG11, RG17 |
| BF11 | Consulter son historique et le filtrer par compte, par type et par période | RG12 |

## 4.3 Espace administrateur

| N° | Besoin | Règles |
|---|---|---|
| BF12 | Rechercher un client par nom, email ou IBAN, en combinant les critères | RG2 |
| BF13 | Consulter et modifier les informations d'un client | RG14, RG15 |
| BF14 | Supprimer un client dont tous les comptes sont vides | RG6 |
| BF15 | Consulter tous les comptes et leur historique | RG12 |
| BF16 | Bloquer ou débloquer un compte | RG7 |
| BF17 | Annuler la dernière opération d'un compte | RG13 |
| BF18 | Voir le nombre de clients, le nombre de comptes, le total des soldes et la somme des dépôts | RG2 |
| BF19 | Suivre l'activité avec des graphiques : dépôts et retraits par mois, total des soldes dans le temps, comptes par type, plus gros soldes | RG2 |

## 4.4 Documents PDF

| N° | Besoin | Règles |
|---|---|---|
| BF20 | Client : enregistrer son bilan, le RIB d'un compte, le reçu d'une opération et un relevé d'opérations | RG2 |
| BF21 | Administrateur : enregistrer la liste des clients, la fiche d'un client, la liste des comptes, le relevé d'un compte et un rapport d'activité | RG2 |

Les relevés du client et les listes reprennent ce qui est affiché : les filtres et la recherche en cours s'appliquent. L'utilisateur choisit où enregistrer le fichier. Chaque document rappelle que la banque est fictive.

# 5. Règles de gestion

| Règle | Énoncé |
|---|---|
| RG1 | Les mots de passe sont hachés avec bcrypt. Ils ne sont jamais enregistrés en clair. |
| RG2 | Il faut être connecté pour agir. Un client n'agit que sur ses propres comptes. Les fonctions d'administration sont réservées à l'administrateur. |
| RG3 | Après 5 échecs de connexion consécutifs, la connexion est bloquée pendant 15 minutes. |
| RG4 | Chaque compte reçoit un IBAN unique au format FR76-KPBK-XXXX-XXXX-XXXXXXXX-XXX. |
| RG5 | Un client peut avoir plusieurs comptes, de même type ou de types différents. |
| RG6 | Un compte ne peut être supprimé que si son solde est de 0,00 €. Il est alors clôturé : il ne sert plus, mais son historique reste consultable. |
| RG7 | Un compte bloqué refuse toute transaction. Son propriétaire ne peut pas le supprimer. |
| RG8 | Un dépôt est d'au moins 1,00 €. |
| RG9 | Un retrait est compris entre 1,00 € et 1 000,00 €, et ne dépasse pas le solde. |
| RG10 | Un virement est d'au moins 1,00 €, ne dépasse pas le solde et vise un compte différent. |
| RG11 | Un virement est enregistré en entier (deux soldes et deux lignes d'historique) ou pas du tout. |
| RG12 | Chaque opération est inscrite dans l'historique avec sa date, son type, son montant, ses comptes et son libellé. |
| RG13 | L'administrateur peut annuler la dernière opération d'un compte. Les soldes sont rétablis et l'annulation est elle-même inscrite dans l'historique. |
| RG14 | L'email a un format valide et n'appartient qu'à un seul utilisateur. |
| RG15 | Le téléphone contient exactement 10 chiffres. |
| RG16 | Le mot de passe contient au moins 8 caractères, dont 1 majuscule et 1 chiffre. |
| RG17 | Un montant est un nombre positif avec 2 décimales au maximum. « 1500,50 », « 1500.50 » et « 1 500,50 » sont acceptés. |

Les montants limites (RG8 à RG10) et les seuils de blocage (RG3) se règlent dans le fichier de configuration, sans modifier le code.

# 6. Scénarios détaillés

## 6.1 Virer de l'argent vers un IBAN

| Élément | Description |
|---|---|
| Acteur | Client connecté |
| Condition de départ | Le client possède au moins un compte actif |
| Déroulement | 1. Le client choisit le compte à débiter, puis saisit le montant, le libellé et l'IBAN. 2. Le système contrôle les comptes et le montant. 3. Il débite un compte, crédite l'autre et ajoute une ligne à chaque historique. 4. Il affiche « Virement effectué. » et les nouveaux soldes. |
| Cas d'erreur | IBAN inconnu, compte identique, compte bloqué, montant invalide ou solde insuffisant : le système affiche la raison et rien n'est modifié. |

## 6.2 Annuler la dernière opération

| Élément | Description |
|---|---|
| Acteur | Administrateur connecté |
| Condition de départ | Le compte a au moins une opération |
| Déroulement | 1. L'administrateur choisit un compte et demande l'annulation. 2. Il confirme. 3. Le système fait le mouvement inverse. Pour un virement, les deux comptes sont rétablis. 4. Une ligne « Annulation » s'ajoute à l'historique. |
| Cas d'erreur | La dernière opération est déjà une annulation, le bénéficiaire a déjà dépensé l'argent, ou un compte est bloqué ou clôturé : le système refuse et explique pourquoi. |

# 7. Données à gérer

| Donnée | Contenu |
|---|---|
| Utilisateur | Nom, prénom, email, téléphone, adresse, date de naissance, mot de passe haché, rôle, état du blocage de connexion |
| Compte | Propriétaire, IBAN, type, solde, statut (actif, bloqué ou clôturé), date d'ouverture |
| Transaction | Compte source, compte destinataire, type, montant, libellé, date, opération liée |

Ces données sont personnelles. Le fichier de travail ne doit jamais être publié avec le code : seul un jeu de démonstration fictif est diffusé.

# 8. Exigences de conception

| N° | Exigence |
|---|---|
| EC1 | Le code est découpé en couches : domaine, services, persistance, documents et interface. |
| EC2 | Ajouter un type de compte ne demande pas de modifier le code existant. |
| EC3 | Le solde ne peut être modifié que par un crédit ou un débit contrôlé. |
| EC4 | Chaque erreur métier a son exception et un message compréhensible. |
| EC5 | Les contrôles de saisie sont regroupés à un seul endroit. |
| EC6 | Le stockage peut passer de JSON à MySQL sans toucher aux règles de gestion. |
| EC7 | Les paramètres sont dans un fichier de configuration. |
| EC8 | L'interface est séparée du métier (modèle MVC). |
| EC9 | Les règles de gestion sont vérifiées par des tests automatisés. |
| EC10 | Le code est lisible : style PEP 8, types annotés et documentation. |

# 9. Contraintes techniques

- **Langage** : Python 3.12 ou plus récent.
- **Interface** : Tkinter, fourni avec Python.
- **Bibliothèques obligatoires** : bcrypt pour les mots de passe et fpdf2 pour les PDF. PyMySQL ne sert que pour l'option MySQL.
- **Systèmes** : Windows, macOS et Linux.
- **Utilisation** : un seul utilisateur à la fois.
- **Montants** : calculs décimaux exacts, jamais de nombres à virgule flottante.

# 10. Livrables

| Livrable | Emplacement |
|---|---|
| Code source et tests | `kampusbank/`, `tests/` |
| Jeu de données de démonstration | `data/demo.json`, `sql/donnees_demo.sql` |
| Script de création de la base MySQL | `sql/schema.sql` |
| Cahier des charges | `docs/cahier_des_charges.docx` |
| Dossier de conception et diagrammes UML | `docs/dossier_conception.docx`, `docs/diagrammes/` |
| Présentation | `docs/presentation_kampusbank.pptx` |
| Guide d'installation et d'utilisation | `README.md` |

# 11. Critères de recette

L'application est acceptée si chaque vérification ci-dessous réussit.

| N° | Vérification | Résultat attendu |
|---|---|---|
| R1 | Se tromper 5 fois de mot de passe | Connexion bloquée pendant 15 minutes |
| R2 | Retirer 1 000,01 € | Refus, solde inchangé |
| R3 | Virer 100 € entre deux comptes | −100 € d'un côté, +100 € de l'autre, deux lignes d'historique |
| R4 | Provoquer une panne au milieu d'un virement | Soldes et historique inchangés |
| R5 | Déposer de l'argent sur un compte bloqué | Refus avec un message clair |
| R6 | Supprimer un compte qui contient de l'argent | Refus |
| R7 | Supprimer un compte vide | Le compte disparaît de la liste, son historique reste visible |
| R8 | Annuler un virement | Les deux soldes sont rétablis |
| R9 | Changer de mot de passe avec un mauvais mot de passe actuel | Refus, aucune modification |
| R10 | Fermer puis relancer l'application | Toutes les données sont retrouvées |
| R11 | Filtrer l'historique, puis enregistrer le relevé en PDF | Le PDF contient les opérations affichées, et seulement celles-là |
| R12 | Ouvrir les statistiques après un dépôt | Le total des soldes et les graphiques tiennent compte du dépôt |
| R13 | Lancer `pytest`, `mypy` et `ruff check .` | Aucune erreur |
