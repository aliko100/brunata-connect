"""Only explicit, protected Ingress actions can select a DWD station."""

import asyncio
from datetime import UTC, datetime
from unittest import IsolatedAsyncioTestCase
from unittest.mock import patch

from aiohttp import ClientSession
from aiohttp.test_utils import AioHTTPTestCase, TestClient, TestServer

from app.server import Connect, create
from app.weather import WeatherUnavailable
from tests.preview import local_app

NOW = datetime(2026, 3, 5, tzinfo=UTC)
STATIONS = {"00001": ("Test West", 350), "00002": ("Test Ost", 0)}


class WeatherAPI(AioHTTPTestCase):
    async def get_application(self):
        self.enterContext(patch("app.server.now", return_value=NOW))
        self.download = self.enterContext(patch("app.weather._download", return_value=STATIONS))
        self.service = Connect(":memory:")
        self.db = self.service.db
        self.db.save({("2026-02", False): 12}, NOW.isoformat(), "manual")
        self.csrf = {"X-CSRF": self.service.token}
        with patch("app.server.Connect", return_value=self.service):
            return create(":memory:", "127.0.0.1", False)

    async def action(self, action, expected=200, **values):
        resp = await self.client.post(
            "/api", headers=self.csrf, json={"action": action, **values},
        )
        self.assertEqual(resp.status, expected, await resp.text())
        if expected == 200:
            return await resp.json()

    async def lookup(self):
        resp = await self.client.post("/weather/stations", headers=self.csrf, json={})
        self.assertEqual(resp.status, 200)
        return (await resp.json())["stations"]

    async def result(self):
        async with asyncio.timeout(2):
            while (await self.status())["weather"]["status"] == "pending":
                await asyncio.sleep(0)
        return (await self.status())["weather"]

    async def status(self):
        return await (await self.client.get("/api")).json()

    async def test_no_download_without_consent_or_csrf(self):
        self.assertIsNone((await self.status())["weather"])
        await self.action("weather", 400, station_id="00001")
        await self.action("weather_refresh", 400)
        for endpoint in ("/weather/stations", "/api"):
            response = await self.client.post(endpoint, json={"action": "weather"})
            self.assertEqual(response.status, 403)
        response = await self.client.post("/weather/stations", json={"url": "invalid"}, headers=self.csrf)
        self.assertEqual(response.status, 400)
        with patch("app.server.Connect", return_value=self.service):
            foreign = create(":memory:", "192.0.2.1", False)
        async with TestClient(TestServer(foreign)) as client:
            response = await client.post("/weather/stations", json={}, headers=self.csrf)
            self.assertEqual(response.status, 403)
        self.download.assert_not_awaited()

    async def test_search_select_refresh_disable_and_reset_never_change_costs_or_readings(self):
        self.db.put(tariff={"price_ct": "10", "base_eur": "2"})
        before = await self.status()
        self.assertEqual(await self.lookup(), [
            {"id": "00002", "name": "Test Ost"}, {"id": "00001", "name": "Test West"}
        ])
        self.assertIsNone((await self.status())["weather"])
        await self.action("weather", station_id="00001")
        self.assertEqual((await self.result())["monthly_degree_days"], {"2026-02": 350})
        self.download.return_value = {"00001": ("Test West", 400)}
        await self.action("weather_refresh")
        self.assertEqual((await self.result())["monthly_degree_days"], {"2026-02": 400})
        await self.action("weather", 400, station_id="12345")
        self.assertEqual((await self.result())["station_name"], "Test West")
        after = await self.status()
        for key in ("data", "cost_month_eur", "last", "sync_error", "forecast_kwh"):
            self.assertEqual(after[key], before[key])
        self.assertIsNone((await self.action("weather", station_id=None))["weather"])
        self.assertIsNone(self.db.get("weather"))
        await self.lookup()
        await self.action("weather", station_id="00001")
        self.assertIsNone((await self.action("reset"))["weather"])
        await self.action("weather", 400, station_id="00001")

    async def test_error_is_neutral_and_keeps_good_cache_and_portal_state(self):
        await self.lookup()
        await self.action("weather", station_id="00002")
        initial = await self.result()
        self.download.side_effect = WeatherUnavailable("private error")
        response = await self.client.post("/weather/stations", json={}, headers=self.csrf)
        self.assertEqual(response.status, 503)
        self.assertNotIn("private", await response.text())
        await self.action("weather_refresh")
        self.assertEqual(await self.result(), {**initial, "status": "partial"})
        self.assertEqual((await self.status())["errors"], [])

    def block_catalog(self):
        started = asyncio.Event()

        async def blocked(*args):
            started.set()
            await asyncio.Future()

        self.download.side_effect = blocked
        return started

    async def test_reset_interrupts_station_search_with_neutral_503(self):
        await self.lookup()
        await self.action("weather", station_id="00001")
        await self.result()
        started = self.block_catalog()
        async with asyncio.timeout(2):
            search = asyncio.create_task(
                self.client.post("/weather/stations", json={}, headers=self.csrf)
            )
            await started.wait()
            self.assertIsNone((await self.action("reset"))["weather"])
            response = await search
        self.assertEqual(response.status, 503)
        self.assertEqual(
            await response.text(),
            "Die DWD-Stationen sind derzeit nicht verfügbar. Versuche es später erneut.",
        )
        await self.action("weather", 400, station_id="00001")
        self.assertIsNone((await self.status())["weather"])

    async def test_station_search_propagates_handler_cancellation(self):
        started = self.block_catalog()
        with patch.object(self.service, "read_request", return_value={}):
            async with asyncio.timeout(2):
                handler = asyncio.create_task(self.service.stations(None))
                await started.wait()
                handler.cancel()
                with self.assertRaises(asyncio.CancelledError):
                    await handler

    async def test_scheduled_refresh_is_independent_of_portal_login(self):
        self.db.put(weather={"id":"00001", "name":"Test West", "updated_at":None, "months":{}})
        task = asyncio.create_task(self.service.timer())
        try:
            async with asyncio.timeout(1):
                while not self.download.await_count:
                    await asyncio.sleep(0.01)
            self.assertEqual((await self.result())["monthly_degree_days"], {"2026-02": 350})
        finally:
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)


class WeatherPreview(IsolatedAsyncioTestCase):
    async def test_weather_preview_never_needs_network_data(self):
        for case in ("dashboard", "weather", "weather-partial"):
            with self.subTest(case=case), patch(
                "app.weather._download", side_effect=AssertionError("External request")
            ) as download:
                async with local_app(case) as url, ClientSession() as client:
                    state = await (await client.get(url / "api")).json()
                    if case == "dashboard":
                        self.assertIsNone(state["weather"])
                    else:
                        weather = state["weather"]
                        expected = "ok" if case == "weather" else "partial"
                        self.assertEqual(weather["status"], expected)
                        self.assertEqual(weather["monthly_degree_days"]["2026-07"], 0)
                        self.assertNotIn("2026-12", weather["monthly_degree_days"])
                    response = await client.post(
                        url / "weather/stations", headers={"X-CSRF": state["csrf"]}, json={},
                    )
                    self.assertEqual(response.status, 200)
                    self.assertEqual(len((await response.json())["stations"]), 2)
                    download.assert_not_awaited()
