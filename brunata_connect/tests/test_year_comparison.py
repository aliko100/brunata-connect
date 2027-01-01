"""Offline checks for arbitrary year pairs in a narrow dashboard card."""

import os
import unittest
from pathlib import Path

from playwright.sync_api import sync_playwright

STATIC = Path(__file__).resolve().parents[1] / "app" / "static"
ACTUAL = {
    "2022-01": 50,
    "2022-02": 40,
    "2022-04": 100,
    "2022-05": 10,
    "2025-01": 1,
    "2026-01": 100,
    "2026-02": 0,
    "2026-03": 700,
    "2026-05": 20,
}


class YearComparison(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        engine = sync_playwright().start()
        cls.addClassCleanup(engine.stop)
        cls.browser = engine.chromium.launch(executable_path=os.getenv("CHROMIUM"))
        cls.addClassCleanup(cls.browser.close)

    def setUp(self):
        page = self.page = self.browser.new_page(has_touch=True, offline=True)
        self.addCleanup(page.close)
        page.set_default_timeout(1200)
        page.set_content('<html lang="de"><main style="width: 288px"></main></html>')
        page.add_style_tag(path=STATIC / "style.css")
        page.add_script_tag(path=STATIC / "chart.js")
        page.evaluate(
            """styles => {
            const root = document.querySelector("main").attachShadow({mode:"open"})
            root.innerHTML = '<style>' + styles + '</style><section id="chart"></section>'
        }""",
            (STATIC / "style.css").read_text() + (STATIC / "chart.css").read_text(),
        )
        self.year = page.locator("#chartyear")
        self.base = page.locator("#comparisonyear")
        self.months = page.locator("#bars button")
        self.tip = page.get_by_role("tooltip")
        self.report = page.locator(".chart-comparison")
        self.render(ACTUAL)

    def render(self, actual, forecast=None):
        self.page.evaluate(
            """s => renderConsumptionChart(
            document.querySelector('main').shadowRoot.querySelector('#chart'), s)""",
            {
                "data": {"monthly_kwh": actual},
                "target": "2027-01",
                "forecast_kwh": forecast or {},
            },
        )

    def test_latest_measured_pair_skips_missing_year_and_forecast_only_year(self):
        self.assertEqual(self.year.input_value(), "2026")
        self.assertEqual(self.base.input_value(), "2025")
        self.render({"2026-02": 0, "2022-02": 20}, {"2027-02": 10})
        self.assertEqual(
            self.year.locator("option").all_text_contents(), ["2026", "2022"]
        )
        self.assertEqual(self.base.input_value(), "2022")
        self.assertIn("100 %", self.report.inner_text())

    def test_both_totals_exclude_unmatched_months_but_keep_zero(self):
        self.render(ACTUAL, {"2022-03": 999, "2026-04": 800})
        self.base.select_option("2022")
        report = self.report.inner_text()
        for value in (
            "Jan–Feb, Mai",
            "3 von 12",
            "120 kWh",
            "100 kWh",
            "+20 % gegenüber 2022",
        ):
            self.assertIn(value, report)
        self.months.nth(2).tap()
        self.assertIn("2022 · 999 kWh (Prognose)", self.tip.inner_text())
        self.assertIn("2022", self.months.first.get_attribute("aria-label"))
        self.page.locator("#chart summary").click()
        self.assertEqual(
            self.page.locator("thead th").all_text_contents(), ["Monat", "2026", "2022"]
        )
        self.assertEqual(
            self.page.locator("tbody tr").first.locator("td").all_text_contents(),
            ["100 kWh", "50 kWh"],
        )
        self.assertTrue(
            self.page.locator("#chart").evaluate("e => e.scrollWidth <= e.clientWidth")
        )

    def test_zero_base_and_disjoint_years_do_not_invent_a_percentage(self):
        self.render({"2026-04": 42, "2022-04": 0})
        self.assertIn("0 kWh", self.report.inner_text())
        self.assertNotIn("%", self.report.inner_text())
        self.render({"2026-04": 42, "2022-01": 1})
        self.assertIn("Keine gemeinsamen", self.report.inner_text())
        self.assertNotIn("kWh", self.report.inner_text())

    def test_one_year_has_no_phantom_series_or_year(self):
        self.render({"2026-04": 0}, {"2026-05": 17})
        self.assertEqual(
            self.page.locator("thead th").all_text_contents(), ["Monat", "2026"]
        )
        self.assertFalse(self.base.is_visible())
        self.assertEqual(self.page.locator("#bars .prior").count(), 0)
        self.assertNotIn("2025", self.tip.inner_text())
        self.assertNotIn("2025", self.months.first.get_attribute("aria-label"))

    def test_empty_to_data_and_swapping_from_base(self):
        self.render({}, {"2025-01": 300})
        self.assertIn("Noch keine Messwerte", self.page.locator("#chart").inner_text())
        self.render(ACTUAL)
        self.base.select_option("2026")
        self.assertEqual(
            (self.year.input_value(), self.base.input_value()), ("2025", "2026")
        )
        self.assertIn("-99 % gegenüber 2026", self.report.inner_text())
        self.assertIn("2025 · 1 kWh", self.tip.inner_text())

    def test_swap_and_changed_data_preserve_choice_focus_and_preview(self):
        self.base.select_option("2022")
        self.year.select_option("2022")
        self.assertEqual(self.base.input_value(), "2026")
        self.months.first.focus()
        self.months.nth(1).hover()
        self.render({**ACTUAL, "2027-01": 1, "2022-02": 80})
        self.assertEqual(
            (self.year.input_value(), self.base.input_value()), ("2022", "2026")
        )
        self.assertTrue(
            self.months.first.evaluate("e => e.getRootNode().activeElement === e")
        )
        self.assertIn("2022 · 80 kWh", self.tip.inner_text())
        self.page.mouse.move(1, 1)
        self.assertIn("Januar", self.tip.inner_text())
