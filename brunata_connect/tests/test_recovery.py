"""Automatic imports across failures and restarts, using only local sessions."""

import asyncio
import sqlite3
import unittest
from datetime import UTC, datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from aiohttp.test_utils import make_mocked_request

from app import account, monthly_client
from app.model import DEFAULT, schedule
from app.server import Connect, create

LOGIN = {"email": "test@example.invalid", "password": "dummy"}
NOW = datetime(2026, 6, 16, 8, tzinfo=UTC)
KEY = "2026-06-regular"


class Recovery(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        transport = self.enterContext(
            patch.object(account.ClientSession, "_request", side_effect=AssertionError)
        )
        self.addCleanup(transport.assert_not_called)
        self.path = Path(self.enterContext(TemporaryDirectory())) / "connect.sqlite"
        self.clock = self.enterContext(patch("app.server.now", return_value=NOW))
        self.settings = dict(DEFAULT, time="09:15")
        self.tariff = {"price_ct": "9", "base_eur": "3"}
        self.app = self.open_app()
        self.app.db.put(login=LOGIN, settings=self.settings, tariff=self.tariff)
        self.app.db.save({("2026-04", False): 12}, "previous", "history")
        self.enterContext(patch.object(account, "_preflight", return_value=("form", "")))
        self.enterContext(patch.object(account, "_start", return_value=None))

    def open_app(self):
        app = Connect(self.path)
        self.addCleanup(app.db.conn.close)
        self.addAsyncCleanup(self.stop_job, app)
        return app

    async def stop_job(self, app):
        if app.job and not app.job.done():
            app.job.cancel()
            await asyncio.gather(app.job, return_exceptions=True)

    def restart(self):
        self.app.db.conn.close()
        self.app = self.open_app()
        self.assertEqual(self.app.db.get("login"), LOGIN)
        self.assertEqual(self.app.db.get("settings"), self.settings)
        self.assertEqual(self.app.db.get("tariff"), self.tariff)
        self.assertEqual(self.app.db.months(False), {"2026-04": 12})
        self.assertEqual(self.app.db.get("sync_date"), "previous")

    async def tick(self):
        # Stop the real scheduler after one pass without waiting 15 seconds.
        with patch("app.server.asyncio.sleep", side_effect=asyncio.CancelledError):
            with self.assertRaises(asyncio.CancelledError):
                await self.app.timer()

    async def test_cancelled_first_retry_keeps_hour_delay_and_final_attempt_limit(self):
        sessions = []
        reading = asyncio.Event()

        async def offline(session, history, *, years):
            sessions.append(session)
            if len(sessions) == 2:
                reading.set()
                await asyncio.Future()
            raise TimeoutError()

        with patch.object(monthly_client, "fetch_months", offline):
            await self.tick()
            await self.app.job
            self.restart()
            self.assertEqual(schedule(self.app.db, NOW), (NOW + timedelta(minutes=15), KEY))
            self.clock.return_value = NOW + timedelta(minutes=15)
            await self.tick()
            await asyncio.wait_for(reading.wait(), 2)
            self.app.job.cancel()
            with self.assertRaises(asyncio.CancelledError):
                await self.app.job
            self.restart()
            self.assertEqual(schedule(self.app.db, NOW), (NOW + timedelta(minutes=75), KEY))
            self.clock.return_value = NOW + timedelta(minutes=74)
            await self.tick()
            self.assertIsNone(self.app.job)
            self.clock.return_value = NOW + timedelta(minutes=75)
            await self.tick()
            await self.app.job
            self.restart()
            await self.tick()
            self.assertIsNone(self.app.job)
            self.assertIsNone(self.app.db.get("retry"))
            self.assertEqual(len(set(sessions)), 3)
            self.assertTrue(all(session.closed for session in sessions))

    async def test_recovered_import_uses_fresh_session_and_clears_retry(self):
        sessions = []

        async def intermittent(session, history, *, years):
            sessions.append(session)
            if len(sessions) == 1:
                raise TimeoutError()
            return {("2026-05", False): 0}

        with patch.object(monthly_client, "fetch_months", intermittent):
            await self.tick()
            await self.app.job
            self.restart()
            self.assertTrue(self.app.db.get("sync_error"))
            self.clock.return_value = NOW + timedelta(minutes=15)
            await self.tick()
            await self.app.job
        self.assertEqual(len(set(sessions)), 2)
        self.assertTrue(all(session.closed for session in sessions))
        self.assertIsNone(self.app.db.get("retry"))
        self.assertIsNone(self.app.db.get("sync_error"))
        self.assertEqual(self.app.db.months(False), {"2026-04": 12, "2026-05": 0})
        self.assertEqual(schedule(self.app.db, self.clock.return_value)[1], "2026-07-regular")

    async def test_weather_failure_does_not_skip_due_import(self):
        with (
            patch.object(self.app.weather, "refresh", side_effect=ValueError("private")),
            patch.object(monthly_client, "fetch_months", return_value={("2026-05", False): 0}),
            self.assertLogs("brunata", "WARNING") as logs,
        ):
            await self.tick()
            await self.app.job
        self.assertNotIn("private", str(logs.output))
        self.assertEqual(self.app.db.months(False), {"2026-04": 12, "2026-05": 0})
        self.assertIsNone(self.app.db.get("retry"))

    async def test_timer_survives_temporary_schedule_error(self):
        due = schedule(self.app.db, NOW)
        with (
            patch("app.server.schedule", side_effect=[RuntimeError("private"), due]),
            patch("app.server.asyncio.sleep", side_effect=[None, asyncio.CancelledError]),
            patch.object(monthly_client, "fetch_months", return_value={("2026-05", False): 7}),
            self.assertLogs("brunata", "WARNING") as logs,
        ):
            with self.assertRaises(asyncio.CancelledError):
                await self.app.timer()
            await self.app.job
        self.assertNotIn("private", str(logs.output))
        self.assertEqual(self.app.db.months(False), {"2026-04": 12, "2026-05": 7})

    async def test_disabled_schedule_does_not_start_repair_after_restart(self):
        self.settings["enabled"] = False
        self.app.db.put(settings=self.settings, calendar_version=0)
        self.restart()
        await self.tick()
        self.assertIsNone(self.app.job)
        self.assertFalse(self.app.db.get("repair_started"))

    async def start_web_app(self):
        with patch("app.server.Connect", return_value=self.app):
            app = create(self.path)
        app.freeze()
        with patch.object(self.app.discovery, "start"):
            await app.startup()
        return app

    async def test_dead_scheduler_fails_watchdog(self):
        with patch.object(self.app, "timer", return_value=None):
            app = await self.start_web_app()
            try:
                await asyncio.sleep(0)
                request = make_mocked_request("GET", "/health")
                route = await app.router.resolve(request)
                response = await route.handler(request)
                self.assertEqual(response.status, 503)
            finally:
                await app.cleanup()

    async def test_shutdown_stops_import_before_waiting_for_discovery(self):
        entered = asyncio.Event()
        stopped = []

        async def submit(*args):
            entered.set()
            await asyncio.Future()

        async def stop_discovery():
            stopped.append(self.app.job.done())
            await asyncio.sleep(0)

        with (
            patch.object(account, "_start", submit),
            patch.object(self.app.discovery, "stop", stop_discovery),
        ):
            app = await self.start_web_app()
            try:
                await asyncio.wait_for(entered.wait(), 2)
            finally:
                await app.cleanup()
        self.assertEqual(stopped, [True])
        self.restart()
        self.assertTrue(self.app.db.get("blocked"))
        self.assertIsNone(self.app.db.get("retry"))
        await self.tick()
        self.assertIsNone(self.app.job)

    async def test_discovery_failure_after_commit_never_retries_portal(self):
        self.app.discovery.state = "error"
        with (
            patch.object(self.app.discovery, "start", side_effect=OSError("private")),
            patch.object(monthly_client, "fetch_months", return_value={("2026-05", False): 4}),
            self.assertLogs("brunata", "WARNING") as logs,
        ):
            await self.tick()
            await self.app.job
        self.assertNotIn("private", str(logs.output))
        self.assertEqual(self.app.device_state(), "error")
        self.assertEqual(self.app.db.months(False), {"2026-04": 12, "2026-05": 4})
        self.assertIsNone(self.app.db.get("retry"))
        self.assertIsNone(self.app.db.get("sync_error"))

    async def test_startup_discovery_failure_does_not_prevent_local_access(self):
        self.app.db.put(settings=dict(DEFAULT, enabled=False))
        with (
            patch("app.server.Connect", return_value=self.app),
            patch.object(self.app.discovery, "start", side_effect=OSError("private")),
            self.assertLogs("brunata", "WARNING") as logs,
        ):
            app = create(self.path)
            app.freeze()
            try:
                await app.startup()
                self.assertEqual(self.app.status()["device_state"], "error")
                self.assertEqual(self.app.status()["data"]["monthly_kwh"], {"2026-04": 12})
            finally:
                await app.cleanup()
        self.assertNotIn("private", str(logs.output))

    async def test_unpersisted_auth_failure_fails_watchdog_until_safe_restart(self):
        entered = asyncio.Event()
        respond = asyncio.Event()

        async def denied(*args):
            entered.set()
            await respond.wait()
            self.app.db.conn.execute("PRAGMA query_only=1")
            raise account.AuthError()

        with patch.object(account, "_start", denied):
            app = await self.start_web_app()
            try:
                await asyncio.wait_for(entered.wait(), 2)
                request = make_mocked_request("GET", "/health")
                route = await app.router.resolve(request)
                self.assertEqual((await route.handler(request)).status, 200)
                respond.set()
                with self.assertRaises(sqlite3.OperationalError):
                    await self.app.job
                self.app.db.conn.execute("PRAGMA query_only=0")
                self.assertTrue(self.app.db.get("login_pending"))
                self.assertEqual((await route.handler(request)).status, 503)
            finally:
                await app.cleanup()
        self.restart()
        self.assertTrue(self.app.db.get("blocked"))
        self.assertFalse(self.app.db.get("login_pending"))
        self.assertIsNone(self.app.db.get("retry"))
        await self.tick()
        self.assertIsNone(self.app.job)
