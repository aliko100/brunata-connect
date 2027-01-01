"""Exercise the shipped module as a Home Assistant card in a real browser."""

import os
import subprocess
import sys
import unittest
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[2]
MODULE = ROOT / "custom_components/brunata_connect/www/brunata-connect-card.js"
TYPE = "brunata-connect-card"
SAMPLE = {
    "entity_id": "sensor.umbenannt",
    "data": {
        "last_month_period": "2026-02",
        "last_month": 0,
        "year_to_date": 125,
        "change_percent": 25,
        "forecast_year": 650,
        "sync_at": "2026-03-16T08:00:00+01:00",
        "monthly_kwh": {
            "2023-02": 44,
            "2025-01": 95,
            "2025-02": 5,
            "2026-01": 125,
            "2026-02": 0,
        },
    },
    "forecast_kwh": {"2026-03": 20},
    "target": "2026-02",
    "sync_state": "ok",
    "cost_month_eur": "4.25",
    "cost_ytd_eur": "24.13",
}

FIXTURE = """sample => {
    window.sample = sample
    window.calls = []
    window.card = document.createElement('brunata-connect-card')
    window.hass = {
      user:{id:'viewer'}, connected:true, connection:{},
      states:{'sensor.umbenannt':{state:'0'}},themes:{darkMode:false},
      callWS: async message => {calls.push(message);return window.sample}
    }
    card.setConfig({type:'custom:brunata-connect-card'})
    card.hass = hass
    document.body.append(card)
}"""


