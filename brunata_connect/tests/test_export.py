"""Verify the download as an Ingress user and as an untrusted device reader."""

import csv
from datetime import UTC, datetime
from unittest.mock import PropertyMock, patch

from aiohttp import web
from aiohttp.test_utils import AioHTTPTestCase

from app.server import Connect, create

PREFIX = "/api/hassio_ingress/session/"
RANGE = {"start": "2025-12", "end": "2026-04", "include_costs": False}


class Export(AioHTTPTestCase):
    async def get_application(self):
        self.enterContext(patch("app.server.now", return_value=datetime(2026, 4, 1, tzinfo=UTC)))
        self.service = Connect(":memory:")
        self.db = self.service.db
        self.db.put(
            login={"email": "private@example.org", "password": "no-export"},
            device_token="not-in-the-export",
            tariff={"price_ct": "12.5", "base_eur": "4.25"},
            tariff_changes={"2026-01": {"price_ct": "0.5", "base_eur": "0"}},
            payments={"2025-12": "0", "2026-02": "25.50", "2026-04": "4"},
        )
        self.db.save({
            ("2025-12", False): 0, ("2025-12", True): 888,
            ("2026-01", False): 1, ("2026-02", True): "0.00000123",
            ("2026-04", False): 888,
        }, "2026-04-01T10:00:00+02:00", "history")
        app = web.Application()
        with patch("app.server.Connect", return_value=self.service):
            app.add_subapp(PREFIX, create(":memory:", "127.0.0.1", False))
        return app

    async def export(self, expected=200, **changes):
        request = {**RANGE, **changes}
        response = await self.client.post(
            PREFIX + "export.csv", json=request, headers={"X-CSRF": self.service.token}
        )
        body = await response.read()
        self.assertEqual(response.status, expected, body)
        if expected != 200:
            self.assertNotIn("Content-Disposition", response.headers)
            return
        self.assertEqual(response.content_type, "text/csv")
        self.assertEqual(response.headers["Cache-Control"], "no-store")
        self.assertTrue(body.startswith(b"\xef\xbb\xbf"))
        self.assertIn("attachment", response.headers["Content-Disposition"])
        for month in (request["start"], request["end"]):
            self.assertIn(month, response.headers["Content-Disposition"])
        return list(csv.reader(body.decode("utf-8-sig").splitlines(), delimiter=";"))

    async def test_no_financial_fields_by_default_and_no_future_actual(self):
        self.assertEqual(await self.export(), [
            ["Monat", "Status", "Verbrauch (kWh)"],
            ["2025-12", "Messwert", "0"],
            ["2026-01", "Messwert", "1"],
            ["2026-02", "Prognose", "0,00000123"],
            ["2026-03", "Fehlt", ""],
            ["2026-04", "Offen", ""],
        ])

    async def test_opt_in_costs_follow_tariff_and_keep_paid_zero_and_unknown_distinct(self):
        rows = await self.export(include_costs=True)
        self.assertEqual(rows[0][3:], ["Geschätzte Kosten (EUR)", "Gezahlter Abschlag (EUR)"])
        self.assertEqual([r[3:] for r in rows[1:]], [
            ["4,25", "0,00"], ["0,01", ""], ["", "25,50"], ["", ""], ["", "4,00"],
        ])
        self.assertEqual(
            (await self.export(start="2026-01", end="2026-01", include_costs=True))[1],
            ["2026-01", "Messwert", "1", "0,01", ""],
        )
        self.db.put(tariff=None, tariff_changes={})
        self.assertEqual((await self.export(include_costs=True))[1][3:], ["", "0,00"])

    async def test_closed_interval_requires_at_least_one_value_and_valid_calendar(self):
        self.assertEqual(len(await self.export(start="2016-05")), 121)
        for changes in (
            {"start": "2016-04"}, {"start": "2026-03"}, {"start": "2027-01"},
            {"start": "2026-00"}, {"end": "2026-13"}, {"start": "2026-1"},
            {"start": "2026-01\n"}, {"start": 2}, {"end": None}, {"end": "2100-04"},
            {"include_costs": 1}, {"include_costs": "false"}, {"extra": True},
        ):
            with self.subTest(changes=changes):
                await self.export(expected=400, **changes)
        self.db.put(calendar_version=0)
        await self.export(expected=409)

    async def test_rejects_wrong_method_missing_csrf_and_non_ingress(self):
        path = PREFIX + "export.csv"
        self.assertEqual((await self.client.get(path)).status, 405)
        self.assertEqual((await self.client.post(path, json=RANGE)).status, 403)
        self.assertEqual((await self.client.post(
            path, data="{}", headers={"X-CSRF": self.service.token}
        )).status, 403)
        headers = {"Authorization": "Bearer not-in-the-export", "X-CSRF": self.service.token}
        for address, expected in (("127.0.0.1", 200), ("192.0.2.1", 403)):
            with patch.object(web.Request, "remote", new_callable=PropertyMock, return_value=address):
                response = await self.client.post(path, json=RANGE, headers=headers)
                self.assertEqual(response.status, expected, await response.text())
