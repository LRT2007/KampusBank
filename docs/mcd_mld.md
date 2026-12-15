# MCD / MLD (persistance MySQL)

## MCD

```mermaid
erDiagram
    USER ||--o{ COMPTE_BANCAIRE : possede
    COMPTE_BANCAIRE |o--o{ TRANSACTION : "est source de"
    COMPTE_BANCAIRE |o--o{ TRANSACTION : "est destinataire de"
```

Cardinalités : USER (0,n) – COMPTE (1,1) ; COMPTE (0,n) – TRANSACTION (0,1) pour chacun des
deux rôles.

## MLD

- **users** (<u>id</u>, nom, prenom, email, telephone, adresse, date_naissance,
  mot_de_passe_hash, admin, echecs_connexion, bloque_jusqu_a)
- **comptes_bancaires** (<u>id</u>, #proprietaire_id, iban, type, solde, statut, date_creation)
- **transactions** (<u>id</u>, compte_source_id, compte_destinataire_id, type, montant, libelle,
  date, reference_id)
- **sequences** (<u>nom</u>, valeur) : table technique des identifiants

`compte_source_id` et `compte_destinataire_id` sont des références logiques, sans contrainte
`FOREIGN KEY`, afin de conserver l'historique lorsqu'un client et ses comptes vides sont supprimés.

Le statut d'un compte est `ACTIF`, `BLOQUE` ou `CLOTURE`. Un compte supprimé par son propriétaire
reste dans la table avec le statut `CLOTURE`, pour que son historique reste consultable.
