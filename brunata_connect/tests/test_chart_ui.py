"""Offline browser checks for the chart component with the shipped styles."""

import os
import unittest
from pathlib import Path

from playwright.sync_api import sync_playwright

STATIC = Path(__file__).resolve().parents[1] / "app" / "static"
STATUS = {
    "target": "2026-04",
    "data": {
        "year": 2026,
        "last_month_period": "2026-02",
        "monthly_kwh": {"2025-01": 800, "2025-02": 0, "2026-01": 400, "2026-02": 0},
    },
    "forecast_kwh": {"2026-02": 9999, "2026-04": 200.5},
}


class ChartTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        engine = sync_playwright().start()
        cls.addClassCleanup(engine.stop)
        cls.browser = engine.chromium.launch(executable_path=os.getenv("CHROMIUM"))
        cls.addClassCleanup(cls.browser.close)

    def setUp(self):
        page = self.browser.new_page(has_touch=True, offline=True)
        self.addCleanup(page.close)
        self.page = page
        page.set_default_timeout(2000)
        page.set_content('<html lang="de"><main class="wrap"><section id="chart"></section></main></html>')
        page.add_style_tag(path=STATIC / "style.css")
        if (STATIC / "chart.js").is_file():
            page.add_script_tag(path=STATIC / "chart.js")
        self.assertEqual(page.evaluate("typeof window.renderConsumptionChart"), "function")
        page.add_style_tag(path=STATIC / "chart.css")
        self.render(STATUS)
        self.months = page.locator("#bars button")
        self.tip = page.get_by_role("tooltip")

    def render(self, status):
        self.page.evaluate("s => renderConsumptionChart(document.querySelector('#chart'), s)", status)

    def test_linear_scale_includes_prior_and_ignores_superseded_forecast(self):
        self.assertEqual(self.months.count(), 12)
        self.assertIn("Januar", self.months.first.get_attribute("aria-label"))
        self.assertIn("Dezember", self.months.last.get_attribute("aria-label"))
        prior = self.months.first.locator(".prior").bounding_box()
        current = self.months.first.locator(".actual:not(.prior)").bounding_box()
        self.assertGreater(prior["height"], 100)
        self.assertAlmostEqual(current["height"] * 2, prior["height"], delta=1)
        self.assertAlmostEqual(current["y"] + current["height"], prior["y"] + prior["height"])
        self.assertEqual(self.months.nth(1).locator(".actual:not(.prior)").bounding_box()["height"], 0)
        self.assertIn("kWh", self.page.locator("#chart").inner_text())

    def test_table_exposes_states_and_zero_in_both_series(self):
        self.page.locator("#chart summary").click()
        rows = self.page.locator("#chart tbody tr")
        self.assertEqual(rows.count(), 12)
        self.assertEqual(rows.nth(1).inner_text().count("0 kWh"), 2)
        self.assertIn("Fehlt", rows.nth(2).inner_text())
        self.assertIn("200,5 kWh", rows.nth(3).inner_text())
        self.assertIn("Prognose", rows.nth(3).inner_text())
        self.assertIn("Offen", rows.nth(4).inner_text())

    def test_hover_focus_escape_and_touch(self):
        self.months.first.hover()
        self.assertIn("800 kWh", self.tip.inner_text())
        self.assertIn("400 kWh", self.tip.inner_text())
        self.page.keyboard.press("Escape")
        self.assertFalse(self.tip.is_visible())
        self.months.nth(2).focus()
        self.assertIn("März", self.tip.inner_text())
        self.page.keyboard.press("ArrowRight")
        self.assertIn("Prognose", self.tip.inner_text())
        self.months.last.tap()
        self.assertIn("Dezember", self.tip.inner_text())

    def test_year_swap_and_focus_survive_poll(self):
        year = self.page.locator("#chartyear")
        year.select_option("2025")
        self.months.first.focus()
        self.render({**STATUS, "busy": True})
        self.assertEqual(year.input_value(), "2025")
        self.assertTrue(self.months.first.evaluate("el => el === document.activeElement"))
        self.assertIn("800 kWh", self.tip.inner_text())
        self.assertIn("2026", self.tip.inner_text())
        self.assertEqual(self.months.locator(".prior").count(), 12)

    def test_touch_controls_and_long_values_fit_without_scroll(self):
        self.render({**STATUS, "forecast_kwh": {"2026-12": 123456789.123}})
        self.page.locator("#chart summary").click()
        for width in (320, 360, 390, 430, 768, 1024, 1440, 1920):
            with self.subTest(width=width):
                self.page.set_viewport_size({"width": width, "height": 800})
                self.months.last.tap()
                self.assertIn("123.456.789,123", self.tip.inner_text())
                if self.months.first.bounding_box()["width"] < 44:
                    previous = self.page.get_by_role("button", name="Vorheriger Monat")
                    self.assertGreaterEqual(previous.bounding_box()["width"], 44)
                    self.assertGreaterEqual(previous.bounding_box()["height"], 44)
                    previous.tap()
                    self.assertIn("November", self.tip.inner_text())
                self.assertLessEqual(self.page.evaluate("document.body.scrollWidth"), width)

    def test_plot_labels_at_both_edges_remain_visible(self):
        self.page.set_viewport_size({"width": 320, "height": 800})
        plot = self.page.locator(".chart-plot").bounding_box()
        labels = self.page.locator(".unit, .month-label").evaluate_all("""labels => labels.map(el => {
            const range = document.createRange()
            range.selectNodeContents(el)
            const {left, right} = range.getBoundingClientRect()
            return [left, right]
        })""")
        self.assertEqual(len(labels), 13)
        for left, right in labels:
            self.assertGreaterEqual(left, plot["x"])
            self.assertLessEqual(right, plot["x"] + plot["width"])

    def test_mobile_table_disclosure_does_not_push_following_content_down(self):
        self.page.set_viewport_size({"width": 320, "height": 800})
        chart = self.page.locator("#chart").bounding_box()
        disclosure = self.page.locator("#chart summary").bounding_box()
        self.assertLessEqual(chart["y"] + chart["height"] - disclosure["y"] - disclosure["height"], 24)

    def test_zero_forecast_keeps_a_visible_marker_and_state(self):
        self.render({**STATUS, "forecast_kwh": {"2026-04": 0}})
        self.months.nth(3).focus()
        self.assertIn("0 kWh", self.tip.inner_text())
        self.assertIn("Prognose", self.tip.inner_text())
        marker = self.months.nth(3).locator(".forecast")
        actual = self.months.nth(1).locator(".actual:not(.prior)")
        border = "el => getComputedStyle(el, '::after').borderStyle"
        self.assertNotEqual(marker.evaluate(border), actual.evaluate(border))

    def test_mobile_month_targets_fit_and_have_matching_names(self):
        for width in (320, 360, 390, 430):
            self.page.set_viewport_size({"width": width, "height": 800})
            for button in self.months.all():
                with self.subTest(width=width, month=button.inner_text()):
                    box = button.bounding_box()
                    self.assertGreaterEqual(box["width"], 24)
                    self.assertGreaterEqual(box["height"], 44)
                    self.assertTrue(button.evaluate("el => el.scrollWidth <= el.clientWidth + 1"))
                    self.assertIn(button.inner_text(), button.get_attribute("aria-label").split())
            self.months.nth(3).locator(".pair").tap()
            self.assertIn("April", self.tip.inner_text())

    def test_mobile_table_keeps_seven_digit_reading_together(self):
        self.page.set_viewport_size({"width": 320, "height": 800})
        self.render({**STATUS, "forecast_kwh": {"2026-04": 9999999.999}})
        self.page.locator("#chart summary").click()
        reading = self.page.locator("#chart td").filter(has_text="9.999.999,999")
        lines = reading.evaluate("""cell => {
            const range = document.createRange()
            range.setStart(cell.firstChild, 0)
            range.setEnd(cell.firstChild, 13)
            return range.getClientRects().length
        }""")
        self.assertEqual(lines, 1)

    def test_enlarged_table_keeps_headers_and_month_names_intact(self):
        self.page.set_viewport_size({"width": 320, "height": 800})
        session = self.page.context.new_cdp_session(self.page)
        session.send("Page.setFontSizes", {"fontSizes": {"standard": 32}})
        self.page.locator("#chart summary").click()
        headers = self.page.get_by_role("table").locator("th")
        self.assertEqual(headers.count(), 15)
        for header in headers.all():
            with self.subTest(header=header.inner_text()):
                self.assertTrue(header.evaluate("""cell => {
                    const range = document.createRange()
                    range.selectNodeContents(cell)
                    return range.getClientRects().length === 1 && cell.scrollWidth <= cell.clientWidth
                }"""))
        self.assertLessEqual(self.page.evaluate("document.body.scrollWidth"), 320)

    def test_fractional_reading_is_not_presented_as_zero(self):
        self.render({
            "target": "2026-01",
            "data": {"monthly_kwh": {"2026-01": 0.0004}, "last_month_period": "2026-01"},
        })
        self.months.first.focus()
        self.assertIn("0,0004 kWh", self.tip.inner_text())
        self.assertEqual(len(set(self.page.locator(".tick").all_text_contents())), 5)

    def test_escape_in_another_input_keeps_month_details(self):
        self.page.evaluate("document.body.append(document.createElement('input'))")
        self.months.first.click()
        self.page.locator("input").focus()
        self.page.keyboard.press("Escape")
        self.assertTrue(self.tip.is_visible())
        self.assertIn("Januar", self.tip.inner_text())

    def test_navigation_selection_survives_poll_without_month_focus(self):
        self.page.set_viewport_size({"width": 320, "height": 800})
        self.assertIn("Februar", self.tip.inner_text())
        self.page.get_by_role("button", name="Nächster Monat").tap()
        self.assertIn("März", self.tip.inner_text())
        self.assertEqual(self.page.locator("#bars :focus").count(), 0)
        self.render({**STATUS, "busy": True})
        self.assertIn("März", self.tip.inner_text())

    def test_compact_month_keypad_is_separate_from_highlighted_columns(self):
        page = self.page
        label = page.get_by_text("Monat wählen", exact=True)
        self.assertFalse(label.is_visible())
        page.set_viewport_size({"width": 320, "height": 640})
        session = page.context.new_cdp_session(page)
        for size in (16, 32):
            session.send("Page.setFontSizes", {"fontSizes": {"standard": size}})
            self.assertTrue(label.is_visible())
            self.months.first.tap()
            pair = self.months.first.locator(".pair")
            self.assertGreaterEqual(label.bounding_box()["y"], pair.bounding_box()["y"] + pair.bounding_box()["height"])
            self.assertNotEqual(pair.evaluate("el => getComputedStyle(el).outlineStyle"), "none")
            self.months.last.tap()
            self.assertEqual(pair.evaluate("el => getComputedStyle(el).outlineStyle"), "none")

    def test_double_standard_font_keeps_labels_inside_touch_targets(self):
        session = self.page.context.new_cdp_session(self.page)
        session.send("Page.setFontSizes", {"fontSizes": {"standard": 32}})
        for width in (320, 390, 430, 600, 768, 900):
            self.page.set_viewport_size({"width": width, "height": 800})
            with self.subTest(width=width):
                self.assertEqual(self.page.evaluate("getComputedStyle(document.documentElement).fontSize"), "32px")
                self.assertTrue(self.months.evaluate_all("""buttons => buttons.every(b =>
                    b.clientWidth >= 44 && b.clientHeight >= 44 && b.scrollWidth <= b.clientWidth + 1
                )"""))
                self.assertLessEqual(self.page.evaluate("document.body.scrollWidth"), width)
                self.months.first.locator(".pair").tap()
                self.assertIn("Januar", self.tip.inner_text())
                self.months.last.tap()
                self.assertIn("Dezember", self.tip.inner_text())

    def test_forced_colors_keeps_series_and_markers(self):
        self.page.emulate_media(color_scheme="light")
        self.page.emulate_media(forced_colors="active")
        self.page.wait_for_function("matchMedia('(forced-colors: active)').matches")
        for selector in (".sample.actual", ".column.actual", ".sample.open", ".column.open"):
            with self.subTest(selector=selector):
                pseudo = "::after" if ".open" in selector else ""
                color = self.page.locator(selector).first.evaluate(
                    "(node,pseudo) => getComputedStyle(node,pseudo).backgroundColor", pseudo
                )
                self.assertNotIn(color, ("rgb(255, 255, 255)", "rgba(0, 0, 0, 0)"))
        for selector in (".sample.forecast", ".column.forecast", ".sample.missing", ".column.missing"):
            with self.subTest(selector=selector):
                pseudo = "::after" if ".missing" in selector else ""
                pattern = self.page.locator(selector).first.evaluate(
                    "(node,pseudo) => getComputedStyle(node,pseudo).backgroundImage", pseudo
                )
                self.assertNotEqual(pattern, "none")

    def test_keyboard_month_returns_after_pointer_preview(self):
        self.page.locator("#chartyear").select_option("2025")
        self.months.first.focus()
        self.months.nth(3).hover()
        self.assertIn("April", self.tip.inner_text())
        self.page.mouse.move(1, 1)
        self.assertIn("Januar", self.tip.inner_text())

    def test_tab_enters_selected_month_and_leaves_plot_in_one_step(self):
        self.page.locator("#chartyear").focus()
        self.page.keyboard.press("Tab")
        self.assertTrue(self.page.locator("#comparisonyear").evaluate("e => e === document.activeElement"))
        for key, index in (("Tab", 1), ("Home", 0), ("ArrowRight", 1), ("End", 11), ("ArrowLeft", 10)):
            self.page.keyboard.press(key)
            self.assertTrue(self.months.nth(index).evaluate("b => document.activeElement === b"), key)
        self.page.keyboard.press("Tab")
        self.assertEqual(self.page.locator("#bars :focus").count(), 0)
        self.page.keyboard.press("Shift+Tab")
        self.assertTrue(self.months.nth(10).evaluate("b => document.activeElement === b"))

    def test_large_heading_wraps_at_word_boundary(self):
        self.page.set_viewport_size({"width": 320, "height": 800})
        session = self.page.context.new_cdp_session(self.page)
        session.send("Page.setFontSizes", {"fontSizes": {"standard": 32}})
        self.assertTrue(self.page.locator("#chart h2").evaluate("""heading => {
            const range = document.createRange()
            range.selectNodeContents(heading)
            return Array.from(range.getClientRects()).every(r => r.width > 40)
        }"""))

    def test_intermediate_width_keeps_large_month_buttons(self):
        for width in (320, 360, 390, 430, 540, 580, 640):
            with self.subTest(width=width):
                self.page.set_viewport_size({"width": width, "height": 800})
                self.assertGreaterEqual(self.months.first.bounding_box()["width"], 44)

    def test_forced_colors_prior_forecast_uses_system_ink(self):
        self.render({**STATUS, "forecast_kwh": {"2025-03": 120, "2025-04": 0}})
        for scheme in ("light", "dark"):
            self.page.evaluate("s => document.documentElement.dataset.scheme = s", scheme)
            self.page.emulate_media(color_scheme=scheme, forced_colors="active")
            self.page.wait_for_function("matchMedia('(forced-colors: active)').matches")
            ink = self.page.evaluate("getComputedStyle(document.body).color")
            with self.subTest(scheme=scheme, mark="forecast"):
                bar = self.months.nth(2).locator(".forecast.prior")
                self.assertIn(ink, bar.evaluate("el => getComputedStyle(el).backgroundImage"))
            with self.subTest(scheme=scheme, mark="zero"):
                zero = self.months.nth(3).locator(".forecast.prior.zero")
                marker = zero.evaluate("""el => {
                    const style = getComputedStyle(el, '::after')
                    return [style.borderStyle, style.borderTopColor]
                }""")
                self.assertEqual(marker, ["dashed", ink])
