-- Schéma de la base KampusBank (MySQL 8 / MariaDB)
CREATE DATABASE IF NOT EXISTS kampusbank CHARACTER SET utf8mb4;
USE kampusbank;

DROP TABLE IF EXISTS transactions, comptes_bancaires, users, sequences;

CREATE TABLE users (
    id                INT PRIMARY KEY,
    nom               VARCHAR(100) NOT NULL,
    prenom            VARCHAR(100) NOT NULL,
    email             VARCHAR(190) NOT NULL UNIQUE,
    telephone         CHAR(10)     NOT NULL,
    adresse           VARCHAR(255) NOT NULL,
    date_naissance    DATE         NOT NULL,
    mot_de_passe_hash VARCHAR(100) NOT NULL,
    admin             BOOLEAN      NOT NULL DEFAULT FALSE,
    echecs_connexion  INT          NOT NULL DEFAULT 0,
    bloque_jusqu_a    DATETIME(6)  NULL
);

CREATE TABLE comptes_bancaires (
    id              INT PRIMARY KEY,
    proprietaire_id INT           NOT NULL,
    iban            VARCHAR(40)   NOT NULL UNIQUE,
    type            VARCHAR(20)   NOT NULL,
    solde           DECIMAL(15,2) NOT NULL DEFAULT 0.00 CHECK (solde >= 0),
    statut          ENUM('ACTIF','BLOQUE','CLOTURE') NOT NULL DEFAULT 'ACTIF',
    date_creation   DATETIME(6)   NOT NULL,
    FOREIGN KEY (proprietaire_id) REFERENCES users(id)
);

-- Pas de clé étrangère vers les comptes : l'historique survit à leur suppression.
CREATE TABLE transactions (
    id                     INT PRIMARY KEY,
    compte_source_id       INT NULL,
    compte_destinataire_id INT NULL,
    type    ENUM('DEPOT','RETRAIT','VIREMENT_EMIS','VIREMENT_RECU','ANNULATION') NOT NULL,
    montant                DECIMAL(15,2) NOT NULL CHECK (montant > 0),
    libelle                VARCHAR(255)  NOT NULL DEFAULT '',
    date                   DATETIME(6)   NOT NULL,
    reference_id           INT NULL
);

CREATE TABLE sequences (
    nom    VARCHAR(30) PRIMARY KEY,
    valeur INT NOT NULL
);
