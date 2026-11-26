"""Charge 20 factures fictives Kaggle dans la base, dossiers 201 à 220."""

import json
from pathlib import Path

from db import ROOT, get_connection, init_db

SOURCE = ROOT / "data" / "generated-invoices"
FIRST_ID = 201
COUNT = 20


def _samples():
    found = []
    for path in sorted(SOURCE.glob("sample_*.json")):
        name = path.name
        if ".ocr." in name or name.endswith("_failed.json"):
            continue
        payload = json.loads(path.read_text(encoding="utf-8"))
        data = payload.get("data") if isinstance(payload, dict) else None
        if not isinstance(data, dict):
            continue
        invoice = data.get("invoice") or {}
        seller = data.get("seller") or {}
        client = data.get("client") or {}
        totals = data.get("totals") or {}
        payment = data.get("payment") or {}
        if not all([invoice.get("number"), seller.get("name"), client.get("name"), payment.get("iban")]):
            continue
        if totals.get("due") is None:
            continue
        found.append(data)
        if len(found) == COUNT:
            break
    if len(found) < COUNT:
        raise RuntimeError(f"{len(found)} factures utilisables, {COUNT} attendues")
    return found


def _champs(data):
    return {
        "client": data["client"]["name"],
        "date": data["invoice"]["date"],
        "iban": data["payment"]["iban"],
        "montant": data["totals"]["due"],
        "numero": data["invoice"]["number"],
        "vendeur": data["seller"]["name"],
    }


def _texte(champs, doc_type):
    lignes = [f"Document : {doc_type}."]
    for cle in sorted(champs):
        lignes.append(f"{cle} : {champs[cle]}.")
    return " ".join(lignes)


def _rib(champs, dossier_id):
    iban = champs["iban"]
    montant = champs["montant"]
    if 215 <= dossier_id <= 217:
        iban = f"{iban}-DIFF"
    if 218 <= dossier_id <= 220:
        montant = float(montant) + 1000
    return {
        "iban": iban,
        "montant": montant,
        "titulaire": champs["client"],
    }


def load():
    """Remplace les dossiers 201 à 220. Les dossiers 101 à 120 restent en place."""
    init_db()
    connection = get_connection()
    try:
        connection.execute("DELETE FROM documents WHERE dossier_id BETWEEN ? AND ?", (FIRST_ID, FIRST_ID + COUNT - 1))
        connection.execute("DELETE FROM dossiers WHERE id BETWEEN ? AND ?", (FIRST_ID, FIRST_ID + COUNT - 1))
        connection.execute("DELETE FROM clients WHERE id BETWEEN ? AND ?", (FIRST_ID, FIRST_ID + COUNT - 1))
        connection.execute("DELETE FROM entreprises WHERE id BETWEEN ? AND ?", (FIRST_ID, FIRST_ID + COUNT - 1))
        next_doc = connection.execute("SELECT COALESCE(MAX(id), 0) + 1 FROM documents").fetchone()[0]
        for offset, data in enumerate(_samples()):
            dossier_id = FIRST_ID + offset
            champs = _champs(data)
            seller = data["seller"]
            client = data["client"]
            statut = "conforme" if dossier_id < 215 else "contradiction"
            connection.execute(
                "INSERT INTO entreprises (id, raison_sociale, siret, adresse) VALUES (?, ?, ?, ?)",
                (dossier_id, seller["name"], f"{dossier_id:014d}", seller.get("address") or ""),
            )
            connection.execute(
                "INSERT INTO clients (id, nom, piece, adresse, date_validite) VALUES (?, ?, ?, ?, ?)",
                (
                    dossier_id,
                    client["name"],
                    champs["numero"],
                    client.get("address") or "",
                    data["invoice"].get("due_date") or champs["date"],
                ),
            )
            connection.execute(
                "INSERT INTO dossiers (id, type, entreprise_id, client_id, statut_attendu) VALUES (?, ?, ?, ?, ?)",
                (dossier_id, "facture", dossier_id, dossier_id, statut),
            )
            for doc_type, fields in (("facture", champs), ("rib", _rib(champs, dossier_id))):
                connection.execute(
                    """
                    INSERT INTO documents (id, dossier_id, type, format, champs_extraits, texte_brut)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (
                        next_doc,
                        dossier_id,
                        doc_type,
                        "pdf",
                        json.dumps(fields, ensure_ascii=False, sort_keys=True),
                        _texte(fields, doc_type),
                    ),
                )
                next_doc += 1
        connection.commit()
    finally:
        connection.close()


if __name__ == "__main__":
    load()
    print(f"dossiers {FIRST_ID} à {FIRST_ID + COUNT - 1} chargés")
