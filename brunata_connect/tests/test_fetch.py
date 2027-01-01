"""Browser-free checks of the production fetch and sync paths, with synthetic data."""

import unittest
from contextlib import asynccontextmanager
from datetime import date
from decimal import Decimal
from unittest.mock import patch

from aiohttp import ClientError

from app import account, monthly_client, portal
from app.monthly import FormatError
from app.monthly_http import AuthError
from app.server import Connect


class FetchTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.login = {"email": "resident@example.invalid", "password": "dummy"}
        self.rows = {("2025-12", False): Decimal(0), ("2026-01", True): Decimal("2.5")}
        self.events = []
        self.failure = None
        self.challenge = False
        self.session = object()
        self.enterContext(patch.object(account, "resident_session", self.open_session))
        self.enterContext(patch.object(monthly_client, "fetch_months", self.months))

    @asynccontextmanager
    async def open_session(self, credentials):
        self.assertEqual(credentials(), ("resident@example.invalid", "dummy"))
        if self.challenge:
            self.events.append("challenge")
            raise account.Interactive()
        self.events.append("open")
        try:
            yield self.session
        finally:
            self.events.append("close")

    async def months(self, session, history, *, years=()):
        self.assertIs(session, self.session)
        self.events.append((history, set(years)))
        if self.failure:
            raise self.failure
        return self.rows

    async def test_history_returns_http_readings_with_zero_and_forecast(self):
        result = await portal.fetch(self.login, "history")
        self.assertEqual(result.source, "HTTP")
        self.assertEqual(dict(result), {("2025-12", False): 0, ("2026-01", True): 2.5})
        self.assertEqual(self.events, ["open", (True, set()), "close"])

    async def test_recent_passes_requested_gap_years_without_requesting_all_years(self):
        for mode in ("manual", "auto"):
            with self.subTest(mode=mode):
                self.events.clear()
                await portal.fetch(self.login, mode, years={2021, 2023})
                self.assertEqual(self.events, ["open", (False, {2021, 2023}), "close"])

    async def test_empty_result_does_not_confirm_data_access(self):
        self.rows = {}
        with self.assertRaises(FormatError) as caught:
            await portal.fetch(self.login, "test")
        self.assertEqual(caught.exception.reason, "empty")
        self.assertEqual(self.events, ["open", (False, set()), "close"])

    async def test_challenge_stops_before_monthly_requests(self):
        self.challenge = True
        with self.assertRaises(AuthError):
            await portal.fetch(self.login, "history")
        self.assertEqual(self.events, ["challenge"])

    async def test_monthly_failure_reaches_caller_after_close_without_second_login(self):
        for error in (AuthError(), FormatError("unit"), ClientError(), TimeoutError()):
            with self.subTest(error=type(error)):
                self.events.clear()
                self.failure = error
                with self.assertRaises(type(error)) as caught:
                    await portal.fetch(self.login, "auto")
                if isinstance(error, FormatError):
                    self.assertEqual(caught.exception.reason, "unit")
                self.assertEqual(self.events, ["open", (False, set()), "close"])

    def connection(self):
        app = Connect(":memory:")
        self.addCleanup(app.db.conn.close)
        app.db.put(login=self.login)
        self.enterContext(patch.object(app, "today", return_value=date(2026, 1, 16)))
        self.enterContext(patch.object(app.discovery, "start"))
        return app

    async def test_sync_discards_open_month_actuals_and_keeps_forecasts(self):
        app = self.connection()
        self.rows = {
            ("2025-12", False): Decimal(0),
            ("2026-01", False): Decimal(13),
            ("2026-02", True): Decimal(3),
        }
        await app.sync("history", self.login)
        self.assertEqual(app.db.months(False), {"2025-12": 0})
        self.assertEqual(app.db.months(True), {"2026-02": 3})

    async def test_forecast_alone_cannot_replace_the_last_successful_import(self):
        app = self.connection()
        app.db.save({("2025-10", False): 7}, "previous", "history")
        self.rows = {("2026-01", True): Decimal(3)}
        await app.sync("manual", self.login)
        self.assertEqual(self.events, ["open", (False, {2025}), "close"])
        self.assertEqual(app.db.get("sync_date"), "previous")
        self.assertEqual(app.db.months(False), {"2025-10": 7})
        self.assertEqual(app.db.months(True), {})
        self.assertEqual(app.db.get("sync_error"), str(FormatError("actual")))

    async def test_expired_session_blocks_scheduled_password_retry(self):
        app = self.connection()
        self.failure = AuthError()
        app.start("auto", self.login, "scheduled")
        await app.job
        self.assertTrue(app.db.get("blocked"))
        self.assertIsNone(app.db.get("retry"))
        self.assertEqual(self.events.count("open"), 1)
        self.assertEqual(self.events[-1], "close")
