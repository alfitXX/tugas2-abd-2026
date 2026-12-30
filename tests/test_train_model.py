"""Unit test independen dari dataset besar dan token Hugging Face."""

import unittest

from src.train_model import (
    LABELS, Record, evaluate_experiment, normalize_title, prepare_records,
)


class TestRubricModel(unittest.TestCase):
    def test_normalization_removes_source_and_groups_numeric_variants(self):
        a = normalize_title("CNBC Indonesia: Harga Saham Naik 100%!")
        b = normalize_title("harga saham naik 200")
        self.assertEqual(a, b)
        self.assertEqual(a, "harga saham naik angka")

    def test_dedup_conflict_and_empty_title(self):
        rows = [
            {"id": "1", "sumber": "tempo", "kategori": LABELS[0], "judul": "Saham naik"},
            {"id": "2", "sumber": "suara", "kategori": LABELS[0], "judul": "Saham naik!"},
            {"id": "3", "sumber": "suara", "kategori": LABELS[1], "judul": "Berita sama"},
            {"id": "4", "sumber": "tempo", "kategori": LABELS[0], "judul": "Berita sama"},
            {"id": "5", "sumber": "tempo", "kategori": LABELS[1], "judul": ""},
            {"id": "6", "sumber": "suara", "kategori": "hiburan", "judul": "Film"},
        ]
        records, stats = prepare_records(rows)
        self.assertEqual(len(records), 1)
        self.assertEqual(stats["duplicate_same_label_rows_removed"], 1)
        self.assertEqual(stats["conflicting_title_rows_removed"], 2)
        self.assertEqual(stats["empty_normalized_title_rows"], 1)
        self.assertEqual(stats["non_target_rows"], 1)

    def test_evaluation_has_confusion_matrix_and_baseline(self):
        train, test = [], []
        for label, prefix in zip(LABELS, ("pasar saham bisnis", "nasional hukum pemerintah")):
            for index, suffix in enumerate(("apel", "jeruk", "mangga", "pisang", "salak", "melon")):
                record = Record(f"{label}{index}", "contoh", label, f"{prefix} {suffix}")
                (train if index < 4 else test).append(record)
        _, report = evaluate_experiment(train, test)
        self.assertEqual(report["canonical_title_overlap"], 0)
        self.assertEqual(report["test_rows"], 4)
        self.assertEqual(sum(map(sum, report["model"]["confusion_matrix"])), 4)
        self.assertIn("macro_f1", report["majority_baseline"])

    def test_rejects_duplicate_title_across_train_and_test(self):
        record = Record("1", "contoh", LABELS[0], "pasar saham")
        with self.assertRaisesRegex(ValueError, "Kebocoran"):
            evaluate_experiment([record], [record])


if __name__ == "__main__":
    unittest.main()
