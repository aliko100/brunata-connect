"""Verify HTTP paths, access and persisted settings under an Ingress session prefix."""

from unittest.mock import patch

from aiohttp import web
from aiohttp.test_utils import AioHTTPTestCase

from app.model import DEFAULT, Store
from app.server import create
from tests.smoke import check_page, read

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

    async def test_session_page_loads_only_relative_assets(self):
        await check_page(self.client, PREFIX)
        status = await read(self.client, PREFIX + "api", "application/json")
        self.assertEqual(status["setup"], "login")
        for path in ("/api", "/app.js", "/api/hassio_ingress/other-session/api"):
            with self.subTest(path=path):
                response = await self.client.get(path, allow_redirects=False)
                self.assertEqual(response.status, 404)

    async def test_returning_user_can_save_tariff_under_prefix_with_csrf(self):
        self.store.put(settings=dict(DEFAULT, enabled=False))
        route = PREFIX + "api"
        initial = await read(self.client, route, "application/json")
        self.assertFalse(initial["email"])
        body = {"action": "tariff", "tariff": {"price_ct": "12,5", "base_eur": "4,25"}}
        denied = await self.client.post(route, json=body, allow_redirects=False)
        self.assertEqual(denied.status, 403)
        self.assertIsNone(self.store.get("tariff"))
        saved = await self.client.post(
            route, json=body, headers={"X-CSRF": initial["csrf"]}, allow_redirects=False
        )
        self.assertEqual(saved.status, 200)
        reloaded = await read(self.client, route, "application/json")
        self.assertEqual(reloaded["tariff"], {"price_ct": "12.5", "base_eur": "4.25"})
        self.assertFalse(reloaded["settings"]["enabled"])
