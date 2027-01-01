"""Synthetic billing workflows against the local Ingress and SQLite store."""

import asyncio
import os
from datetime import UTC, datetime
from unittest.mock import patch

from aiohttp.test_utils import AioHTTPTestCase
from playwright.async_api import async_playwright, expect

from app.server import Connect, create


class BillingUI(AioHTTPTestCase):
    async def get_application(self):
        service = Connect(":memory:")
        self.db = service.db
        with patch("app.server.Connect", return_value=service):
            return create(":memory:", "127.0.0.1", False)

    async def asyncSetUp(self):
        await super().asyncSetUp()
        now = datetime(2027, 1, 15, tzinfo=UTC)
        self.enterContext(patch("app.server.now", return_value=now))
        self.enterContext(patch("app.portal.fetch", side_effect=RuntimeError("Offline test")))
        self.db.put(login={"email": "demo@example.org", "password": "synthetic"})
        engine = await self.enterAsyncContext(async_playwright())
        browser = await engine.chromium.launch(executable_path=os.getenv("CHROMIUM"))
        self.addAsyncCleanup(browser.close)
        self.page = await browser.new_page(viewport={"width": 320, "height": 640}, has_touch=True)
        self.page.set_default_timeout(2500)
        await self.page.clock.install()

    async def open(self, months):
        self.db.save({(f"2026-{i:02}", False): 100 for i in months},
                     "2027-01-14T10:00:00+00:00", "history")
        await self.page.goto(str(self.client.make_url("/")))
        await expect(self.page.locator("#month")).to_have_text("100 kWh")

    async def test_tariff_changes_work_without_a_base_and_allow_edit_and_removal(self):
        await self.open([1, 2])
        page = self.page
        await page.tap("#setPrice")
        await expect(page.locator("#price_ct")).to_be_focused()
        for number, price, cost in [("01", "10", "22,00 €"), ("02", "15", "27,00 €"), ("02", "12,5", "24,50 €")]:
            await page.select_option("#changeMonth", number)
            await page.fill("#changePrice", price)
            await page.fill("#changeBase", "1")
            await page.click("#tariffChange [type=submit]")
            await expect(page.locator("#cost")).to_have_text(cost)
        await expect(page.locator("#monthCost")).to_contain_text("13,50 €")
        self.assertIsNone(self.db.get("tariff"))
        await page.locator("#changeList button").filter(has_text="Januar").click()
        await expect(page.locator("#changePrice")).to_have_value("10")
        page.once("dialog", lambda dialog: dialog.accept())
        await page.click("#removeChange")
        await expect(page.locator("#cost")).to_have_text("–")
        await expect(page.locator("#billingGaps")).to_contain_text("Januar")
        await expect(page.locator("#monthCost")).to_contain_text("13,50 €")

    async def test_twelve_payments_zero_correction_and_removal(self):
        self.db.put(tariff={"price_ct": "10", "base_eur": "0"})
        await self.open(range(1, 13))
        page = self.page
        await page.tap("#openPayments")
        await expect(page.locator("#paymentYear")).to_have_value("2026")
        for i in range(1, 13):
            await page.fill(f"#payment{i:02}", "10" if i < 12 else "0")
        await page.tap("#savePayments")
        await expect(page.locator("#balance")).to_have_text("Nachzahlung ca. 10,00 €")
        self.assertEqual(len(self.db.get("payments")), 12)
        await page.fill("#payment12", "10")
        await page.tap("#savePayments")
        await expect(page.locator("#balance")).to_have_text("Ausgeglichen")
        await page.fill("#payment12", "20,50")
        await page.tap("#savePayments")
        await expect(page.locator("#balance")).to_have_text("Guthaben ca. 10,50 €")
        await expect(page.locator("#paidAmount")).to_contain_text("130,50 €")
        await page.fill("#payment12", "")
        page.once("dialog", lambda dialog: dialog.accept())
        await page.tap("#savePayments")
        await expect(page.locator("#balance")).to_be_empty()
        await expect(page.locator("#billingGaps")).to_contain_text("Dezember")
        self.assertNotIn("2026-12", self.db.get("payments"))
        self.assertLessEqual(await page.evaluate("document.body.scrollWidth"), 320)

    async def test_gap_and_future_payment_do_not_create_a_balance(self):
        self.db.put(payments={"2026-01": "0", "2026-02": "2", "2026-03": "5", "2026-04": "99"},
                    tariff={"price_ct": "10", "base_eur": "0"})
        self.db.save({("2026-02", True): 10}, "2027-01-14T10:00:00+00:00", "history")
        await self.open([1, 3])
        await expect(self.page.locator("#billingPeriod")).to_contain_text("März 2026")
        await expect(self.page.locator("#paidAmount")).to_contain_text("7,00 €")
        await expect(self.page.locator("#billingGaps")).to_contain_text("Februar")
        await expect(self.page.locator("#balance")).to_be_empty()

    async def test_conflict_keeps_all_unsubmitted_payments_and_shows_saved_amount(self):
        await self.open([1, 2])
        page = self.page
        await page.tap("#openPayments")
        await page.fill("#payment01", "15")
        await page.fill("#payment02", "16")
        self.db.put(payments={"2026-01": "18"})
        async with page.expect_response(lambda r: r.request.method == "POST") as response:
            await page.tap("#savePayments")
        self.assertEqual((await response.value).status, 409)
        await expect(page.locator("#payments")).to_contain_text("18,00 €")
        await expect(page.locator("#payment01")).to_have_value("15")
        await expect(page.locator("#payment02")).to_have_value("16")
        self.assertEqual(self.db.get("payments"), {"2026-01": "18"})
        await page.tap("#savePayments")
        await expect(page.locator("#paidAmount")).to_contain_text("31,00 €")

    async def test_poll_and_stale_price_writes_preserve_dirty_fields(self):
        await self.open([1, 2])
        page = self.page
        await page.click("#setPrice")
        await page.fill("#price_ct", "14")
        await page.fill("#base_eur", "1")
        self.db.put(tariff={"price_ct": "12", "base_eur": "2"})
        async with page.expect_response(lambda r: r.request.method == "POST") as response:
            await page.click("#tariff [type=submit]")
        self.assertEqual((await response.value).status, 409)
        await expect(page.locator("#price_ct")).to_have_value("14")
        await expect(page.locator("#tariff [role=status]")).to_contain_text("geändert")
        await page.select_option("#changeMonth", "02")
        await page.fill("#changePrice", "17,")
        await page.fill("#payment01", "10,")
        self.db.put(tariff_changes={"2026-02": {"price_ct": "19", "base_eur": "0"}},
                    payments={"2026-01": "13"})
        async with page.expect_response("**/api"):
            await page.clock.fast_forward(31000)
        await expect(page.locator("#changePrice")).to_have_value("17,")
        await expect(page.locator("#payment01")).to_have_value("10,")
        await expect(page.locator("#payment01")).to_be_focused()
        await expect(page.locator("#payments")).to_contain_text("13,00 €")
        await expect(page.locator("#tariffChange")).to_contain_text("geändert")

    async def test_conflict_after_first_payment_reports_partial_save(self):
        await self.open([1, 2, 3])
        page = self.page
        await page.click("#openPayments")
        for i in range(1, 4):
            await page.fill(f"#payment{i:02}", "15")
        self.db.put(payments={"2026-02": "18"})
        await page.click("#savePayments")
        await expect(page.locator("#payments [role=status]")).to_contain_text("1 von 3")
        await expect(page.locator("#payment02Saved")).to_contain_text("18,00 €")
        self.assertEqual(self.db.get("payments"), {"2026-01": "15", "2026-02": "18"})
        await expect(page.locator("#payment03")).to_have_value("15")

    async def test_edit_returning_to_old_amount_during_save_is_not_lost(self):
        self.db.put(payments={"2026-01": "20"})
        await self.open([1])
        page = self.page
        await page.click("#openPayments")
        await page.fill("#payment01", "30")
        release = asyncio.Event()

        async def hold(route):
            response = await route.fetch()
            await release.wait()
            await route.fulfill(response=response)

        await page.route("**/api", hold, times=1)
        async with page.expect_request("**/api"):
            await page.click("#savePayments")
        try:
            await page.fill("#payment01", "20")
        finally:
            release.set()
        await expect(page.locator("#savePayments")).to_be_enabled()
        await expect(page.locator("#payment01")).to_have_value("20")
        await expect(page.locator("#payments [role=status]")).to_contain_text("nicht gespeichert")
        self.assertEqual(self.db.get("payments"), {"2026-01": "30"})

    async def test_tariff_list_distinguishes_last_measured_price_from_later_change(self):
        tariff = {"price_ct": "10", "base_eur": "2"}
        self.db.put(tariff=tariff, tariff_changes={
            "2026-03": dict(tariff, price_ct="15"),
            "2026-09": dict(tariff, price_ct="20"),
        })
        await self.open(range(1, 7))
        page = self.page
        await page.set_viewport_size({"width": 360, "height": 720})
        await page.tap("#setPrice")
        await expect(page.locator("#baseValidity")).to_contain_text("Februar 2026")
        active = page.locator("#changeList button").filter(has_text="Juni 2026")
        await expect(active).to_have_count(1)
        await expect(active).to_contain_text("März 2026")
        await page.locator("#changeList button").filter(has_text="September").click()
        await expect(active).to_contain_text("März 2026")
        self.assertLessEqual(await page.evaluate("document.body.scrollWidth"), 360)

    async def open_payment_tabs(self):
        await self.open([1, 2])
        other = await self.page.context.browser.new_page()
        self.addAsyncCleanup(other.close)
        await other.goto(str(self.client.make_url("/")))
        for tab in (self.page, other):
            await tab.click("#openPayments")
        return other

    async def poll_payments(self):
        async with self.page.expect_response("**/api") as response:
            await self.page.clock.fast_forward(31000)
        await (await response.value).finished()
        await self.page.clock.run_for(100)

    async def test_saved_dot_and_spaces_are_not_resubmitted_after_other_tab_edits(self):
        other = await self.open_payment_tabs()
        page = self.page
        await page.fill("#payment01", "12.50")
        await page.fill("#payment03", " 13,50 ")
        await page.click("#savePayments")
        await expect(page.locator("#payments [role=status]")).to_contain_text("gespeichert")
        await other.reload()
        await other.click("#openPayments")
        await other.fill("#payment01", "14")
        await other.fill("#payment03", "17")
        await other.click("#savePayments")
        await expect(other.locator("#payments [role=status]")).to_contain_text("gespeichert")
        await self.poll_payments()
        writes = []
        page.on("request", lambda r: writes.append(r.post_data_json) if r.method == "POST" else None)
        await page.fill("#payment02", "11")
        await page.click("#savePayments")
        await expect(page.locator("#paidAmount")).to_contain_text("25,00 €")
        self.assertEqual(writes, [{"action": "payment", "month": "2026-02", "amount_eur": "11", "expected": None}])
        await expect(page.locator("#payment01")).to_have_value("14")
        await expect(page.locator("#payment03")).to_have_value("17")
        self.assertEqual(self.db.get("payments"), {"2026-01": "14", "2026-02": "11", "2026-03": "17"})

    async def test_poll_cannot_rebase_an_active_payment_draft_without_a_conflict(self):
        self.db.put(payments={"2026-01": "12.50"})
        other = await self.open_payment_tabs()
        page = self.page
        await page.fill("#payment01", " 15.20 ")
        await other.fill("#payment01", "14")
        await other.click("#savePayments")
        await expect(other.locator("#payments [role=status]")).to_contain_text("gespeichert")
        await self.poll_payments()
        await expect(page.locator("#payment01Saved")).to_contain_text("14,00 €")
        await expect(page.locator("#payment01")).to_have_value(" 15.20 ")
        async with page.expect_response(lambda r: r.request.method == "POST") as response:
            await page.click("#savePayments")
        result = await response.value
        self.assertEqual(result.request.post_data_json["expected"], "12.50")
        self.assertEqual(result.status, 409)
        self.assertEqual(self.db.get("payments"), {"2026-01": "14"})
        await expect(page.locator("#payments [role=status]")).to_contain_text("geändert")
        await page.click("#savePayments")
        await expect(page.locator("#payment01Saved")).to_be_empty()
        self.assertEqual(self.db.get("payments"), {"2026-01": "15.20"})

    async def test_delete_conflict_remains_visible_after_automatic_refresh(self):
        old = {"price_ct": "10", "base_eur": "1"}
        new = dict(old, price_ct="14")
        self.db.put(tariff=old, tariff_changes={"2026-02": old})
        await self.open([1, 2])
        page = self.page
        await page.click("#setPrice")
        for form, button, price, update in (
            ("tariff", "#removePrice", "#price_ct", {"tariff": new}),
            ("tariffChange", "#removeChange", "#changePrice", {"tariff_changes": {"2026-02": new}}),
        ):
            with self.subTest(form):
                self.db.put(**update)
                page.once("dialog", lambda dialog: dialog.accept())
                async with page.expect_response(lambda r: r.request.method == "POST") as response:
                    await page.click(button)
                self.assertEqual((await response.value).status, 409)
                await expect(page.locator(price)).to_have_value("14")
                await self.poll_payments()
                await expect(page.locator(f"#{form} [role=status]")).to_contain_text("nicht entfernt", timeout=800)

    async def test_payment_link_returns_to_report_year_and_protects_unsaved_year(self):
        await self.open([1, 2])
        page = self.page
        await page.click("#openPayments")
        await page.select_option("#paymentYear", "2025")
        await page.click("#toReport")
        await page.click("#openPayments")
        await expect(page.locator("#paymentYear")).to_have_value("2026", timeout=800)
        await page.select_option("#paymentYear", "2025")
        await page.fill("#payment01", "12,")
        await page.click("#toReport")
        page.once("dialog", lambda dialog: dialog.dismiss())
        await page.click("#openPayments")
        await expect(page.locator("#paymentYear")).to_have_value("2025")
        await expect(page.locator("#payment01")).to_have_value("12,")
        await page.click("#toReport")
        page.once("dialog", lambda dialog: dialog.accept())
        await page.click("#openPayments")
        await expect(page.locator("#paymentYear")).to_have_value("2026")
        await expect(page.locator("#payment01")).to_have_value("")

    async def test_parallel_price_fields_require_conflict_before_overwriting_either_tariff(self):
        old = {"price_ct": "10", "base_eur": "1"}
        self.db.put(tariff=old, tariff_changes={"2026-02": old})
        other = await self.open_payment_tabs()
        page = self.page
        for form, rate, base, key in (
            ("tariff", "#price_ct", "#base_eur", "tariff"),
            ("tariffChange", "#changePrice", "#changeBase", "tariff_changes"),
        ):
            with self.subTest(form):
                submit = f"#{form} [type=submit]"
                await page.fill(rate, "12")
                await other.fill(base, "7")
                await other.click(submit)
                await expect(other.locator(f"#{form} [role=status]")).to_contain_text("gespeichert")
                if form == "tariff":
                    await self.poll_payments()
                else:
                    await page.fill("#payment01", "8")
                    await page.click("#savePayments")
                    await expect(page.locator("#payments [role=status]")).to_contain_text("gespeichert")
                await expect(page.locator(rate)).to_have_value("12")
                await expect(page.locator(base)).to_have_value("1")
                async with page.expect_response(lambda r: r.request.method == "POST") as response:
                    await page.click(submit)
                result = await response.value
                self.assertEqual(result.request.post_data_json["expected"], old)
                self.assertEqual(result.status, 409)
                stored = self.db.get(key)
                current = stored if form == "tariff" else stored["2026-02"]
                self.assertEqual(current, dict(old, base_eur="7"))
                await expect(page.locator(f"#{form} [role=status]")).to_contain_text("geändert")
                await page.fill(base, "7")
                await page.click(submit)
                await expect(page.locator(f"#{form} [role=status]")).to_contain_text("gespeichert")
                updated = self.db.get(key)
                self.assertEqual(updated if form == "tariff" else updated["2026-02"],
                                 {"price_ct": "12", "base_eur": "7"})

    async def test_later_payment_draft_survives_earlier_response_and_its_own_conflict(self):
        self.db.put(payments={"2026-02": "20"})
        other = await self.open_payment_tabs()
        page = self.page
        await page.fill("#payment01", "11")
        await page.fill("#payment02", "30")
        release = asyncio.Event()

        async def hold(route):
            await release.wait()
            await route.continue_()

        await page.route("**/api", hold, times=1)
        async with page.expect_request("**/api"):
            await page.click("#savePayments")
        try:
            await page.fill("#payment02", "20")
            await other.fill("#payment02", "25")
            await other.click("#savePayments")
            await expect(other.locator("#payments [role=status]")).to_contain_text("gespeichert")
        finally:
            release.set()
        await expect(page.locator("#payments [role=status]")).to_contain_text("geändert")
        await expect(page.locator("#payment02")).to_have_value("20", timeout=800)
        await expect(page.locator("#payment02Saved")).to_contain_text("25,00 €")
        self.assertEqual(self.db.get("payments"), {"2026-01": "11", "2026-02": "25"})

    async def test_base_tariff_save_stays_next_to_prices_beside_long_access_notice(self):
        self.db.put(tariff={"price_ct": "12.7", "base_eur": "6.90"})
        await self.open([1, 2])
        page = self.page
        await page.set_viewport_size({"width": 768, "height": 1024})
        await page.emulate_media(color_scheme="dark")
        await page.click("#settingsNav")
        await expect(page.locator("#costAccess")).to_be_visible()
        field = await page.locator("#base_eur").bounding_box()
        save = await page.locator("#tariff [type=submit]").bounding_box()
        gap = save["y"] - field["y"] - field["height"]
        self.assertAlmostEqual(gap, 16, delta=1)
