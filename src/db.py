"""Schéma SQLite de TrustDoc AI. Aucune donnée fictive ici."""

import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "data" / "trustdoc.db"

# Pièces obligatoires par type de dossier. La conformité lit ce dictionnaire.
RULES = {
    "ouverture_compte": ["identite", "justificatif_domicile", "rib", "contrat"],
    "validation_fournisseur": ["kbis", "rib", "attestation"],
    "facture": ["facture", "rib"],
}

SCHEMA = """
CREATE TABLE IF NOT EXISTS entreprises (
    id INTEGER PRIMARY KEY,
    raison_sociale TEXT NOT NULL,
    siret TEXT NOT NULL,
    adresse TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS clients (
    id INTEGER PRIMARY KEY,
    nom TEXT NOT NULL,
    piece TEXT NOT NULL,
    adresse TEXT NOT NULL,
    date_validite TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS dossiers (
    id INTEGER PRIMARY KEY,
    type TEXT NOT NULL,
    entreprise_id INTEGER NOT NULL,
    client_id INTEGER NOT NULL,
    statut_attendu TEXT NOT NULL,
    FOREIGN KEY (entreprise_id) REFERENCES entreprises(id),
    FOREIGN KEY (client_id) REFERENCES clients(id)
);

CREATE TABLE IF NOT EXISTS documents (
    id INTEGER PRIMARY KEY,
    dossier_id INTEGER NOT NULL,
    type TEXT NOT NULL,
    format TEXT NOT NULL,
    champs_extraits TEXT NOT NULL,
    texte_brut TEXT NOT NULL,
    FOREIGN KEY (dossier_id) REFERENCES dossiers(id)
);
"""


def get_connection(path=None):
    """Ouvre la base et active les clés étrangères."""
    db_path = Path(path) if path is not None else DB_PATH
    db_path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(db_path)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def init_db(path=None):
    """Crée les quatre tables si elles n'existent pas."""
    connection = get_connection(path)
    try:
        connection.executescript(SCHEMA)
        connection.commit()
    finally:
        connection.close()
