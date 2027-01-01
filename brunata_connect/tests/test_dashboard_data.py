"""Only the explicit authenticated dashboard view may carry chart data."""

from datetime import UTC, datetime
from unittest.mock import patch

from aiohttp.test_utils import AioHTTPTestCase

from app.server import Connect, create

ROUTE = "/device/v1"
KEY = "a" * 32
HEADERS = {"Authorization": f"Bearer {KEY}"}


class DashboardData(AioHTTPTestCase):
    async def get_application(self):
        self.service = Connect(":memory:")
        db = self.service.db
        db.put(
            login={"email": "private@example.org", "password": "do-not-export"},
            tariff={"price_ct": "12.5", "base_eur": "4.25"},
            device_token=KEY,
        )
        self.enterContext(
            patch("app.server.now", return_value=datetime(2026, 3, 16, tzinfo=UTC))
        )
        with patch("app.server.Connect", return_value=self.service):
            return create(":memory:", "192.0.2.1", False)

    async def dashboard(self):
        result = await self.client.get(ROUTE + "?view=dashboard", headers=HEADERS)
        self.assertEqual(result.status, 200)
        return (await result.json())["dashboard"]

    async def test_dashboard_requires_the_current_read_key(self):
        for headers in ({}, {"Authorization": "Bearer old"}):
            result = await self.client.get(ROUTE + "?view=dashboard", headers=headers)
            self.assertEqual(result.status, 401)
        self.assertEqual((await self.client.get("/api", headers=HEADERS)).status, 403)
        self.service.db.put(device_token=None)
        result = await self.client.get(ROUTE + "?view=dashboard", headers=HEADERS)
        self.assertEqual(result.status, 401)

    async def test_weather_only_exposes_degree_days_for_measured_months(self):
        db = self.service.db
        self.assertIsNone((await self.dashboard()).get("weather"))
        db.save({("2026-01", False): 12, ("2026-02", False): 0}, "2026-03-16", "manual")
        db.put(weather={
            "id": "45678", "name": "Private Station", "updated_at": "2026-03-02T00:00:00+00:00",
            "months": {
                "2026-01": {"value": 415.7}, "2026-02": {"value": 0},
                "2026-03": {"value": 100}, "2025-01": {"value": 200},
            },
        })
        self.assertNotIn("weather", await (await self.client.get(ROUTE, headers=HEADERS)).json())
        self.assertEqual((await self.dashboard())["weather"], {
            "source": "DWD CDC", "method": "VDI 3807 20/15", "status": "ok",
            "updated_at": "2026-03-02T00:00:00+00:00",
            "monthly_degree_days": {"2026-01": 415.7, "2026-02": 0},
        })
        db.put(calendar_version=0)
        self.assertIsNone((await self.dashboard()).get("weather"))

    async def test_explicit_view_has_no_tariff_or_credentials_and_honors_cutoff(self):
        self.service.db.save(
            {
                ("2024-12", False): 12,
                ("2026-01", False): 125,
                ("2026-02", False): 0,
                ("2026-03", False): 88,
                ("2026-04", True): 16,
            },
            "2026-03-16T07:00:00+00:00",
            "history",
        )
        self.service.db.put(sync_error="internal details")
        normal = await self.client.get(ROUTE, headers=HEADERS)
        self.assertNotIn("dashboard", await normal.json())
        data = await self.dashboard()
        self.assertEqual(
            data["monthly_kwh"], {"2024-12": 12, "2026-01": 125, "2026-02": 0}
        )
        self.assertEqual(data["forecast_kwh"], {"2026-04": 16})
        self.assertEqual(data["target"], "2026-02")
        self.assertEqual(data["cost_month_eur"], "4.25")
        self.assertEqual(data["cost_ytd_eur"], "24.13")
        self.assertEqual(data["sync_state"], "error")
        for private in (
            KEY,
            "example.org",
            "do-not-export",
            "internal details",
            "price_ct",
            "base_eur",
            "csrf",
        ):
            self.assertNotIn(private, str(data))

    async def test_empty_incomplete_and_repair_never_pretend_to_be_complete(self):
        data = await self.dashboard()
        self.assertEqual(data["monthly_kwh"], {})
        self.assertIsNone(data["cost_ytd_eur"])
        self.service.db.save(
            {("2026-02", False): 4, ("2026-01", True): 100},
            "2026-03-16T07:00:00+00:00",
            "history",
        )
        self.service.busy = True
        data = await self.dashboard()
        self.assertIsNone(data["cost_ytd_eur"])
        self.assertEqual(data["sync_state"], "busy")
        self.service.busy = False
        self.service.db.put(blocked=True)
        self.assertEqual((await self.dashboard())["sync_state"], "login")
        self.service.db.put(calendar_version=0, blocked=False)
        data = await self.dashboard()
        self.assertEqual(data["sync_state"], "repair")
        self.assertEqual(data["monthly_kwh"], {})
        self.assertEqual(data["forecast_kwh"], {})

    async def test_only_aggregate_payments_for_the_displayed_period_are_shared(self):
        db = self.service.db
        db.save(
            {
                ("2026-01", False): 125,
                ("2026-02", False): 50,
                ("2026-03", True): 100,
            },
            "2026-03-16T07:00:00+00:00",
            "history",
        )
        db.put(
            tariff_changes={"2026-02": {"price_ct": "18.5", "base_eur": "0"}},
            payments={
                "2025-12": "298.31",
                "2026-01": "20",
                "2026-02": "0",
                "2026-03": "913.16",
            },
        )
        data = await self.dashboard()
        self.assertEqual(data["cost_month_eur"], "9.25")
        self.assertEqual(data["cost_ytd_eur"], "29.13")
        self.assertEqual(
            data["billing"],
            {
                "start": "2026-01",
                "end": "2026-02",
                "paid_eur": "20.00",
                "balance_eur": "9.13",
                "payment_gaps": 0,
                "price_gaps": 0,
                "reading_gaps": 0,
            },
        )
        for private in (
            "payments",
            "price_ct",
            "tariff",
            "base_eur",
            "913.16",
            "298.31",
        ):
            self.assertNotIn(private, str(data))
        db.put(payments={"2026-01": "35"})
        partial = (await self.dashboard())["billing"]
        self.assertIsNone(partial["paid_eur"])
        self.assertIsNone(partial["balance_eur"])
        self.assertEqual(partial["payment_gaps"], 1)
        db.put(payments={"2026-01": "35", "2026-02": "0"})
        self.assertEqual((await self.dashboard())["billing"]["balance_eur"], "-5.87")
        db.put(tariff=None)
        missing = await self.dashboard()
        self.assertIsNone(missing["cost_ytd_eur"])
        self.assertIsNone(missing["billing"]["balance_eur"])
        self.assertEqual(missing["billing"]["price_gaps"], 1)
        self.assertEqual(missing["billing"]["paid_eur"], "35.00")
        db.put(tariff_changes={}, payments={})
        self.assertIsNone((await self.dashboard())["billing"])
