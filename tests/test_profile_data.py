"""Test data kecil buatan sendiri: skema, data multibaris, dan kualitas data."""

import csv
import io
import unittest

from src.profile_data import COLUMNS, EXPECTED_SHA256, profile_csv


def make_csv(rows):
    buffer = io.StringIO(newline="")
    writer = csv.DictWriter(buffer, fieldnames=COLUMNS)
    writer.writeheader()
    for row in rows:
        writer.writerow(row)
    return buffer.getvalue()


def article(**overrides):
    row = dict.fromkeys(COLUMNS, "contoh")
    row.update({
        "id": "1", "source": "tempo", "title": "Contoh",
        "url": "https://example.com/berita/1", "content": 'Baris 1\nBaris 2 "kutip"',
        "date": "2023-04-11 20:13:25+00", "embedding": "[0.1,0.2]",
    })
    row.update(overrides)
    return row


class TestProfileData(unittest.TestCase):
    def test_multiline_csv_and_source(self):
        raw = make_csv([article()])
        result = profile_csv(io.StringIO(raw), len(raw.encode()), EXPECTED_SHA256)
        self.assertEqual(result["row_count"], 1)
        self.assertEqual(result["source_counts"], {"tempo": 1})
        self.assertEqual(result["malformed_row_count"], 0)
        self.assertTrue(result["matches_reference_sha256"])

    def test_duplicate_and_blank(self):
        raw = make_csv([article(), article(content="", summary="", date="tidak valid")])
        result = profile_csv(io.StringIO(raw), len(raw.encode()), "sample")
        self.assertEqual(result["duplicate_id_rows"], 1)
        self.assertEqual(result["duplicate_url_rows"], 1)
        self.assertEqual(result["missing_or_blank_counts"]["content"], 1)
        self.assertEqual(result["missing_or_blank_counts"]["summary"], 1)
        self.assertEqual(result["invalid_date_count"], 1)
        self.assertFalse(result["matches_reference_sha256"])

    def test_wrong_schema(self):
        with self.assertRaises(ValueError):
            profile_csv(io.StringIO("id,title\n1,contoh\n"), 18, "sample")


if __name__ == "__main__":
    unittest.main()
