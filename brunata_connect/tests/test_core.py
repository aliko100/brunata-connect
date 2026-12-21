import unittest
from datetime import date, datetime
from tempfile import TemporaryDirectory
from unittest.mock import patch
from zoneinfo import ZoneInfo

from aiohttp.test_utils import AioHTTPTestCase
from aiohttp.web import HTTPConflict

from app import broker, portal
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
        self.assertEqual(portal.number("1.234,56 kWh*"), portal.Decimal("1234.56"))
        self.assertEqual(portal.number(0), 0)
        self.assertIsNone(portal.number("–"))
        for bad in ["12.34", "abc", -1, float("nan")]:
            with self.assertRaises(portal.FormatError):
                portal.number(bad)

    def test_chart(self):
        s = {
            "name": "Heizung 2026",
            "unit": "kWh",
            "points": [
                {"label": k, "value": v}
                for k, v in [
                    ("Jan", 0),
                    ("Feb", None),
                    ("März*", "12,3"),
                    ("Apr", "3*"),
                ]
            ],
        }
        self.assertEqual(
            portal.parse([s]),
            {
                ("2026-01", False): 0,
                ("2026-03", True): portal.Decimal("12.3"),
                ("2026-04", True): 3,
            },
        )
        with self.assertRaises(portal.FormatError):
            portal.parse([dict(s, name="witterungsbereinigt")])
        with self.assertRaises(portal.FormatError):
            portal.parse([s, dict(s, points=[{"label": "Jan", "value": 10}])])

    def test_year(self):
        self.assertEqual(previous(date(2027, 1, 1)), "2026-12")
        db = self.db
        db.save({("2024-02", False): 2, ("2024-03", True): 9}, "at", "manual")
        p = db.payload(date(2024, 4, 1))
        self.assertEqual(p["through"], "2024-02-29")
        self.assertIsNone(p["year_to_date"])
        self.assertNotIn("2024-03", p["monthly_kwh"])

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

    def test_mqtt(self):
        for topic, c in broker.discovery():
            self.assertEqual(c["state_topic"], "brunata_koeln/uvi/heizung")
            self.assertEqual(
                topic,
                "homeassistant/sensor/brunata_koeln/" + c["unique_id"][14:] + "/config",
            )
            self.assertEqual(c["device"]["identifiers"], ["brunata_koeln_uvi"])
            self.assertNotIn("state_class", c)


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
            for n in range(3):
                app.start("auto", login, "slot", n)
                await app.job
                self.assertEqual(bool(app.db.get("retry")), n < 2)
