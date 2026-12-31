from datetime import UTC, datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from aiohttp.test_utils import AioHTTPTestCase

from app import portal
from app.server import Connect, create

TARIFF = {"price_ct": "12,5", "base_eur": "4,25"}
LOGIN = {"email": "demo@example.org", "password": "secret"}


class Dashboard(AioHTTPTestCase):
    async def get_application(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "db"
        self.clock = self.enterContext(patch("app.server.now"))
        self.clock.return_value = datetime(2026, 6, 1, tzinfo=UTC)
        app = create(self.path, "127.0.0.1", False)
        self.service = Connect(self.path)
        self.addCleanup(self.service.db.conn.close)
        return app

    async def status(self):
        return await (await self.client.get("/api")).json()

    async def post(self, action, expected=200, **values):
        token = (await self.status())["csrf"]
        response = await self.client.post(
            "/api", headers={"X-CSRF": token}, json={"action": action, **values}
        )
        self.assertEqual(response.status, expected, await response.text())
        return await response.json() if expected == 200 else await response.text()

    def save(self, data):
        self.service.db.save(data, self.clock.return_value.isoformat(), "manual")

    async def test_tariff(self):
        self.save({("2026-01", False): 100, ("2026-02", False): 50})
        status = await self.status()
        self.assertIn("tariff", status)
        self.assertIsNone(status["tariff"])
        self.assertIsNone(status["cost_month_eur"])
        self.assertIsNone(status["cost_ytd_eur"])
        status = await self.post("tariff", tariff=TARIFF)
        self.assertEqual(status["cost_month_eur"], "10.50")
        self.assertEqual(status["cost_ytd_eur"], "27.25")
        self.save({("2026-03", True): 50, ("2026-04", False): 0})
        status = await self.status()
        self.assertEqual(status["cost_month_eur"], "4.25")
        self.assertIsNone(status["cost_ytd_eur"])

    async def test_round_once_half_up(self):
        self.save({("2026-01", False): 1, ("2026-02", False): 1})
        status = await self.post("tariff", tariff={"price_ct": "0.5000", "base_eur": "0"})
        self.assertEqual(status["cost_month_eur"], "0.01")
        self.assertEqual(status["cost_ytd_eur"], "0.01")
        status = await self.post("tariff", tariff={"price_ct": "0", "base_eur": "0"})
        self.assertEqual(status["cost_ytd_eur"], "0.00")

    async def test_tariff_lifetime(self):
        await self.post("save", **LOGIN)
        status = await self.post("tariff", tariff=TARIFF)
        self.assertIsNone(status["cost_month_eur"])
        self.assertIsNone(status["cost_ytd_eur"])
        saved = {"price_ct": "12.5", "base_eur": "4.25"}
        reopened = Connect(self.path)
        self.addCleanup(reopened.db.conn.close)
        self.assertEqual(reopened.status()["tariff"], saved)
        self.assertEqual((await self.post("delete"))["tariff"], saved)
        self.assertIsNone((await self.post("tariff", tariff=None))["tariff"])
        await self.post("tariff", tariff=TARIFF)
        self.assertIsNone((await self.post("reset"))["tariff"])

    async def test_invalid_tariff_preserves_existing_prices(self):
        saved = {"price_ct": "999999.9999", "base_eur": "999999.99"}
        await self.post("tariff", tariff=saved)
        await self.post("tariff", expected=400)
        for bad in (
            {}, [], {"price_ct": "1"}, {"base_eur": "1"},
            dict(TARIFF, base_eur="1.001"), dict(TARIFF, base_eur="1234567"),
            *(dict(TARIFF, price_ct=v) for v in (
                "", "1.2,3", "1e2", "1.00001", "-1", "NaN", "1000000", None, True, 1,
            )),
        ):
            with self.subTest(bad=bad):
                message = await self.post("tariff", expected=400, tariff=bad)
                self.assertIn("preis", message.lower())
                self.assertEqual((await self.status())["tariff"], saved)

    async def test_tariff_requires_csrf(self):
        response = await self.client.post("/api", json={"action": "tariff", "tariff": TARIFF})
        self.assertEqual(response.status, 403)

    async def test_january_and_forecast_precedence(self):
        self.clock.return_value = datetime(2026, 12, 31, 23, 30, tzinfo=UTC)
        self.save({
            **{(f"2026-{i:02}", False): 1 for i in range(1, 13)},
            ("2026-12", True): 99, ("2027-01", False): 50, ("2027-02", True): 0,
        })
        status = await self.status()
        self.assertEqual(status["target"], "2026-12")
        self.assertEqual(status["data"]["last_month_period"], "2026-12")
        self.assertIn("forecast_kwh", status)
        self.assertEqual(status["forecast_kwh"], {"2027-02": 0})
        status = await self.post("tariff", tariff=TARIFF)
        self.assertEqual(status["cost_ytd_eur"], "52.50")
        self.assertNotIn("tariff", self.service.payload())
        self.assertNotIn("cost_ytd_eur", self.service.payload())

    async def test_repair_hides_readings_and_costs(self):
        self.save({("2026-01", False): 3, ("2026-02", True): 1})
        self.service.db.put(calendar_version=0)
        status = await self.status()
        self.assertIn("needs_repair", status)
        self.assertTrue(status["needs_repair"])
        status = await self.post("tariff", tariff=TARIFF)
        self.assertIsNone(status["data"])
        self.assertEqual(status["forecast_kwh"], {})
        self.assertIsNone(status["cost_ytd_eur"])
        self.assertIsNone(status["cost_month_eur"])

    async def test_only_data_import_changes_sync_error(self):
        service = self.service
        service.db.put(login=LOGIN)
        with patch("app.portal.fetch", side_effect=TimeoutError("secret")):
            await service.sync("manual", LOGIN)
        status = await self.status()
        self.assertIn("sync_error", status)
        error = status["sync_error"]
        self.assertTrue(error)
        self.assertNotIn("secret", error)
        service.log("MQTT")
        self.assertEqual((await self.post("tariff", tariff=TARIFF))["sync_error"], error)
        with patch("app.portal.fetch", return_value={("2026-01", False): 100}):
            await service.sync("test", LOGIN)
            self.assertEqual((await self.status())["sync_error"], error)
            await service.sync("history", LOGIN)
        status = await self.status()
        self.assertIsNone(status["sync_error"])
        self.assertTrue(status["errors"])
        self.assertEqual(status["data"]["last_month_period"], "2026-01")

    async def test_test_login_does_not_block_saved_login(self):
        self.service.db.put(login=LOGIN)
        with patch("app.portal.fetch", side_effect=portal.AuthError("secret")):
            await self.service.sync("test", dict(LOGIN, password="other"))
            status = await self.status()
            self.assertFalse(status["blocked"])
            self.assertIsNone(status["sync_error"])
            await self.service.sync("auto", LOGIN)
        status = await self.status()
        self.assertTrue(status["blocked"])
        self.assertTrue(status["sync_error"])
        self.assertNotIn("secret", str(status))

    async def test_format_failure(self):
        with patch("app.portal.fetch", return_value={("2026-01", True): 1}):
            await self.service.sync("manual", LOGIN)
        status = await self.status()
        self.assertIn("sync_error", status)
        self.assertIn("Ist-Wert", status["sync_error"])

    async def test_chart_assets_only(self):
        with patch("app.server.STATIC", self.path.parent):
            for name in ("chart.js", "chart.css", "private.js"):
                (self.path.parent / name).write_text("fixture")
                response = await self.client.get("/" + name)
                self.assertEqual(response.status, 404 if name == "private.js" else 200)
                await response.read()

    async def test_cancelled_retry_keeps_only_error_cause(self):
        self.service.db.put(login=LOGIN)
        with patch("app.portal.fetch", side_effect=TimeoutError()):
            self.service.start("auto", LOGIN, "2026-06-regular")
            await self.service.job
        pending = await self.status()
        self.assertIn("Wiederholung", pending["sync_error"])
        saved = await self.post("schedule", settings=dict(pending["settings"], enabled=False))
        self.assertIsNone(saved["next"])
        self.assertIn("Abruffehler", saved["sync_error"])
        self.assertNotIn("Wiederholung", saved["sync_error"])
        with patch("app.portal.fetch", return_value={("2026-01", False): 12}):
            await self.service.sync("manual", LOGIN)
        self.assertIsNone((await self.status())["sync_error"])

    async def test_timezone_change_restores_forecast_for_open_month(self):
        self.clock.return_value = datetime(2026, 5, 31, 23, 30, tzinfo=UTC)
        self.save({("2026-04", False): 1, ("2026-05", False): 2, ("2026-05", True): 3})
        berlin = await self.status()
        self.assertEqual(berlin["target"], "2026-05")
        self.assertEqual(berlin["forecast_kwh"], {})
        utc = await self.post("schedule", settings=dict(berlin["settings"], zone="UTC"))
        self.assertEqual(utc["data"]["monthly_kwh"], {"2026-04": 1})
        self.assertEqual(utc["forecast_kwh"], {"2026-05": 3})

    async def test_reset_import_then_reopen_keeps_current_calendar(self):
        await self.post("save", **LOGIN)
        self.save({("2025-01", False): 999, ("2025-02", True): 90})
        self.service.log("fixture")
        await self.post("output", output="device")
        await self.post("pair")
        await self.post("reset", expected=400)
        await self.post("delete")
        reset = await self.post("reset")
        self.assertFalse(reset["paired"])
        self.assertEqual(reset["errors"], [])
        self.assertEqual(reset["output"], "local")
        self.assertEqual(reset["forecast_kwh"], {})
        new_login = dict(LOGIN, email="second@example.org")
        await self.post("save", **new_login)
        await self.post("schedule", settings=dict(reset["settings"], enabled=False))
        await self.post("tariff", tariff=TARIFF)
        rows = {("2026-01", False): 100, ("2026-02", False): 50}
        with patch("app.portal.fetch", return_value=rows):
            await self.service.sync("history", new_login)
        reopened = Connect(self.path)
        self.addCleanup(reopened.db.conn.close)
        status = reopened.status()
        self.assertFalse(status["needs_repair"])
        self.assertIsNone(status["next"])
        self.assertEqual(status["data"]["monthly_kwh"], {"2026-01": 100, "2026-02": 50})
        self.assertEqual(status["cost_ytd_eur"], "27.25")

    async def test_reset_flag_is_ingress_only(self):
        self.save({("2026-01", False): 100})
        self.assertTrue((await self.status()).get("can_reset"))
        self.assertNotIn("can_reset", self.service.payload())
        await self.post("output", output="device")
        paired = await self.post("pair")
        response = await self.client.get(
            "/device/v1", headers={"Authorization": "Bearer " + paired["pairing_code"]}
        )
        self.assertEqual(response.status, 200)
        self.assertNotIn("can_reset", await response.json())
        self.assertFalse((await self.post("save", **LOGIN))["can_reset"])
