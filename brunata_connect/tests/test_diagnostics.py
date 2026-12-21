import io
import os
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

from playwright.async_api import async_playwright

from app import diagnostics, portal
from app.server import Connect


class Diagnostics(unittest.IsolatedAsyncioTestCase):
    async def test_stdout(self):
        app = Connect(":memory:")
        self.addCleanup(app.db.conn.close)
        old_handlers = diagnostics.log.handlers[:]
        old_level = diagnostics.log.level
        self.addCleanup(setattr, diagnostics.log, "handlers", old_handlers)
        self.addCleanup(diagnostics.log.setLevel, old_level)
        out = io.StringIO()
        login = {"email": "demo@example.org", "password": "dummy-secret"}
        with redirect_stdout(out):
            diagnostics.configure()
            with patch(
                "app.portal.fetch", side_effect=RuntimeError("cookie=private-text")
            ):
                await app.sync("test", login)
            with patch(
                "app.portal.fetch",
                return_value=portal.Readings({("2024-01", False): 12345.678}, "HTTP"),
            ):
                await app.sync("manual", login)
            with patch("app.portal.fetch", side_effect=portal.FormatError("missing")):
                await app.sync("history", login)
        output = out.getvalue()
        self.assertIn("Typ=RuntimeError", output)
        self.assertIn("SQLite aktualisiert", output)
        self.assertIn("Quelle=HTTP", output)
        self.assertIn("weder Highcharts noch SVG", output)
        self.assertRegex(output, r"\[BRUNATA [a-f0-9]{6}\]")
        for secret in (*login.values(), "private-text", "cookie", "12345.678"):
            self.assertNotIn(secret, output)

    async def test_rendered_svg_only(self):
        async with async_playwright() as pw:
            browser = await pw.chromium.launch(executable_path=os.getenv("CHROMIUM"))
            page = await browser.new_page()
            await page.set_content("""<select id="StartHp"><option>01.01.2026 - 31.12.2026</option></select>
            <svg class="highcharts-root">
            <text class="highcharts-title">Monatsvergleich Heizung</text>
            <text class="highcharts-subtitle">Ausgewählter Abrechnungszeitraum: 01.01.2026 - 31.12.2026</text>
            <text class="highcharts-axis-title">Verbrauch in kWh</text>
            <g class="highcharts-legend-item highcharts-series-0"><text>Vorheriger Abrechnungszeitraum</text></g>
            <g class="highcharts-legend-item highcharts-series-1"><text>Ausgewählter Abrechnungszeitraum</text></g>
            <g class="highcharts-xaxis-labels"><text>Jan</text><text>Mrz</text><text>Dez</text></g>
            <g class="highcharts-data-labels highcharts-series-0"><text>999</text></g>
            <g class="highcharts-data-labels highcharts-series-1">
            <text>0,000&#8203;0,000</text><text>2,500&#8203;2,500</text><text>5,000 *&#8203;5,000 *</text>
            </g></svg>""")
            self.assertTrue(await page.evaluate(portal.READY))
            self.assertEqual(
                await portal.read_chart(page.main_frame, True),
                {("2026-01", False): 0, ("2026-03", False): 2.5, ("2026-12", True): 5},
            )
            await browser.close()

    def test_bad_labels(self):
        chart = {
            "period": "01.01.2024 - 31.12.2024",
            "months": ["Dez"],
            "unit": "Verbrauch in kWh",
            "values": ["3,500"],
        }
        self.assertEqual(portal.parse_svg([chart], 2024), {("2024-12", False): 3.5})
        for change in (
            {"months": ["Nov", "Dez"]},
            {"values": ["1\u200b2"]},
            {"unit": "kWh/m²"},
            {"period": "2025"},
        ):
            with self.assertRaises(portal.FormatError):
                portal.parse_svg([chart | change], 2024)
