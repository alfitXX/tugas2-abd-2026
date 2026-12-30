"""Cek bahwa teks artikel tidak ikut paket publikasi."""

import json
import tempfile
import unittest
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

from src.prepare_hf_dataset import ALLOWED_STAGE_FILES, stage_public_dataset


class TestPreparePublicDataset(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.source = self.root / "processed"
        self.source.mkdir()
        self.profile = self.root / "profile.json"
        self.card = self.root / "card.md"
        self.dest = self.root / "publish"
        self.card.write_text("# Sample card", encoding="utf-8")
        self.profile.write_text(json.dumps({
            "matches_reference_sha256": True,
            "clean_rows": 1,
            "keyword_document_pairs": 1,
        }), encoding="utf-8")
        self.article = {
            "id": ["1"], "sumber": ["contoh"], "tanggal": ["2023-03-04"],
            "kategori": ["ekonomi_bisnis"], "url": ["https://example.com/1"],
            "panjang_kata": [3], "memiliki_isi": [True],
        }
        pq.write_table(pa.table(self.article), self.source / "berita.parquet")
        pq.write_table(pa.table({"id": ["1"], "kata_kunci": ["ekonomi"]}), self.source / "kata_kunci.parquet")
        pq.write_table(pa.table({"isi": ["teks lokal"]}), self.source / "berita_teks_lokal.parquet")

    def tearDown(self):
        self.tmp.cleanup()

    def test_only_whitelisted_files(self):
        actual = stage_public_dataset(self.source, self.profile, self.card, self.dest)
        self.assertEqual(set(actual), ALLOWED_STAGE_FILES)
        self.assertFalse((self.dest / "berita_teks_lokal.parquet").exists())

    def test_rejects_extra_text_column(self):
        self.article["isi"] = ["teks lokal"]
        pq.write_table(pa.table(self.article), self.source / "berita.parquet")
        with self.assertRaisesRegex(ValueError, "whitelist"):
            stage_public_dataset(self.source, self.profile, self.card, self.dest)


if __name__ == "__main__":
    unittest.main()
