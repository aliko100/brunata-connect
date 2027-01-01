"""Browser checks against local SQLite and Ingress with synthetic readings."""

import asyncio
import os
from datetime import UTC, date, datetime
from unittest.mock import patch

from aiohttp.test_utils import AioHTTPTestCase
from playwright.async_api import async_playwright, expect

from app.model import DEFAULT
from app.server import Connect, create


class Dashboard(AioHTTPTestCase):
    async def get_application(self):
        self.service = Connect(":memory:")
        self.db = self.service.db
        with patch("app.server.Connect", return_value=self.service):
            return create(":memory:", "127.0.0.1", False)

    async def asyncSetUp(self):
        await super().asyncSetUp()
        self.enterContext(patch("app.server.Connect.today", return_value=date(2026, 4, 5)))
        self.enterContext(patch.dict(os.environ, SUPERVISOR_TOKEN=""))
        self.fetch = self.enterContext(patch("app.portal.fetch", return_value={("2026-03", False): 0}))
        pw = await self.enterAsyncContext(async_playwright())
        browser = await pw.chromium.launch(executable_path=os.getenv("CHROMIUM"))
        self.addAsyncCleanup(browser.close)
        self.page = await browser.new_page(viewport={"width": 360, "height": 720})
        self.page.set_default_timeout(2500)
        self.url = str(self.client.make_url("/"))

    async def data(self):
        self.db.put(login={"email": "demo@example.org", "password": "fake"})
        self.db.save(
            {("2026-01", False): 150, ("2026-02", False): 0,
             ("2025-01", False): 100, ("2025-02", False): 100},
            "2026-04-04T10:00:00+00:00", "history"
        )
        await self.page.goto(self.url)

    async def test_setup_starts_at_login(self):
        await self.page.goto(self.url)
        await expect(self.page.locator("#email")).to_be_in_viewport(timeout=1500)
        self.assertFalse(await self.page.is_visible("#bars"))
        await expect(self.page.locator("#tariff")).to_be_hidden(timeout=500)
        await expect(self.page.locator("#schedule")).to_be_hidden()
        await expect(self.page.locator("#test")).to_be_hidden()
        await expect(self.page.locator("#devicePanel")).to_be_hidden()

    async def test_missing_target_keeps_last_measured_zero(self):
        await self.data()
        await expect(self.page.locator("#month")).to_have_text("0 kWh", timeout=1500)
        await expect(self.page.locator("#total")).to_have_text("150 kWh")
        await expect(self.page.locator("#missing")).to_contain_text("März 2026")
        await expect(self.page.locator("#change")).to_have_text("-25 %")

    async def test_blocked_has_direct_recovery(self):
        self.db.put(blocked=True)
        await self.data()
        self.db.put(blocked=True)
        await self.page.reload()
        await expect(self.page.locator("#message")).to_contain_text("gesperrt")
        await expect(self.page.locator("#fixLogin")).to_be_visible(timeout=1200)
        await self.page.click("#fixLogin")
        await expect(self.page.locator("#email")).to_be_focused()

    async def test_tariff_discloses_monthly_reader_access(self):
        await self.data()
        await self.page.click("#setPrice")
        note = self.page.locator("#costAccess")
        await expect(note).to_be_visible(timeout=1200)
        await expect(note).to_contain_text("Leserecht für den Monatsverbrauch")
        await expect(note).to_contain_text("Kosten")
        await expect(note).to_contain_text("Abschläge")

    async def test_tariff_cost_includes_zero_month(self):
        await self.data()
        await expect(self.page.locator("#setPrice")).to_be_visible(timeout=1200)
        await self.page.click("#setPrice")
        await self.page.fill("#price_ct", "12,5")
        await self.page.fill("#base_eur", "4,25")
        await self.page.click("#tariff [type=submit]")
        await self.page.get_by_text("Verbrauch", exact=True).click()
        await expect(self.page.locator("#cost")).to_have_text("27,25 €")
        await expect(self.page.locator("#monthCost")).to_contain_text("4,25 €")

    async def test_theme_survives_reload(self):
        await self.data()
        await self.page.click("#settingsNav")
        await expect(self.page.locator("#theme")).to_be_visible(timeout=1200)
        await self.page.select_option("#theme", "dark")
        await self.page.reload()
        await expect(self.page.locator("html")).to_have_css("color-scheme", "dark")

    async def test_wide_amount_stays_legible_on_small_screen(self):
        self.db.save(
            {("2026-01", False): 99999999.999, ("2026-02", False): 99999999.999},
            "2026-04-04T10:00:00+00:00", "history"
        )
        await self.page.set_viewport_size({"width": 320, "height": 640})
        await self.page.goto(self.url)
        total = self.page.locator("#total")
        await expect(total).to_be_visible()
        lines = await total.evaluate("""node => {
          const range = document.createRange()
          range.selectNodeContents(node)
          return range.getClientRects().length
        }""")
        self.assertEqual(lines, 1)

    async def test_no_active_forms_before_status_arrives(self):
        ready = asyncio.Event()
        async def hold(route):
            await ready.wait()
            await route.continue_()
        await self.page.route("**/api", hold)
        try:
            await self.page.goto(self.url, wait_until="domcontentloaded")
            await expect(self.page.locator("nav button").first).to_be_disabled(timeout=900)
        finally:
            ready.set()
        await expect(self.page.locator("#email")).to_be_visible()

    async def test_tariff_change_removal_and_unsaved_schedule(self):
        await self.data()
        await self.page.click("#settingsNav")
        await self.page.fill("#regular", "17")
        await self.page.fill("#price_ct", "0")
        await self.page.fill("#base_eur", "0")
        await self.page.click("#tariff [type=submit]")
        await expect(self.page.locator("#removePrice")).to_be_visible()
        await self.page.click("#overviewNav")
        await expect(self.page.locator("#cost")).to_have_text("0,00 €")
        await self.page.click("#setPrice")
        self.page.once("dialog", lambda d: d.accept())
        await self.page.click("#removePrice")
        await expect(self.page.locator("#removePrice")).to_be_hidden()
        await expect(self.page.locator("#regular")).to_have_value("17")
        await self.page.click("#overviewNav")
        await expect(self.page.locator("#cost")).to_have_text("–")

    async def test_poll_cannot_swallow_a_tariff_submission(self):
        await self.page.clock.install()
        await self.data()
        await self.page.click("#settingsNav")
        await self.page.fill("#price_ct", "11")
        await self.page.fill("#base_eur", "1")
        await self.page.route("**/api", lambda route: route.continue_()
                              if route.request.method == "POST" else None)
        async with self.page.expect_request("**/api"):
            await self.page.clock.fast_forward(31000)
        await expect(self.page.locator("#base_eur")).to_be_focused()
        await self.page.click("#tariff [type=submit]")
        await expect(self.page.locator("#removePrice")).to_be_visible(timeout=2000)
        self.assertEqual(self.db.get("tariff")["base_eur"], "1")

    async def test_offline_retry_preserves_login_path(self):
        await self.page.route("**/api", lambda route: route.abort(), times=1)
        await self.page.goto(self.url)
        await self.page.click("#retry")
        await expect(self.page.locator("#email")).to_be_visible()
        await expect(self.page.locator("#retry")).to_be_hidden()

    async def test_empty_settings_do_not_offer_discovery_before_import(self):
        self.db.put(settings=dict(DEFAULT, enabled=False))
        await self.page.goto(self.url)
        await expect(self.page.locator("#reset")).to_be_visible()
        await expect(self.page.locator("#discover")).to_be_hidden(timeout=700)
        await expect(self.page.locator("#deviceState")).to_contain_text("Import")

    @patch("app.server.Connect.device_state", return_value="connected")
    async def test_connected_device_explains_how_to_add_the_card(self, _device):
        await self.data()
        await self.page.click("#openDevice")
        hint = self.page.locator("#cardHint")
        await expect(hint).to_be_visible(timeout=1200)
        await expect(hint).to_contain_text("Monatsverbrauch")
        await expect(hint).to_contain_text("Karte hinzufügen")
        await expect(hint).to_contain_text("BRUNATA Connect")

    async def test_device_setup_can_resume_in_settings(self):
        await self.data()
        await self.page.click("#openDevice")
        await expect(self.page.locator("#discover")).to_be_visible(timeout=900)
        await expect(self.page.locator("#cardHint")).to_be_hidden()
        await expect(self.page.locator("#finishSetup")).to_be_hidden()
        await expect(self.page.locator("#devicePanel input, #devicePanel select")).to_have_count(0)

    async def test_automatic_dark_follows_accessible_host(self):
        await self.data()
        await self.page.evaluate("""() => {
            document.documentElement.style.colorScheme = 'dark'
            const frame = document.createElement('iframe')
            frame.src = './'
            document.body.append(frame)
        }""")
        frame = self.page.frame_locator("iframe")
        await frame.locator("#settingsNav").click()
        await expect(frame.locator("#email")).to_be_visible()
        await expect(frame.locator("html")).to_have_css("color-scheme", "dark")
        await frame.locator("#theme").select_option("light")
        await expect(frame.locator("html")).to_have_css("color-scheme", "light")

    @patch("app.server.Connect.device_state", return_value="ready")
    async def test_keyboard_setup_follows_first_import(self, _device):
        await self.page.goto(self.url)
        await self.page.fill("#email", "demo@example.org")
        await self.page.fill("#password", "fake")
        await self.page.press("#password", "Enter")
        await expect(self.page.locator("#importResult")).to_be_visible(timeout=3500)
        await expect(self.page.locator("#discover")).to_be_hidden()
        await expect(self.page.locator("#settingsTitle")).to_be_focused()
        await expect(self.page.locator("#importResult")).to_contain_text("März 2026")
        await self.page.reload()
        await self.page.click("#finishSetup")
        await expect(self.page.locator("#month")).to_have_text("0 kWh")
        await self.page.click("#settingsNav")
        await expect(self.page.locator("#pwHint")).to_be_visible(timeout=700)
        self.assertFalse(await self.page.locator("#password").evaluate("e => e.required"))
        await self.page.reload()
        await expect(self.page.locator("#month")).to_be_visible()
        self.fetch.assert_awaited_once()

    async def test_interrupted_setup_can_edit_login_or_retry(self):
        self.db.put(setup_pending=True, login={"email":"demo@example.org", "password":"fake"})
        await self.page.goto(self.url)
        await expect(self.page.locator("#retryImport")).to_be_visible(timeout=900)
        await self.page.click("#editLogin")
        await expect(self.page.locator("#email")).to_be_focused()
        await self.page.reload()
        await self.page.click("#retryImport")
        await expect(self.page.locator("#importResult")).to_be_visible(timeout=3500)

    async def test_initial_auth_error_can_be_corrected(self):
        from app.portal import AuthError
        self.fetch.side_effect = [AuthError(), {("2026-02", False): 25}]
        await self.page.goto(self.url)
        await self.page.fill("#email", "demo@example.org")
        await self.page.fill("#password", "incorrect")
        await self.page.click("#save")
        await expect(self.page.locator("#message")).to_contain_text("Anmeldung", timeout=3500)
        await expect(self.page.locator("#password")).to_be_focused()
        self.assertEqual(await self.page.input_value("#password"), "")
        await self.page.fill("#password", "corrected")
        await self.page.click("#save")
        await expect(self.page.locator("#importResult")).to_be_visible(timeout=3500)

    async def test_http_conflict_explains_running_import(self):
        await self.data()
        await self.page.route("**/api", lambda route: route.fulfill(
            status=409, body="Ein Abruf läuft bereits.", content_type="text/plain"))
        await self.page.click("#manual")
        await expect(self.page.locator("#message")).to_contain_text("läuft bereits", timeout=1200)

    async def test_host_element_mode_change_updates_automatic(self):
        await self.page.goto(self.url)
        await self.page.evaluate("""() => {
            const ha = document.createElement('home-assistant')
            ha.style.colorScheme = 'light'
            const frame = document.createElement('iframe')
            frame.src = './'
            document.body.append(ha, frame)
        }""")
        frame = self.page.frame_locator("iframe")
        await expect(frame.locator("#email")).to_be_visible()
        await self.page.locator("home-assistant").evaluate("ha => ha.style.colorScheme='dark'")
        await expect(frame.locator("html")).to_have_css("color-scheme", "dark", timeout=900)

    async def test_discovery_failure_does_not_block_consumption(self):
        self.db.put(setup_pending=True)
        await self.data()
        await self.page.click("#discover")
        await expect(self.page.locator("#discover")).to_contain_text("Erneut")
        await self.page.click("#finishSetup")
        await expect(self.page.locator("#month")).to_be_visible()

    async def test_dashboard_periods_and_forecast_spacing(self):
        self.db.put(tariff={"price_ct": "12.5", "base_eur": "4.25"})
        await self.page.set_viewport_size({"width": 320, "height": 640})
        await self.data()
        await expect(self.page.locator("#month")).to_be_visible()
        for key in ("cost", "change"):
            with self.subTest(key):
                label = await self.page.locator("#" + key).evaluate("e => e.closest('div').innerText")
                self.assertRegex(label, "Jan.*Feb")
        self.assertEqual((await self.page.locator("#month").bounding_box())["y"],
                         (await self.page.locator("#total").bounding_box())["y"])
        summary = await self.page.locator("#chart summary").bounding_box()
        forecast = await self.page.locator("#forecast").bounding_box()
        self.assertLessEqual(forecast["y"] - summary["y"] - summary["height"], 8)

    async def test_auth_failure_has_one_clear_recovery_notice(self):
        await self.data()
        self.db.put(blocked=True, sync_error="Anmeldung fehlgeschlagen. Zugangsdaten prüfen.")
        await self.page.reload()
        await expect(self.page.locator("#fixLogin")).to_be_visible()
        self.assertNotEqual(await self.page.locator("#notice").evaluate(
            "e => getComputedStyle(e).backgroundColor"), "rgb(225, 243, 243)")
        self.assertEqual((await self.page.inner_text("#message")).count("Zugang"), 1)

    async def test_tiny_consumption_matches_chart_without_rounding_to_zero(self):
        self.db.save({("2026-01", False): 0.0004}, "2026-04-04T10:00:00+00:00", "history")
        await self.page.goto(self.url)
        await expect(self.page.get_by_role("tooltip")).to_contain_text("0,0004 kWh")
        await expect(self.page.locator("#month")).to_have_text("0,0004 kWh", timeout=1000)
        await expect(self.page.locator("#total")).to_have_text("0,0004 kWh")

    async def delay_next_response(self):
        gate = asyncio.Event()

        async def delay(route):
            response = await route.fetch()
            await gate.wait()
            await route.fulfill(response=response)

        await self.page.route("**/api", delay, times=1)
        return gate

    async def test_delayed_delete_keeps_only_a_new_password(self):
        page = self.page
        for change_password in (False, True):
            with self.subTest(change_password=change_password):
                await self.data()
                await page.click("#settingsNav")
                await page.fill("#password", "example")
                page.once("dialog", lambda dialog: dialog.accept())
                release = await self.delay_next_response()
                async with page.expect_request("**/api") as sent:
                    await page.click("#delete")
                try:
                    self.assertTrue((await sent.value).post_data_json == {"action": "delete"})
                    await page.fill("#email", "new@example.org")
                    if change_password:
                        await page.fill("#password", "new-example")
                finally:
                    release.set()
                await expect(page.locator("#delete")).to_be_hidden()
                self.assertEqual(await page.input_value("#email"), "new@example.org")
                expected = "new-example" if change_password else ""
                self.assertTrue(await page.input_value("#password") == expected)
                self.assertTrue(await page.locator("#password").evaluate("e => e.required"))

    async def test_delayed_save_keeps_newer_draft(self):
        await self.data()
        page = self.page
        await page.click("#settingsNav")
        await page.fill("#base_eur", "1")

        for form, button, field, submitted, draft in (
            ("tariff", "#tariff [type=submit]", "#price_ct", "12", "13"),
            ("schedule", "#schedule button", "#regular", "17", "18"),
            ("portal", "#save", "#email", "first@example.org", "second@example.org"),
            ("portal", "#save", "#password", "example", "new-example"),
        ):
            with self.subTest(field):
                release = await self.delay_next_response()
                if form == "portal":
                    await page.fill("#email", "first@example.org")
                    await page.fill("#password", "example")
                await page.fill(field, submitted)
                async with page.expect_request("**/api"):
                    await page.click(button)
                try:
                    await page.fill(field, draft)
                finally:
                    release.set()
                await expect(page.locator(button)).to_be_enabled()
                if field == "#email":
                    self.assertTrue(await page.input_value("#password") == "")
                    self.assertTrue(await page.locator("#password").evaluate("e => e.required"))
                if field == "#password":
                    self.assertTrue(await page.input_value(field) == draft)
                else:
                    self.assertEqual(await page.input_value(field), draft)
                self.assertIn("nicht gespeichert", await page.inner_text(f"#{form} [role=status]"))

    async def test_discovery_error_near_trigger(self):
        await self.data()
        await self.page.click("#settingsNav")
        for kind in ("conflict", "offline"):
            with self.subTest(kind):
                if kind == "conflict":
                    await self.page.route("**/api", lambda route: route.fulfill(
                        status=409, body="Ein Abruf läuft bereits."), times=1)
                    expected = "läuft bereits"
                else:
                    await self.page.route("**/api", lambda route: route.abort(), times=1)
                    expected = "Verbindung"
                await self.page.click("#discover")
                status = self.page.locator("#devicePanel [role=status]")
                await expect(status).to_contain_text(expected, timeout=1000)
                await expect(status).to_be_in_viewport()

    async def test_connecting_opens_device_section_and_preserves_focus(self):
        await self.page.clock.install()
        with patch("app.server.Connect.device_state", return_value="connecting") as device:
            await self.data()
            await self.page.click("#openDevice")
            await expect(self.page.locator("#deviceState")).to_be_focused(timeout=800)
            device.return_value = "ready"
            await self.poll_status()
            await self.page.keyboard.press("Tab")
            await expect(self.page.locator("#integrations")).to_be_focused()

    async def test_setup_follows_sensor_selection_without_another_post(self):
        await self.page.clock.install()
        posts = []
        self.page.on("request", lambda r: posts.append(r.post_data_json["action"]) if r.method == "POST" else None)
        await self.page.goto(self.url)
        await self.page.fill("#email", "demo@example.org")
        await self.page.fill("#password", "fake")
        # Only the external Supervisor is simulated. The app starts discovery,
        # persists the device token and serves the authenticated read itself.
        ready = asyncio.Event()

        async def announce(*args):
            await ready.wait()
            self.service.discovery.state = "ready"

        with (
            patch.dict(os.environ, SUPERVISOR_TOKEN="fixture"),
            patch.object(self.service.discovery, "_announce", side_effect=announce),
        ):
            await self.page.click("#save")
            await expect(self.page.locator("#importStatus")).to_contain_text("Tab", timeout=800)
            await expect(self.page.locator("#importStatus")).to_contain_text("Sensoren")
            await expect(self.page.locator("#importStatus")).not_to_contain_text("ersten Tab", timeout=300)
            await self.poll_status()
            await expect(self.page.locator("#deviceState")).to_contain_text("Verbindung")
            await expect(self.page.locator("#discover")).to_be_hidden()
            ready.set()
            await self.service.discovery.job
        await self.poll_status()
        await expect(self.page.locator("#finishSetup")).to_be_visible()
        await expect(self.page.locator("#discover")).to_be_hidden()
        await self.page.locator("#deviceHelp summary").press("Enter")
        await self.poll_status()
        await expect(self.page.locator("#deviceHelp summary")).to_be_focused()
        await expect(self.page.locator("#installLinks")).to_be_visible()
        async with self.client.get(
            "/device/v1", headers={"Authorization": "Bearer " + self.db.get("device_token")}
        ) as response:
            self.assertEqual(response.status, 200)
        await self.page.clock.fast_forward(2500)
        await expect(self.page.locator("#reportTitle")).to_be_focused(timeout=900)
        await expect(self.page.locator("#month")).to_have_text("0 kWh")
        await expect(self.page.locator("#step")).to_be_hidden()
        self.assertEqual(posts, ["setup"])

    async def test_ready_links_to_local_integrations_without_credentials(self):
        self.db.put(setup_pending=True)
        with patch("app.server.Connect.device_state", return_value="ready"):
            await self.data()
            await expect(self.page.locator("#deviceState")).to_contain_text("Tab")
            await expect(self.page.locator("#deviceState")).to_contain_text("Sensoren")
            await expect(self.page.locator("#discover")).to_be_hidden()
            link = self.page.locator("#integrations")
            await expect(link).to_be_hidden()
            help_button = self.page.locator("#deviceHelp summary")
            await expect(help_button).to_contain_text("Kein Tab", timeout=700)
            await expect(help_button).to_be_visible(timeout=700)
            await expect(self.page.locator("#installLinks")).to_be_hidden()
            await help_button.press("Enter")
            await expect(link).to_be_visible()
            await expect(link).to_have_attribute("href", "/config/integrations/dashboard")
            await expect(link).to_have_attribute("rel", "noopener noreferrer")
            await expect(self.page.locator("#deviceHelp")).to_contain_text("Integration hinzufügen")
            await expect(self.page.get_by_role("link", name="Im Marketplace öffnen")).to_have_attribute(
                "href", "https://my.home-assistant.io/redirect/marketplace_repository/"
                "?owner=aliko100&repository=brunata-connect&category=integration",
            )
            await expect(self.page.get_by_role("link", name="Manuelle Installation")).to_have_attribute(
                "href", "https://github.com/aliko100/brunata-connect/blob/main/brunata_connect/DOCS.md"
                "#manuelle-installation-der-integration",
            )
            await help_button.press("Enter")
            await expect(self.page.locator("#installLinks")).to_be_hidden()

    async def test_tariff_focus_clears_amount(self):
        self.db.put(tariff={"price_ct": "12.5", "base_eur": "4.25"})
        await self.page.set_viewport_size({"width": 390, "height": 844})
        await self.data()
        await self.page.locator("#manual").focus()
        await self.page.keyboard.press("Tab")
        link = self.page.locator("#setPrice")
        await expect(link).to_be_focused()
        cost = await self.page.locator("#cost").bounding_box()
        top = await link.evaluate("""e => {
            const css = getComputedStyle(e)
            return e.getBoundingClientRect().top - parseFloat(css.outlineOffset)
                - parseFloat(css.outlineWidth)
        }""")
        self.assertGreaterEqual(top, cost["y"] + cost["height"])
        self.assertGreaterEqual((await link.bounding_box())["height"], 44)

    async def test_forced_navigation_has_noncolor_selection(self):
        await self.page.emulate_media(forced_colors="active")
        await self.data()
        await expect(self.page.locator("#month")).to_be_visible()
        for button in ("#overviewNav", "#settingsNav"):
            await self.page.click(button)
            await self.page.mouse.move(0, 0)
            await expect(self.page.locator(button)).to_have_css(
                "text-decoration-line", "underline", timeout=1000)
            await expect(self.page.locator("nav [aria-current=false]")).to_have_css(
                "text-decoration-line", "none")

    async def test_enlarged_brand_and_titles_do_not_split_words(self):
        page = self.page
        await page.set_viewport_size({"width": 320, "height": 640})
        client = await page.context.new_cdp_session(page)
        await client.send("Page.setFontSizes", {"fontSizes": {"standard": 32}})
        await self.data()
        await expect(page.locator("#month")).to_be_visible()
        for button in ("#overviewNav", "#settingsNav"):
            await page.click(button)
            split = await page.evaluate("""() => {
              const broken = []
              for (const e of document.querySelectorAll('.brand, .brand span, nav button, h1, .setting h2, .sync h2')) {
                for (const node of e.childNodes) {
                  if (node.nodeType !== Node.TEXT_NODE) continue
                  for (const m of node.data.matchAll(/[A-Za-zäöüß]+/g)) {
                    const r = document.createRange()
                    r.setStart(node,m.index)
                    r.setEnd(node,m.index + m[0].length)
                    if (r.getClientRects().length > 1) broken.push(m[0])
                  }
                }
              }
              return broken
            }""")
            self.assertFalse(split)
            self.assertTrue(await page.evaluate("document.body.scrollWidth <= innerWidth"))

    async def test_field_errors_are_linked_and_cleared_on_correction(self):
        page = self.page
        await page.set_viewport_size({"width": 390, "height": 844})
        await self.data()
        await page.click("#settingsNav")
        await page.fill("#regular", "21")
        await page.fill("#price_ct", "12")
        await page.fill("#base_eur", "1")
        for field, submit, invalid, valid in (
            ("check", "#schedule button", "12", "27"),
            ("price_ct", "#tariff [type=submit]", "-1", "12,5"),
            ("base_eur", "#tariff [type=submit]", "4,255", "4,25"),
        ):
            with self.subTest(field):
                control = page.locator("#" + field)
                await control.fill(invalid)
                await page.click(submit)
                await expect(control).to_have_attribute("aria-invalid", "true", timeout=900)
                await expect(control).to_be_focused()
                message = page.locator("#" + await control.get_attribute("aria-describedby"))
                await expect(message).to_be_visible()
                await control.fill(valid)
                await expect(message).to_be_hidden()
                self.assertIsNone(await control.get_attribute("aria-invalid"))

    async def test_prior_forecast_hidden_when_comparing_a_different_year(self):
        self.db.save({(f"2026-{i:02}", True): 10 for i in range(3, 13)},
                     "2026-04-04T10:00:00+00:00", "history")
        await self.data()
        forecast = self.page.locator("#forecast")
        await expect(forecast).to_contain_text("2026")
        await self.page.select_option("#chartyear", "2025")
        await expect(forecast).to_be_hidden(timeout=900)
        await self.page.select_option("#chartyear", "2026")
        await expect(forecast).to_be_visible()

    async def test_error_history_path_and_last_success(self):
        await self.data()
        self.db.put(sync_error="Abruf fehlgeschlagen.")
        await self.page.reload()
        await expect(self.page.locator("#last")).to_contain_text(
            "Letzter erfolgreicher Abruf", timeout=900)
        await self.page.click("#openErrors")
        await expect(self.page.locator("#errors")).to_be_visible()
        await expect(self.page.locator("#errorLog summary")).to_be_focused()

    async def test_scheduled_reason_and_missing_months_are_distinct(self):
        clock = datetime(2026, 4, 17, tzinfo=UTC)
        self.enterContext(patch("app.server.now", return_value=clock))
        self.db.put(since=clock.timestamp())
        await self.data()
        await expect(self.page.locator("#next")).to_contain_text("Kontrolle")
        await expect(self.page.locator("#gaps")).to_contain_text("März 2025")
        await expect(self.page.locator("#gaps")).not_to_contain_text("März 2026")
        self.db.put(retry={"at":clock.timestamp() + 900, "key":"2026-04-regular", "count":1})
        await self.page.reload()
        await expect(self.page.locator("#next")).to_contain_text("Wiederholung")
        self.db.put(retry=None)
        self.db.save({("2026-03", False): 0}, clock.isoformat(), "manual")
        await self.page.reload()
        await expect(self.page.locator("#next")).to_contain_text("Monatsabruf")
        await expect(self.page.locator("#missing")).to_be_empty()

    async def test_sync_reports_changes_and_gaps(self):
        await self.data()
        await expect(self.page.locator("#syncResult")).to_contain_text("4 neue", timeout=1000)
        self.db.save({("2026-01", False): 123}, "2026-04-04T11:00:00Z", "history")
        await self.page.reload()
        await expect(self.page.locator("#syncResult")).to_contain_text("Januar 2026")
        await expect(self.page.locator("#syncResult")).to_contain_text("korrigiert")
        await expect(self.page.locator("#missing")).to_contain_text("März 2026")
        self.db.save({("2026-01", False): 123}, "2026-04-04T12:00:00Z", "history")
        await self.page.reload()
        await expect(self.page.locator("#syncResult")).to_contain_text("unverändert")

    async def test_removing_tariff_clears_field_error(self):
        self.db.put(tariff={"price_ct": "12.5", "base_eur": "4.25"})
        await self.data()
        await self.page.click("#settingsNav")
        await self.page.fill("#price_ct", "-1")
        await self.page.click("#tariff [type=submit]")
        await expect(self.page.locator("#tariff .error")).to_be_visible()
        self.page.once("dialog", lambda dialog: dialog.accept())
        await self.page.click("#removePrice")
        await expect(self.page.locator("#removePrice")).to_be_hidden()
        self.assertIsNone(await self.page.locator("#price_ct").get_attribute("aria-invalid"))
        self.assertFalse(await self.page.is_visible("#tariff .error"))

    async def test_forced_button_text_uses_system_foreground(self):
        await self.data()
        for scheme in ("dark", "light"):
            await self.page.emulate_media(forced_colors="active", color_scheme=scheme)
            for view, selector in (("#overviewNav", "#manual"), ("#settingsNav", "#save")):
                with self.subTest(scheme=scheme, button=selector):
                    await self.page.click(view)
                    foreground, fill, background = await self.page.locator(selector).evaluate(
                        """button => {
                          const style = getComputedStyle(button)
                          return [style.color, style.webkitTextFillColor, style.backgroundColor]
                        }"""
                    )
                    self.assertEqual(fill, foreground)
                    self.assertNotEqual(fill, background)

    async def open_tariff_windows(self):
        await self.page.clock.install()
        await self.data()
        other = await self.page.context.browser.new_page()
        self.addAsyncCleanup(other.close)
        other.set_default_timeout(2500)
        await other.goto(self.url)
        for page in (self.page, other):
            await page.click("#settingsNav")
        return other

    async def poll_status(self):
        async with self.page.expect_response("**/api") as response:
            await self.page.clock.fast_forward(31000)
        await (await response.value).finished()
        await self.page.clock.run_for(100)

    async def save_tariff(self, page, price, base):
        await page.fill("#price_ct", price)
        await page.fill("#base_eur", base)
        await page.click("#tariff [type=submit]")
        await expect(page.locator("#tariff [type=submit]")).to_be_enabled()
        await expect(page.locator("#tariff [role=status]")).to_have_text("Tarif gespeichert.")

    async def test_shared_tariff_follows_create_change_delete(self):
        other = await self.open_tariff_windows()
        page = self.page
        await self.save_tariff(other, "12.7", "6,90")
        await self.poll_status()
        await expect(page.locator("#price_ct")).to_have_value("12,7", timeout=1000)
        await expect(page.locator("#base_eur")).to_have_value("6,90")
        await self.save_tariff(page, "12,7", "6,90")
        await self.save_tariff(other, "15", "3")
        await self.poll_status()
        await expect(page.locator("#cost")).to_have_text("28,50 €")
        await expect(page.locator("#price_ct")).to_have_value("15")
        await expect(page.locator("#base_eur")).to_have_value("3")
        await expect(page.locator("#tariff [role=status]")).to_be_empty()
        other.once("dialog", lambda dialog: dialog.accept())
        await other.click("#removePrice")
        await expect(other.locator("#removePrice")).to_be_hidden()
        await self.poll_status()
        await expect(page.locator("#price_ct")).to_have_value("")
        await expect(page.locator("#base_eur")).to_have_value("")
        await expect(page.locator("#removePrice")).to_be_hidden()

    async def expect_tariff_conflict(self, button):
        page = self.page
        async with page.expect_response(
            lambda r: r.request.method == "GET" and r.url.endswith("/api")
        ) as refresh:
            async with page.expect_response(lambda r: r.request.method == "POST") as response:
                await button.click()
            self.assertEqual((await response.value).status, 409)
        await (await refresh.value).finished()
        await expect(button).to_be_enabled()

    async def test_shared_tariff_keeps_draft_until_explicit_save(self):
        self.db.put(tariff={"price_ct": "12.7", "base_eur": "6.90"})
        other = await self.open_tariff_windows()
        page = self.page
        await page.fill("#price_ct", "13,")
        await self.save_tariff(other, "15", "3")
        await self.poll_status()
        await expect(page.locator("#cost")).to_have_text("28,50 €")
        await expect(page.locator("#price_ct")).to_have_value("13,")
        await expect(page.locator("#base_eur")).to_have_value("6,90")
        await expect(page.locator("#price_ct")).to_be_focused()
        status = page.locator("#tariff [role=status]")
        await expect(status).to_contain_text("geändert", timeout=1000)
        submit = page.locator("#tariff [type=submit]")
        await submit.click()
        await expect(page.locator("#priceError")).to_contain_text("Arbeitspreis")
        await page.fill("#price_ct", "13,5")
        await expect(page.locator("#priceError")).to_be_hidden()
        await expect(status).to_contain_text("geändert", timeout=1000)
        await self.poll_status()
        await expect(status).to_contain_text("geändert")
        await self.expect_tariff_conflict(submit)
        self.assertEqual(self.db.get("tariff"), {"price_ct": "15", "base_eur": "3"})
        await expect(page.locator("#price_ct")).to_have_value("13,5")
        await submit.click()
        await expect(status).to_have_text("Tarif gespeichert.")
        await expect(page.locator("#cost")).to_have_text("34,05 €")
        await page.fill("#price_ct", "-1")
        await submit.click()
        await expect(page.locator("#priceError")).to_be_visible()
        await expect(status).to_be_empty()

    async def test_shared_tariff_matching_draft_clears_previous_notice(self):
        other = await self.open_tariff_windows()
        page = self.page
        await page.fill("#price_ct", "15")
        await page.fill("#base_eur", "3,00")
        await self.save_tariff(other, "12", "1")
        await self.poll_status()
        status = page.locator("#tariff [role=status]")
        await expect(status).to_contain_text("geändert", timeout=1000)
        await self.save_tariff(other, "15", "3")
        await self.poll_status()
        await expect(status).to_be_empty()
        await expect(page.locator("#base_eur")).to_be_focused()

    async def test_shared_tariff_edit_matches_saved_values_before_explicit_removal(self):
        other = await self.open_tariff_windows()
        page = self.page
        await page.fill("#price_ct", "11")
        await self.save_tariff(other, "15", "3")
        await self.poll_status()
        status = page.locator("#tariff [role=status]")
        await expect(status).to_contain_text("geändert")
        await page.fill("#price_ct", "15")
        await page.fill("#base_eur", "3,00")
        await expect(status).to_be_empty(timeout=900)
        await page.fill("#price_ct", "17")
        await self.save_tariff(other, "16", "2")
        await self.poll_status()
        await expect(status).to_contain_text("geändert")
        page.once("dialog", lambda dialog: dialog.accept())
        await self.expect_tariff_conflict(page.locator("#removePrice"))
        self.assertEqual(self.db.get("tariff"), {"price_ct": "16", "base_eur": "2"})
        page.once("dialog", lambda dialog: dialog.accept())
        await page.click("#removePrice")
        await expect(status).to_have_text("Tarif entfernt.")
        await expect(page.locator("#price_ct")).to_have_value("")
        await expect(page.locator("#base_eur")).to_have_value("")

    async def test_shared_tariff_preserves_invalid_precision_and_length(self):
        self.db.put(tariff={"price_ct": "15", "base_eur": "3"})
        other = await self.open_tariff_windows()
        page = self.page
        for field, draft, rate in (
            ("#base_eur", "3,000", "16"),
            ("#price_ct", "0000016", "17"),
            ("#price_ct", "17,00000", "18"),
        ):
            with self.subTest(draft=draft):
                await page.fill("#base_eur", "3")
                await page.fill(field, draft)
                await self.save_tariff(other, rate, "3")
                await self.poll_status()
                self.assertEqual(await page.input_value(field), draft)
                await expect(page.locator("#tariff [role=status]")).to_contain_text("geändert")

    async def test_reset_visible_only_for_saved_state_without_login(self):
        page = self.page
        await page.goto(self.url)
        await expect(page.locator("#email")).to_be_visible()
        await expect(page.locator("#reset")).to_be_hidden()
        for case in ("device", "schedule", "error", "forecast", "deleted"):
            with self.subTest(case):
                if case == "device":
                    self.db.put(device_token="fixture")
                elif case == "schedule":
                    self.db.put(settings=dict(DEFAULT, regular=11, enabled=False))
                elif case == "error":
                    self.db.error("2026-03-01T10:00:00+00:00", "fixture")
                elif case == "forecast":
                    self.db.save({("2026-05", True): 100}, "2026-04-04T00:00:00Z", "history")
                else:
                    self.db.put(login={"email":"demo@example.org", "password":"fake"}, identity="fixture")
                    await page.reload()
                    await page.click("#settingsNav")
                    await expect(page.locator("#reset")).to_be_hidden()
                    page.once("dialog", lambda dialog: dialog.accept())
                    await page.click("#delete")
                    await expect(page.locator("#delete")).to_be_hidden()
                await page.reload()
                await expect(page.locator("#reset")).to_be_visible(timeout=900)
                page.once("dialog", lambda dialog: dialog.accept())
                await page.click("#reset")
                await expect(page.locator("#reset")).to_be_hidden()

    async def test_unavailable_browser_timezone_falls_back_to_labelled_utc(self):
        async def unknown_zone(route):
            response = await route.fetch()
            status = await response.json()
            status["settings"]["zone"] = "Example/Unsupported"
            await route.fulfill(response=response, json=status)

        clock = datetime(2026, 4, 5, tzinfo=UTC)
        self.enterContext(patch("app.server.now", return_value=clock))
        self.db.put(since=clock.timestamp())
        self.db.error("2026-04-04T20:45:00+02:00", "fixture")
        page = self.page
        await page.route("**/api", unknown_zone, times=1)
        await self.data()
        await expect(page.locator("#last")).to_contain_text("10:00 · UTC", timeout=1000)
        await expect(page.locator("#bars button")).to_have_count(12)
        await expect(page.locator("#message")).to_be_empty()
        self.assertIn("04:00 · UTC", await page.inner_text("#next"))
        self.assertEqual((await page.inner_text("#next")).count("UTC"), 1)
        await page.click("#settingsNav")
        await expect(page.locator("#zone")).to_have_value("Example/Unsupported")
        await page.click("#errorHeading")
        await expect(page.locator("#errors")).to_contain_text("18:45 · UTC")
        await page.reload()
        await expect(page.locator("#last")).to_contain_text("12:00")
        await expect(page.locator("#next")).to_contain_text("06:00 · Europe/Berlin")
