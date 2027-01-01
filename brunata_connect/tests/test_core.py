import unittest
from datetime import date, datetime
from decimal import Decimal
from tempfile import TemporaryDirectory
from unittest.mock import patch
from zoneinfo import ZoneInfo

from aiohttp.test_utils import AioHTTPTestCase
from aiohttp.web import HTTPConflict

from app import monthly, portal
from app.model import DEFAULT, Store, previous, schedule, settings
from app.server import Connect, create


def berlin(value):
    return datetime.fromisoformat(value).replace(tzinfo=ZoneInfo("Europe/Berlin"))


class Core(unittest.TestCase):
    def setUp(self):
        self.db = Store(":memory:")
        self.addCleanup(self.db.conn.close)
        self.db.put(login={"email": "demo"}, since=berlin("2026-01-01").timestamp())

    def test_numbers(self):
        self.assertEqual(monthly.number("1.234,56 kWh*"), Decimal("1234.56"))
        self.assertEqual(monthly.number(0), 0)
        self.assertIsNone(monthly.number("–"))
        for bad in ["12.34", "abc", "1\u200b2", -1, float("nan")]:
            with self.assertRaises(monthly.FormatError):
                monthly.number(bad)

    def test_year(self):
        self.assertEqual(previous(date(2027, 1, 1)), "2026-12")
        db = self.db
        db.save({("2024-02", False): 2, ("2024-03", True): 9}, "at", "manual")
        p = db.payload(date(2024, 4, 1))
        self.assertEqual(p["through"], "2024-02-29")
        self.assertIsNone(p["year_to_date"])
        self.assertNotIn("2024-03", p["monthly_kwh"])

    def test_sensor_rounds_half_up_without_negative_zero(self):
        for value, prior, expected in (
            ("201", 160, 25.63), ("119", 160, -25.63),
            ("100.005", 100, 0.01), ("99.995", 100, -0.01),
            ("100.001", 100, 0.0), ("99.999", 100, 0.0),
            ("100", 100, 0.0), ("100", 0, None),
        ):
            with self.subTest(value=value, prior=prior):
                self.db.save({("2026-01", False): Decimal(value),
                              ("2025-01", False): prior}, "at", "manual")
                data = self.db.payload(date(2026, 2, 1))
                self.assertEqual(data["year_to_date"], float(value))
                self.assertEqual(data["change_percent"], expected)
                self.assertNotEqual(str(data["change_percent"]), "-0.0")

    def test_corrections_and_restart(self):
        with TemporaryDirectory() as tmp:
            path = tmp + "/db"
            db = Store(path)
            for v in [10, 10, 9]:
                db.save(
                    {
                        ("2026-01", False): v,
                        ("2025-01", False): 10,
                        **{(f"2026-{i:02}", True): 1 for i in range(2, 13)},
                    },
                    "at",
                    "auto",
                )
            db.conn.close()
            db = Store(path)
            self.addCleanup(db.conn.close)
            p = db.payload(date(2026, 3, 1))
            self.assertEqual(p["monthly_kwh"], {"2025-01": 10, "2026-01": 9})
            self.assertEqual(
                (p["year_to_date"], p["change_percent"], p["forecast_2026"]),
                (9, -10, 20),
            )
            self.assertEqual(p["forecast_december"], 1)
            db.save({("2026-02", False): 0}, "later", "auto")
            self.assertNotIn("2026-02", db.months(True))
            self.assertEqual(db.payload(date(2026, 3, 1))["last_month"], 0)

    def test_schedule(self):
        db = self.db
        self.assertEqual(
            schedule(db, berlin("2026-01-15"))[0], berlin("2026-01-16T06:00")
        )
        self.assertEqual(schedule(db, berlin("2026-01-19"))[1], "2026-01-regular")
        db.put(last_attempt=berlin("2026-01-19").timestamp())
        self.assertEqual(schedule(db, berlin("2026-01-20"))[1], "2026-01-check")
        db.save({("2025-12", False): 0}, "at", "auto")
        self.assertEqual(schedule(db, berlin("2026-01-26"))[1], "2026-02-regular")
        db.put(last_attempt=berlin("2026-06-30").timestamp())
        self.assertEqual(
            schedule(db, berlin("2026-07-01"))[0].utcoffset().total_seconds(), 7200
        )
        db.put(blocked=True)
        self.assertIsNone(schedule(db, berlin("2026-07-17")))
        with self.assertRaises(ValueError):
            settings(dict(DEFAULT, regular=27))

    def test_reboot_and_control(self):
        db = self.db
        db.put(last_attempt=berlin("2026-03-16T06:05").timestamp())
        self.assertEqual(schedule(db, berlin("2026-03-29"))[1], "2026-03-check")
        db.put(last_attempt=berlin("2026-03-29").timestamp())
        self.assertEqual(schedule(db, berlin("2026-03-30"))[1], "2026-04-regular")
        db.put(settings=dict(DEFAULT, enabled=False))
        self.assertIsNone(schedule(db, berlin("2026-04-30")))


class API(AioHTTPTestCase):
    async def get_application(self):
        return create(":memory:", "127.0.0.1", False)

    async def test_csrf(self):
        r = await self.client.post("/api", json={"action": "delete"})
        self.assertEqual(r.status, 403)
        token = (await (await self.client.get("/api")).json())["csrf"]
        r = await self.client.post(
            "/api",
            headers={"X-CSRF": token},
            json={"action": "save", "email": "example", "password": "test-secret"},
        )
        self.assertEqual(r.status, 200)
        self.assertNotIn("test-secret", await r.text())

    async def test_auth(self):
        app = Connect(":memory:")
        self.addCleanup(app.db.conn.close)
        login = {"email": "demo", "password": "hidden"}
        app.db.put(login=login)
        with patch("app.portal.fetch", side_effect=portal.AuthError("hidden")):
            app.start("auto", login, "slot")
            with self.assertRaises(HTTPConflict):
                app.start("manual", login)
            await app.job
        self.assertTrue(app.db.get("blocked"))
        self.assertNotIn("hidden", str(app.status()))
        with patch("app.portal.fetch", side_effect=TimeoutError()):
            with self.assertRaises(HTTPConflict):
                app.start("auto", login, "slot")
                await app.job

    async def test_technical_retry_budget(self):
        app = Connect(":memory:")
        self.addCleanup(app.db.conn.close)
        login = {"email": "demo", "password": "hidden"}
        app.db.put(login=login)
        with patch("app.portal.fetch", side_effect=TimeoutError()):
            for n in range(3):
                app.start("auto", login, "slot", n)
                await app.job
                self.assertEqual(bool(app.db.get("retry")), n < 2)
