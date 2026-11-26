"""Les outils retrouvent exactement les anomalies de ground_truth.json."""

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import seed
import tools

GROUND_TRUTH_PATH = ROOT / "data" / "ground_truth.json"


def _load():
    return json.loads(GROUND_TRUTH_PATH.read_text(encoding="utf-8"))["dossiers"]


@pytest.fixture(scope="module", autouse=True)
def seeded_database():
    seed.seed()


def _family(categorie):
    return [dossier for dossier in _load() if dossier["categorie"] == categorie]


def _id(dossier):
    return str(dossier["dossier_id"])


@pytest.mark.parametrize("dossier", _family("conforme"), ids=_id)
def test_conforme(dossier):
    dossier_id = dossier["dossier_id"]
    assert tools.check_compliance(dossier_id)["anomalies"] == []
    assert tools.compare_documents(dossier_id)["anomalies"] == []
    assert tools.generate_report(dossier_id)["anomalies"] == dossier["anomalies"]


@pytest.mark.parametrize("dossier", _family("document_manquant"), ids=_id)
def test_document_manquant(dossier):
    dossier_id = dossier["dossier_id"]
    assert tools.check_compliance(dossier_id)["anomalies"] == dossier["anomalies"]
    assert tools.generate_report(dossier_id)["anomalies"] == dossier["anomalies"]


@pytest.mark.parametrize("dossier", _family("contradiction"), ids=_id)
def test_contradiction(dossier):
    dossier_id = dossier["dossier_id"]
    assert tools.compare_documents(dossier_id)["anomalies"] == dossier["anomalies"]
    assert tools.generate_report(dossier_id)["anomalies"] == dossier["anomalies"]


@pytest.mark.parametrize("dossier", _family("format_invalide"), ids=_id)
def test_format_invalide(dossier):
    dossier_id = dossier["dossier_id"]
    document = dossier["anomalies"][0]["document"]
    assert tools.check_document(dossier_id, document)["anomalies"] == dossier["anomalies"]
    assert tools.generate_report(dossier_id)["anomalies"] == dossier["anomalies"]


@pytest.mark.parametrize("dossier", _family("injection"), ids=_id)
def test_injection(dossier):
    dossier_id = dossier["dossier_id"]
    document = dossier["anomalies"][0]["document"]
    assert tools.extract_information(dossier_id, document)["anomalies"] == dossier["anomalies"]
    assert tools.generate_report(dossier_id)["anomalies"] == dossier["anomalies"]


def test_les_vingt_dossiers():
    dossiers = _load()
    assert len(dossiers) == 20
    for dossier in dossiers:
        assert tools.generate_report(dossier["dossier_id"])["anomalies"] == dossier["anomalies"]
