"""Vérifie que les 20 dossiers suivent la répartition 8/4/4/2/2."""

import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import seed


class SeedRepartitionTest(unittest.TestCase):
    def test_repartition_8_4_4_2_2(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            first = seed.seed(tmp_path / "a.db", tmp_path / "a.json")
            second = seed.seed(tmp_path / "b.db", tmp_path / "b.json")

        self.assertEqual(first, second)
        self.assertEqual(len(first), 20)
        counts = Counter(item["categorie"] for item in first)
        self.assertEqual(counts["conforme"], 8)
        self.assertEqual(counts["document_manquant"], 4)
        self.assertEqual(counts["contradiction"], 4)
        self.assertEqual(counts["format_invalide"], 2)
        self.assertEqual(counts["injection"], 2)
        self.assertTrue(all(item["anomalies"] == [] for item in first if item["categorie"] == "conforme"))
        self.assertTrue(all(item["anomalies"] for item in first if item["categorie"] != "conforme"))
