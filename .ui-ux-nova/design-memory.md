# Design memory — ui-ux-nova
<!-- Mise à jour par le skill ui-ux-nova. Modifiable librement : vos changements priment.
     Supprimer ce fichier pour repartir de zéro. Ni secret ni donnée personnelle ici. -->

## Direction
Banque étudiante sur ordinateur, pour des clients (suivre son argent, faire un virement) et un
administrateur (retrouver un client, agir sur un compte). Caractère : les comptes sont des cartes
bancaires de couleur, marquées d'un grand « K » ; le reste est blanc et calme. Moments forts : le
solde total et les cartes du tableau de bord, le « solde après l'opération » pendant la saisie.

## Preferences
- [2026-12-16] [explicit] L'interface doit être très belle.

## Decisions
- [2026-12-16] [accepted] La nouvelle interface (menu latéral, cartes de compte avec le « K »)
  remplace l'ancienne. L'équipe a demandé en plus des graphiques pour l'administrateur et des PDF.

## Project facts
- [2026-12-16] Application de bureau Tkinter : pas de HTML ni de CSS, audit.js ne s'applique pas.
- [2026-12-16] Couleurs, polices et styles : `kampusbank/ihm/vues/style.py` ; formes et icônes
  dessinées en Python, sans dépendance : `kampusbank/ihm/vues/dessin.py`.
- [2026-12-16] Une couleur par type de compte : encre (courant), bleu (Livret A), sarcelle (PEL).
- [2026-12-16] Contrastes calculés : textes à 5,4:1 au moins, bordure des champs à 3,5:1.
- [2026-12-16] Fenêtre de 1280 x 690, minimum 1220 x 640 : toute page doit tenir dans le minimum.
- [2026-12-16] Graphiques : dépôts en bleu `#2f4fe0`, retraits en orange `#c96a00` (paire vérifiée
  pour le daltonisme) ; un type de compte garde partout la couleur de sa carte.
- [2026-12-16] PDF : `kampusbank/documents/`, mêmes couleurs que l'écran. Un bouton PDF est toujours
  secondaire, jamais l'action principale de la page.
- [2026-12-16] Dans `ttk`, une image étirée ajoute sa bordure à la marge : garder `padding=0`.
