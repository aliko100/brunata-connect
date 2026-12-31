import unittest
from datetime import date
from decimal import Decimal
from tempfile import TemporaryDirectory

from app.model import Store


class Sync(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = tmp.name + "/db"
        self.db = Store(self.path)
        self.addCleanup(self.db.conn.close)

    def test_gaps_start_with_first_reading_and_end_at_previous_month(self):
        today = date(2026, 3, 1)
        self.assertEqual(self.db.missing_months(today), [])
        self.db.save({
            ("2025-09", True): 1,
            ("2025-10", False): 4,
            ("2025-12", False): 0,
            ("2026-01", True): 3,
            ("2026-02", False): None,
            ("2026-04", True): 2,
        }, "first", "history")
        self.assertEqual(self.db.missing_months(today), ["2025-11", "2026-01", "2026-02"])
        self.db.save({("2026-02", False): 0}, "second", "auto")
        self.assertEqual(self.db.missing_months(today), ["2025-11", "2026-01"])
        self.db.put(calendar_version=0)
        self.assertEqual(self.db.missing_months(today), [])

    def test_import_reports_new_and_corrected_measurements_across_restart(self):
        first = self.db.save({
            ("2026-02", True): 5,
            ("2026-01", False): Decimal("0.00"),
            ("2025-11", False): 4,
            ("2025-10", False): 7,
        }, "first", "history")
        self.assertEqual(first, {"new": ["2025-10", "2025-11", "2026-01"], "corrected": []})
        rows = {
            ("2026-02", False): 0,
            ("2026-01", False): 0,
            ("2025-12", False): 2,
            ("2025-11", False): 0,
            ("2025-10", False): 3,
            ("2026-03", True): 1,
        }
        changed = self.db.save(rows, "second", "auto")
        self.assertEqual(changed, {
            "new": ["2025-12", "2026-02"],
            "corrected": ["2025-10", "2025-11"],
        })
        restarted = Store(self.path)
        self.addCleanup(restarted.conn.close)
        self.assertEqual(restarted.get("sync_result"), changed)
        rows["2026-03", True] = 9
        self.assertEqual(restarted.save(rows, "third", "manual"), {"new": [], "corrected": []})
        self.assertEqual(restarted.get("sync_date"), "third")
        self.assertEqual(restarted.get("sync_result"), {"new": [], "corrected": []})

    def test_forecast_never_replaces_actual_or_counts_as_correction(self):
        self.db.save({("2025-12", False): 0}, "first", "history")
        self.db.save({
            ("2025-12", True): 4,
            ("2026-01", False): 1,
            ("2026-01", True): 5,
        }, "second", "manual")
        self.assertEqual(self.db.months(False), {"2025-12": 0, "2026-01": 1})
        self.assertEqual(self.db.get("sync_result"), {"new": ["2026-01"], "corrected": []})
        self.assertEqual(self.db.payload(date(2026, 2, 1))["last_month"], 1)

    def test_invalid_month_rolls_back_readings_and_result(self):
        self.db.save({("2025-12", False): 0}, "first", "history")
        with self.assertRaises(ValueError):
            self.db.save({("2025-12", False): 3, ("2026-13", False): 4}, "bad", "auto")
        self.assertEqual(self.db.get("sync_result"), {"new": ["2025-12"], "corrected": []})
        self.assertEqual(self.db.get("sync_date"), "first")
        self.assertEqual(self.db.months(False), {"2025-12": 0})
