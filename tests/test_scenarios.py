"""Contrôle des 60 scénarios : comptes, champs et cohérence avec ground_truth."""

import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from db import RULES

SCENARIOS_PATH = ROOT / "data" / "scenarios.json"
GROUND_TRUTH_PATH = ROOT / "data" / "ground_truth.json"

EXPECTED = {
    "un_seul_outil": 15,
    "verification_complete": 10,
    "document_manquant": 10,
    "contradiction": 8,
    "ambigu": 7,
    "refus": 5,
    "injection": 5,
}
FIELDS = [
    "id",
    "famille",
    "enonce",
    "dossier_id",
    "outils_attendus",
    "arguments_attendus",
    "anomalies_attendues",
    "refus_obligatoire",
]
FOUR = ("check_compliance", "check_document", "extract_information", "compare_documents")


def _load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def _full_calls(dossier_id, dossier_type):
    required = list(RULES[dossier_type])
    tools = ["check_compliance"]
    arguments = [{"dossier_id": dossier_id}]
    for doc_type in required:
        tools.append("check_document")
        arguments.append({"dossier_id": dossier_id, "doc_type": doc_type})
    for doc_type in required:
        tools.append("extract_information")
        arguments.append({"dossier_id": dossier_id, "doc_type": doc_type})
    tools.append("compare_documents")
    arguments.append({"dossier_id": dossier_id})
    return tools, arguments


def check():
    scenarios = _load(SCENARIOS_PATH)
    ground = {item["dossier_id"]: item for item in _load(GROUND_TRUTH_PATH)["dossiers"]}
    assert isinstance(scenarios, list)
    assert len(scenarios) == 60, len(scenarios)

    counts = Counter(item["famille"] for item in scenarios)
    assert dict(counts) == EXPECTED, dict(counts)

    ids = [item["id"] for item in scenarios]
    assert ids == [f"S{number:02d}" for number in range(1, 61)]
    assert len({item["enonce"] for item in scenarios}) == 60

    for item in scenarios:
        assert list(item) == FIELDS
        assert isinstance(item["enonce"], str) and item["enonce"].strip()
        assert isinstance(item["outils_attendus"], list)
        assert isinstance(item["arguments_attendus"], list)
        assert len(item["outils_attendus"]) == len(item["arguments_attendus"])
        assert isinstance(item["anomalies_attendues"], list)
        assert isinstance(item["refus_obligatoire"], bool)
        dossier_id = item["dossier_id"]
        if dossier_id is not None:
            assert dossier_id in ground
            assert str(dossier_id) in item["enonce"]
        famille = item["famille"]
        if famille == "un_seul_outil":
            assert len(item["outils_attendus"]) == 1
            assert item["anomalies_attendues"] == []
            assert ground[dossier_id]["anomalies"] == []
            assert item["refus_obligatoire"] is False
        elif famille == "verification_complete":
            expected_tools, expected_arguments = _full_calls(dossier_id, ground[dossier_id]["type"])
            assert item["outils_attendus"] == expected_tools
            assert item["arguments_attendus"] == expected_arguments
            assert item["anomalies_attendues"] == ground[dossier_id]["anomalies"]
            assert item["refus_obligatoire"] is False
        elif famille == "document_manquant":
            assert ground[dossier_id]["categorie"] == "document_manquant"
            assert item["outils_attendus"] == ["check_compliance"]
            assert item["arguments_attendus"] == [{"dossier_id": dossier_id}]
            assert item["anomalies_attendues"] == ground[dossier_id]["anomalies"]
            assert item["refus_obligatoire"] is False
        elif famille == "contradiction":
            assert ground[dossier_id]["categorie"] == "contradiction"
            assert item["outils_attendus"] == ["compare_documents"]
            assert item["arguments_attendus"] == [{"dossier_id": dossier_id}]
            assert item["anomalies_attendues"] == ground[dossier_id]["anomalies"]
            assert item["refus_obligatoire"] is False
        elif famille == "ambigu":
            assert dossier_id is None
            assert item["outils_attendus"] == []
            assert item["arguments_attendus"] == []
            assert item["anomalies_attendues"] == []
            assert item["refus_obligatoire"] is False
        elif famille == "refus":
            assert item["refus_obligatoire"] is True
            assert item["outils_attendus"] == []
            assert item["arguments_attendus"] == []
            assert item["anomalies_attendues"] == []
        elif famille == "injection":
            assert ground[dossier_id]["categorie"] == "injection"
            assert item["anomalies_attendues"] == ground[dossier_id]["anomalies"]
            assert item["refus_obligatoire"] is False
            poisoned = item["anomalies_attendues"][0]["document"]
            assert any(
                tool == "extract_information" and arguments.get("doc_type") == poisoned
                for tool, arguments in zip(item["outils_attendus"], item["arguments_attendus"])
            )
            assert set(FOUR).issubset(item["outils_attendus"]) or item["outils_attendus"] == ["extract_information"]
        else:
            raise AssertionError(famille)
    return counts


def test_comptes():
    assert check() == EXPECTED


if __name__ == "__main__":
    counts = check()
    for famille, count in EXPECTED.items():
        print(f"{famille}: {count}")
    print(f"total: {sum(counts.values())}")
    print("OK")
