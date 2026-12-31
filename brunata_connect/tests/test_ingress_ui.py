"""Exercise the actual UI under an Ingress prefix with an isolated parent."""

import os
from unittest.mock import patch

from aiohttp import web
from aiohttp.test_utils import AioHTTPTestCase, TestServer
from playwright.async_api import async_playwright, expect

from app.model import DEFAULT, Store
from app.server import create

PREFIX = "/api/hassio_ingress/test-session/"


class IngressFrame(AioHTTPTestCase):
    async def get_application(self):
        app = web.Application()
        self.store = Store(":memory:")
        with patch("app.server.Store", return_value=self.store):
            app.add_subapp(PREFIX, create(":memory:", "127.0.0.1", False))
        return app

    async def test_device_only_exposes_measurements_after_pairing(self):
        self.store.save(
            {("2025-01", False): 125, ("2025-02", False): 0},
            "2025-03-16T08:00:00+01:00",
            "history",
        )
        self.store.put(tariff={"price_ct": "12.5", "base_eur": "4.25"})
        status = await (await self.client.get(PREFIX + "api")).json()
        self.assertEqual(status["cost_ytd_eur"], "24.13")
        route = PREFIX + "device/v1"
        self.assertEqual((await self.client.get(route)).status, 401)
        csrf = {"X-CSRF": status["csrf"]}
        code = "x" * 32
        self.store.put(device_token=code)
        headers = {"Authorization": "Bearer " + code}
        sensor = await (await self.client.get(route, headers=headers)).json()
        self.assertEqual(
            set(sensor),
            {
                "year_to_date",
                "year",
                "last_month",
                "last_month_period",
                "through",
                "forecast_year",
                "prior_year_same_period",
                "change_percent",
                "sync_at",
            },
        )
        self.assertEqual(sensor["year_to_date"], 125)
        self.assertEqual(sensor["last_month"], 0)
        connected = await (await self.client.get(PREFIX + "api")).json()
        self.assertTrue(connected["device_connected"])
        self.assertNotIn("pairing_code", connected)
        await self.client.post(
            PREFIX + "api", headers=csrf, json={"action": "reset"}
        )
        self.assertEqual((await self.client.get(route, headers=headers)).status, 401)

    async def test_isolated_host_storage_refusal_and_relative_paths(self):
        # A returning user with saved settings can edit the tariff without logging in.
        self.store.put(settings=dict(DEFAULT, enabled=False))
        url = str(self.client.make_url(PREFIX))

        # A second real loopback port isolates the embedding document without
        # changing browser local-network permissions or the app's CSP.
        async def host(request):
            return web.Response(
                content_type="text/html",
                text=f'<home-assistant style="color-scheme:light"></home-assistant>'
                f'<iframe src="{url}" width="390" height="844"></iframe>',
            )

        app = web.Application()
        app.router.add_get("/", host)
        errors, requests = [], []
        async with TestServer(app) as wrapper, async_playwright() as pw:
            parent = str(wrapper.make_url("/"))
            browser = await pw.chromium.launch(executable_path=os.getenv("CHROMIUM"))
            page = await browser.new_page(color_scheme="dark", reduced_motion="reduce")
            page.set_default_timeout(4000)
            page.on("pageerror", lambda exc: errors.append(str(exc)))
            page.on("request", requests.append)
            await page.add_init_script("""Object.defineProperty(window, 'localStorage', {
                get() { throw new DOMException('Storage unavailable', 'SecurityError') }
            })""")
            await page.goto(parent)
            frame = page.frame_locator("iframe")
            root = frame.locator("html")
            await expect(frame.locator("#email")).to_be_visible()
            self.assertTrue(
                await root.evaluate("""() => {
                try { void parent.document } catch (e) { return e.name === 'SecurityError' }
                return false
            }""")
            )
            await expect(root).to_have_css("color-scheme", "dark")
            await expect(frame.locator("#settingsNav")).to_have_css(
                "transition-duration", "0s"
            )
            await frame.locator("#theme").select_option("light")
            await expect(root).to_have_css("color-scheme", "light")
            await frame.locator("#price_ct").fill("12,5")
            await frame.locator("#base_eur").fill("4,25")
            await frame.locator("#tariff [type=submit]").click()
            await expect(frame.locator("#removePrice")).to_be_visible()
            await page.reload()
            await expect(frame.locator("#base_eur")).to_have_value("4,25")
            await expect(root).to_have_css("color-scheme", "dark")
            self.assertFalse(errors)
            assets = {
                url + name for name in ("app.js", "chart.js", "style.css", "chart.css")
            }
            urls = {request.url for request in requests}
            self.assertIn(url + "api", urls)
            self.assertFalse(assets - urls)
            self.assertTrue(all(u == parent or u.startswith(url) for u in urls))
            for request in requests:
                if request.url in assets:
                    response = await request.response()
                    self.assertIsNotNone(response, request.url)
                    self.assertEqual(response.status, 200, request.url)
                    self.assertIsNone(await response.finished(), request.url)
                    self.assertIsNone(request.failure, request.url)
            await browser.close()
