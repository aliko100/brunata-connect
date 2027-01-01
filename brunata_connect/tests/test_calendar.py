import json
import tempfile
import unittest
from datetime import datetime
from unittest.mock import patch

from app import monthly
from app.model import Store
from app.server import Connect


class CalendarTests(unittest.IsolatedAsyncioTestCase):
    def test_berlin_midnight_with_december_forecast(self):
        points = [
            {
                "x": int(
                    datetime(2026, m, 1, tzinfo=monthly.PORTAL_ZONE).timestamp() * 1000
                ),
                "y": m,
                "isHochrechnung": m == 12,
            }
            for m in range(1, 13)
        ]
        expected = {(f"2026-{m:02}", m == 12): m for m in range(1, 13)}
        doc = monthly.MonthlyPage()
        series = [{"name": "Ausgewählter Abrechnungszeitraum", "data": points}]
        doc.feed(
            '<script type="text/plain" data-chart-id="demo">Monatsvergleich Heizung kWh 01.01.2026 - 31.12.2026 series:'
            + json.dumps(series, ensure_ascii=False)
            + "</script>"
        )
        doc.close()
        self.assertEqual(monthly.decode_chart(doc, 2026), expected)

    async def test_auto_repair_once_and_preserve_credentials(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = tmp + "/db"
            old = Store(path)
            old.put(login={"email": "test", "password": "dummy"})
            old.save(
                {("2024-11", False): 15, ("2025-01", False): 20, ("2025-11", True): 40},
                "old",
                "manual",
            )
            old.conn.execute("DELETE FROM meta WHERE k='calendar_version'")
            old.conn.commit()
            old.conn.close()
            app = Connect(path)
            self.assertTrue(app.db.needs_repair)
            self.assertIsNone(app.payload())
            correct = {
                ("2024-12", False): 15,
                ("2025-01", False): 10,
                ("2025-02", False): 20,
                ("2025-12", True): 40,
            }
            with (
                patch("app.portal.fetch", return_value=correct) as client,
                patch.object(app.discovery, "start"),
            ):
                app.repair_on_start()
                await app.job
                client.assert_awaited_once_with(
                    app.db.get("login"), "history", years=set(),
                    mark_pending=app.mark_login_pending,
                )
            self.assertFalse(app.db.needs_repair)
            self.assertEqual(
                app.db.months(False), {"2024-12": 15, "2025-01": 10, "2025-02": 20}
            )
            self.assertEqual(app.db.months(True), {"2025-12": 40})
            self.assertEqual(
                app.db.conn.execute(
                    "SELECT COUNT(*) FROM readings_before_013"
                ).fetchone()[0],
                3,
            )
            app.db.conn.close()
            reopened = Connect(path)
            reopened.repair_on_start()
            self.assertIsNone(reopened.job)
            self.assertEqual(reopened.db.get("login")["password"], "dummy")
            reopened.db.conn.close()

    def test_incomplete_or_invalid_repair_rolls_back(self):
        db = Store(":memory:")
        self.addCleanup(db.conn.close)
        db.save({("2025-01", False): 10}, "old", "manual")
        db.put(calendar_version=0)
        for data in (
            {("2024-12", False): 3},
            {("2025-02", False): 10, ("2025-99", False): 12},
        ):
            with self.assertRaises(ValueError):
                db.save(data, "new", "history")
            self.assertTrue(db.needs_repair)
            self.assertEqual(db.months(False), {"2025-01": 10})
            self.assertIsNone(db.payload(datetime.now().date()))

    def test_missing_actual_does_not_restore_stale_forecast(self):
        db = Store(":memory:")
        self.addCleanup(db.conn.close)
        db.save({("2024-01", False): 0}, "2024-02-16", "auto")
        db.save({("2024-01", False): None, ("2024-01", True): 20}, "2024-03-16", "auto")
        self.assertEqual(db.months(False), {"2024-01": 0})
        self.assertEqual(db.months(True), {})