class Lovelace(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pw = sync_playwright().start()
        cls.browser = cls.pw.chromium.launch(executable_path=os.getenv("CHROMIUM"))

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.pw.stop()

    def setUp(self):
        self.page = p = self.browser.new_page(
            viewport={"width": 390, "height": 850}, has_touch=True
        )
        self.addCleanup(p.close)
        p.set_default_timeout(3000)
        p.set_content(
            '<!doctype html><html lang="de"><head><title>Heizung</title></head><body></body></html>'
        )
        p.add_script_tag(path=MODULE, type="module")
        p.wait_for_function("() => !!customElements.get('brunata-connect-card')")
        p.evaluate(FIXTURE, SAMPLE)
        self.card = p.locator(TYPE).locator("ha-card")

    def test_module_matches_sources_and_supports_visual_editor(self):
        subprocess.run(
            [sys.executable, str(ROOT / "dashboard/build.py"), "--check"], check=True
        )
        self.assertEqual(
            self.page.evaluate(
                "customCards.filter(item=>item.type===card.localName).length"
            ),
            1,
        )
        self.assertTrue(
            self.page.evaluate("!!card.constructor.getConfigForm().schema.length")
        )
        self.assertTrue(self.page.evaluate("!!card.constructor.getStubConfig()"))
        self.page.evaluate(
            "card.setConfig({title:'<em>Heizung</em>',show_chart:false,show_costs:false})"
        )
        expect(self.card.locator("#chart")).to_be_hidden()
        self.assertIn("<em>Heizung</em>", self.card.inner_text())
        self.assertNotIn("€", self.card.inner_text())
        self.assertEqual(self.card.locator("em").count(), 0)

    def test_large_text_keeps_card_titles_and_month_targets_legible(self):
        page = self.page
        page.set_viewport_size({"width": 320, "height": 640})
        session = page.context.new_cdp_session(page)
        session.send("Page.setFontSizes", {"fontSizes": {"standard": 32}})
        for heading in self.card.locator("#title, #chart h2").all():
            with self.subTest(heading=heading.inner_text()):
                self.assertGreaterEqual(
                    heading.evaluate("el => parseFloat(getComputedStyle(el).fontSize)"),
                    32,
                )
                self.assertTrue(
                    heading.evaluate("""el => {
                    const range = document.createRange()
                    range.selectNodeContents(el)
                    // Chrome can report a hyphen separately from the rest of its line.
                    const lines = new Map()
                    for (const {top, width} of range.getClientRects())
                        lines.set(top, (lines.get(top) || 0) + width)
                    return lines.size > 0 && [...lines.values()].every(width => width > 40)
                }""")
                )
        buttons = self.card.locator("#bars button")
        self.assertTrue(
            buttons.evaluate_all("""buttons => buttons.every(button => {
            const range = document.createRange()
            range.selectNodeContents(button.querySelector(".month-label"))
            return button.clientWidth >= range.getBoundingClientRect().width + 8
        })""")
        )
        buttons.last.tap()
        self.assertIn("Dezember", self.card.get_by_role("tooltip").inner_text())
        self.assertLessEqual(page.evaluate("document.body.scrollWidth"), 320)

    def test_wide_headings_wrap_at_compound_boundaries_without_dictionary(self):
        page = self.page
        page.set_viewport_size({"width": 320, "height": 640})
        page.context.new_cdp_session(page).send(
            "Page.setFontSizes", {"fontSizes": {"standard": 32}}
        )
        page.evaluate("""() => {
            card.style.setProperty('--ha-font-family-heading', 'monospace')
            for (const el of card.shadowRoot.querySelectorAll('#title, #chart h2')) {
                el.style.hyphens = 'manual'
                el.style.letterSpacing = '.05em'
            }
        }""")
        for selector, expected in (
            ("#title", ["Heiz", "verbrauch"]),
            ("#chart h2", ["Monats", "vergleich"]),
        ):
            with self.subTest(selector=selector):
                lines = self.card.locator(selector).evaluate("""el => {
                    const lines = new Map()
                    const range = document.createRange()
                    const text = el.firstChild
                    for (let i = 0; i < text.length; i++) {
                        if (text.data[i] === '\u00ad') continue
                        range.setStart(text, i)
                        range.setEnd(text, i + 1)
                        // A preceding soft hyphen may also appear in this range.
                        const {top} = [...range.getClientRects()].at(-1)
                        lines.set(top, (lines.get(top) || '') + text.data[i])
                    }
                    return [...lines.values()]
                }""")
                self.assertEqual(lines, expected)

    def test_amounts_have_a_semantic_period_even_with_costs(self):
        periods = self.card.locator("dl > div")
        self.assertEqual(periods.count(), 2)
        for group in periods.all():
            self.assertEqual(group.locator(":scope > :not(dt,dd)").count(), 0)
            self.assertIn("€", group.locator("dd").inner_text())

    def test_interactive_report_keeps_year_and_keyboard_selection(self):
        p = self.page
        self.assertIn("Februar 2026", self.card.inner_text())
        self.assertIn("4,25", self.card.inner_text())
        self.assertIn("24,13", self.card.inner_text())
        self.assertIn("0 kWh", self.card.inner_text())
        self.card.locator("#comparisonyear").select_option("2023")
        bar = self.card.locator("#bars button").nth(1)
        bar.tap()
        p.keyboard.press("ArrowRight")
        self.assertIn("März", self.card.get_by_role("tooltip").inner_text())
        p.evaluate(
            "for (let i=0;i<100;i++) card.hass={...hass,states:{...hass.states}}"
        )
        self.assertEqual(p.evaluate("calls"), [{"type": "brunata_connect/dashboard"}])
        self.assertEqual(self.card.locator("#comparisonyear").input_value(), "2023")
        self.assertIn("Prognose", self.card.get_by_role("tooltip").inner_text())

    def test_empty_update_removes_old_amounts_and_live_chart(self):
        p = self.page
        self.assertIn("24,13", self.card.text_content())
        p.evaluate("""() => {
            window.sample = {...sample,data:{monthly_kwh:{}},sync_state:'repair'}
            card.hass = {...hass,states:{'sensor.umbenannt':{state:'unknown'}}}
        }""")
        expect(self.card).to_contain_text("Importiere")
        self.assertNotIn("24,13", self.card.text_content())
        self.assertEqual(self.card.locator("#bars button").count(), 0)
        p.evaluate("sample => {window.sample = sample; card.hass = hass}", SAMPLE)
        expect(self.card.locator("#bars button").first).to_be_visible()

    def test_disconnecting_during_hover_releases_its_escape_handler(self):
        self.card.locator("#bars button").first.hover()
        self.page.evaluate("""() => {
          window.tip = card.shadowRoot.querySelector('[role=tooltip]')
          card.remove()
          document.body.dispatchEvent(new KeyboardEvent('keydown', {key:'Escape', bubbles:true}))
        }""")
        self.assertFalse(self.page.evaluate("tip.hidden"))

    def test_loss_of_sensor_or_session_removes_private_report(self):
        p = self.page
        expect(self.card.locator("#chart")).to_be_visible()
        p.evaluate(
            "card.hass={...hass, states:{}, callWS:async()=>{throw {code:'unauthorized'}}}"
        )
        expect(self.card).to_contain_text("Leserecht")
        self.assertNotIn("24,13", self.card.text_content())
        self.assertEqual(self.card.locator("#bars button").count(), 0)
        p.evaluate("card.hass = {...hass,user:{id:'other'}}")
        expect(self.card.locator("#chart")).to_be_visible()
        p.evaluate("card.hass = {...hass,connected:false}")
        self.assertNotIn("24,13", self.card.text_content())
        expect(self.card).to_contain_text("Verbindung")

    def test_late_answer_cannot_repopulate_another_users_card(self):
        p = self.page
        p.evaluate("""() => {
            card.hass={...hass,user:{id:'a'},callWS:()=>new Promise(resolve=>window.complete=resolve)}
            card.hass={...hass,user:{id:'b'},callWS:async()=>{throw {code:'unauthorized'}}}
        }""")
        expect(self.card).to_contain_text("Leserecht")
        p.evaluate("complete(sample)")
        self.assertNotIn("24,13", self.card.text_content())
        expect(self.card).to_contain_text("Leserecht")

    def test_empty_and_login_error_have_recovery_copy(self):
        p = self.page
        p.evaluate("""card.hass={...hass,user:{id:'empty'},callWS:async()=>({
          ...sample,data:{monthly_kwh:{}},sync_state:'setup'})}""")
        expect(self.card).to_contain_text("einrichten")
        expect(self.card.locator("#chart")).to_be_hidden()
        p.evaluate(
            "card.hass={...hass,user:{id:'login'},callWS:async()=>({...sample,sync_state:'login'})}"
        )
        expect(self.card).to_contain_text("Anmeldung")
        expect(self.card).to_contain_text("Februar 2026")

    def test_paid_totals_and_balance_reflect_real_payments_and_visibility(self):
        def show(**changes):
            summary = {
                "start": "2026-01",
                "end": "2026-02",
                "paid_eur": "20.00",
                "balance_eur": "4.13",
                "payment_gaps": 0,
                "price_gaps": 0,
                "reading_gaps": 0,
                **changes,
            }
            self.page.evaluate(
                """billing=>{
              window.sample = {...sample,billing}
              card.hass={...hass,states:{'sensor.umbenannt':{state:'0'}}}
            }""",
                summary,
            )

        summary = self.card.locator("#billingSummary")
        show()
        expect(summary).to_contain_text("Jan.–Feb 2026")
        expect(summary).to_contain_text("Gezahlt 20,00")
        expect(summary).to_contain_text("Nachzahlung ca. 4,13")
        show(paid_eur="25.00", balance_eur="-0.87")
        expect(summary).to_contain_text("Guthaben ca. 0,87")
        show(paid_eur="24.13", balance_eur="0.00")
        expect(summary).to_contain_text("Ausgeglichen")
        show(paid_eur=None, balance_eur=None, payment_gaps=1)
        expect(summary).to_contain_text("Abschlag fehlt")
        self.assertNotIn("Gezahlt", summary.inner_text())
        self.assertNotIn("Ausgeglichen", summary.inner_text())
        show(paid_eur="0.00", balance_eur=None, price_gaps=2)
        expect(summary).to_contain_text("Gezahlt 0,00")
        expect(summary).to_contain_text("Tarif fehlt")
        self.page.evaluate("card.setConfig({show_costs:false})")
        expect(summary).to_be_hidden()
        self.assertNotIn("€", self.card.text_content())
        self.page.evaluate("card.setConfig({show_costs:true})")
        expect(summary).to_be_visible()
        self.page.evaluate("card.hass={...hass,connected:false}")
        self.assertNotIn("€", self.card.text_content())

    def test_old_app_has_no_empty_payments_section(self):
        expect(self.card.locator("#billingSummary")).to_be_hidden()
        self.assertIn("24,13", self.card.inner_text())
