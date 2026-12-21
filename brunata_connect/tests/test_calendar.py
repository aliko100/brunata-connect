import os
import tempfile
import unittest
from datetime import datetime
from unittest.mock import patch

from playwright.async_api import async_playwright

from app import portal
from app.model import Store
from app.server import Connect


class CalendarTests(unittest.IsolatedAsyncioTestCase):
    async def test_german_midnight_in_utc_browser(self):
        points = [
            {
                "x": int(
                    datetime(2026, m, 1, tzinfo=portal.PORTAL_ZONE).timestamp() * 1000
                ),
                "y": m,
                "isHochrechnung": m == 12,
            }
            for m in range(1, 13)
        ]
        expected = {(f"2026-{m:02}", m == 12): m for m in range(1, 13)}
        import json

        doc = portal.MonthlyPage()
        series = [{"name": "Ausgewählter Abrechnungszeitraum", "data": points}]
        doc.feed(
            '<script type="text/plain" data-chart-id="demo">Monatsvergleich Heizung kWh 01.01.2026 - 31.12.2026 series:'
            + json.dumps(series, ensure_ascii=False)
            + "</script>"
        )
        self.assertEqual(portal.decode_chart(doc, 2026), expected)
        async with async_playwright() as pw:
            browser = await pw.chromium.launch(executable_path=os.getenv("CHROMIUM"))
            page = await browser.new_page(timezone_id="UTC")
            await page.set_content('<div id="chart">kWh</div>')
            await page.evaluate(
                """points => {
              window.Highcharts={charts:[{renderTo:document.getElementById('chart'),
                subtitle:{textStr:'01.01.2026 - 31.12.2026'},
                series:[{name:'Ausgewählter Abrechnungszeitraum',visible:true,options:{},
                  points:points.map(p=>({...p,options:{}}))}]}]}
            }""",
                points,
            )
            self.assertEqual(
                await portal.selected_rows(page.main_frame, 2026, True), expected
            )
            await browser.close()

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
            with patch("app.portal.fetch", return_value=correct) as client:
                app.repair_on_start()
                await app.job
                client.assert_awaited_once_with(app.db.get("login"), "history")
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
