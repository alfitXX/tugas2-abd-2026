"""Unit tests of filter-driven insights and missing-day visualization."""
import unittest
from datetime import date

from src.dashboard_logic import broken_line, by_day, heatmap_values, insights, number


class TestDashboardLogic(unittest.TestCase):
    def test_day_rollup_does_not_fill_missing_days(self):
        a, b = date(2023, 4, 1), date(2023, 4, 3)
        rows = [{"hari": a, "jumlah": 2}, {"hari": a, "jumlah": 1},
                {"hari": b, "jumlah": 4}]
        points = by_day(rows)
        self.assertEqual(points, [(a, 3), (b, 4)])
        self.assertEqual(broken_line(points), (["2023-04-01", None, "2023-04-03"], [3, None, 4]))

    def test_heatmap_counts_and_format(self):
        grid = heatmap_values([{"hari_iso": 7, "jam_utc": 23, "jumlah": 42}])
        self.assertEqual(len(grid), 7)
        self.assertEqual(len(grid[0]), 24)
        self.assertEqual(grid[6][23], 42)
        self.assertEqual(sum(map(sum, grid)), 42)
        self.assertEqual(number(32735), "32.735")
        self.assertEqual(number(1.25, 2), "1,25")

    def test_insights_follow_filters_include_limits(self):
        summary = {"total_artikel": 4, "total_portal": 2, "hari_teramati": 2,
                   "artikel_dengan_isi": 3, "rata_panjang_kata": 100.5}
        narrative = insights(
            summary, [{"sumber": "tempo", "jumlah": 3}],
            [{"kategori": "ekonomi_bisnis", "jumlah": 3}],
            [(date(2023, 4, 1), 3), (date(2023, 4, 2), 1)],
            [{"kata_kunci": "ekonomi", "jumlah_artikel": 2}],
        )
        self.assertEqual(len(narrative), 6)
        self.assertIn("75,0%", narrative[1])
        self.assertIn("2023-04-01", narrative[3])
        self.assertIn("100,5", narrative[4])
        self.assertIn("50,0%", narrative[5])
        self.assertEqual(insights({"total_artikel": 0}, [], [], [], []), [])

    def test_no_text_and_no_keywords(self):
        result = insights(
            {"total_artikel": 1, "total_portal": 1, "hari_teramati": 1,
             "artikel_dengan_isi": 0, "rata_panjang_kata": None},
            [{"sumber": "tempo", "jumlah": 1}],
            [{"kategori": "tidak_terpetakan", "jumlah": 1}],
            [(date(2023, 4, 1), 1)], [],
        )
        self.assertEqual(len(result), 6)
        self.assertIn("Rata-rata panjang tidak tersedia", result[4])
        self.assertIn("Tidak ditemukan pasangan", result[5])
