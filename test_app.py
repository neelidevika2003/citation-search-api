from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from fastapi.testclient import TestClient
from app import create_app


class SearchTests(unittest.TestCase):
    def setUp(self):
        directory = self.enterContext(TemporaryDirectory())
        self.api = self.enterContext(TestClient(create_app(Path(directory) / "index.db")))
        self.put("Parcels ship on Friday.\n\nRefunds take seven days.")

    def put(self, body):
        return self.api.put("/documents/shop", json={"title": "Handbook", "body": body})

    def search(self, term):
        return self.api.get("/search", params={"q": term}).json()["hits"]

    def test_cited_second_paragraph_and_stemming(self):
        hit, = self.search("refund")
        self.assertTrue(hit["citation"].startswith("shop#p2@"))
        self.assertEqual(hit["excerpt"], "Refunds take seven days.")

    def test_replacement_removes_stale_passages(self):
        self.put("Credits take a week.")
        self.assertEqual(self.search("refund"), [])
        self.assertEqual(len(self.search("credit")), 1)

    def test_identical_reindex_is_stable(self):
        original = self.search("refund")
        self.put("Parcels ship on Friday.\n\nRefunds take seven days.")
        self.assertEqual(original, self.search("refund"))

    def test_reject_blank_and_keep_old_data(self):
        self.assertEqual(self.put("    ").status_code, 422)
        self.assertEqual(len(self.search("refund")), 1)

    def test_search_limit_and_punctuation(self):
        self.assertEqual(self.search('""'), [])
        self.assertEqual(self.api.get("/search?q=refund&limit=0").status_code, 422)
