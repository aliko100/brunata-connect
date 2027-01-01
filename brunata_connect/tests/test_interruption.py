"""An interrupted sign-in must not post the same password again on restart."""

import asyncio
import unittest
from datetime import UTC, datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import AsyncMock, patch

from aiohttp import web
from aiohttp.test_utils import make_mocked_request

from app import account, monthly_client
from app.model import schedule
from app.server import Connect

LOGIN = {"email": "test@example.invalid", "password": "dummy"}
NOW = datetime(2026, 6, 16, 8, tzinfo=UTC)


class InterruptedImport(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        transport = self.enterContext(
            patch.object(account.ClientSession, "_request", side_effect=AssertionError)
        )
        self.addCleanup(transport.assert_not_called)
        self.path = Path(self.enterContext(TemporaryDirectory())) / "connect.sqlite"
        self.service = self.open_app()
        self.service.db.put(login=LOGIN)
        self.service.db.save({("2026-04", False): 12}, NOW.isoformat(), "history")
        self.enterContext(patch("app.server.now", return_value=NOW))
        self.enterContext(patch.object(account, "_preflight", return_value=("form", "")))
        self.enterContext(patch.object(account, "_start", return_value=None))

    def open_app(self):
        app = Connect(self.path)
        self.addCleanup(app.db.conn.close)
        return app

    async def interrupt(self, module, method, mode="auto", login=LOGIN):
        entered = asyncio.Event()

        async def hold(*args, **kwargs):
            entered.set()
            await asyncio.Future()

        with patch.object(module, method, side_effect=hold):
            self.service.start(mode, login, "2026-06-regular" if mode == "auto" else None)
            try:
                await asyncio.wait_for(entered.wait(), 2)
                pending = self.service.db.get("login_pending", False)
            finally:
                self.service.job.cancel()
                with self.assertRaises(asyncio.CancelledError):
                    await self.service.job
        return pending

    def assert_stopped(self, app):
        self.assertTrue(app.db.get("blocked"))
        self.assertFalse(app.db.get("login_pending"))
        self.assertIsNone(app.db.get("retry"))
        self.assertIsNone(schedule(app.db, NOW))
        self.assertEqual(app.db.months(False), {"2026-04": 12})
        self.assertNotIn(LOGIN["password"], str(app.db.errors()))

    async def test_cancel_during_login_blocks_another_submission(self):
        self.assertTrue(await self.interrupt(account, "_start"))
        self.assert_stopped(self.service)
        self.assert_stopped(self.open_app())

    def test_hard_exit_recovers_from_persistent_pending_flag(self):
        self.service.db.put(
            login_pending=True, retry={"at": NOW.timestamp(), "count": 1, "key": "due"}
        )
        self.service.db.conn.close()
        self.assert_stopped(self.open_app())

    async def test_preflight_and_verified_data_read_keep_normal_retry(self):
        for module, method in ((account, "_preflight"), (monthly_client, "fetch_months")):
            with self.subTest(stage=method):
                self.assertFalse(await self.interrupt(module, method))
                restarted = self.open_app()
                self.assertFalse(restarted.db.get("blocked"))
                self.assertEqual(restarted.db.get("retry")["count"], 1)
                self.assertEqual(schedule(restarted.db, NOW)[1], "2026-06-regular")

    async def test_cancelled_draft_check_does_not_change_saved_login(self):
        draft = dict(LOGIN, password="draft")
        self.assertFalse(await self.interrupt(account, "_start", mode="test", login=draft))
        restarted = self.open_app()
        self.assertFalse(restarted.db.get("blocked"))
        self.assertEqual(restarted.db.get("login"), LOGIN)
        self.assertIsNone(restarted.db.get("retry"))

    async def test_cancelled_saved_login_check_blocks_retry(self):
        self.assertTrue(await self.interrupt(account, "_start", mode="test"))
        self.assert_stopped(self.open_app())

    async def test_failed_saved_login_check_cancels_pending_retry(self):
        for error in (account.AuthError(), account.Interactive()):
            with self.subTest(error=type(error)):
                self.service.db.put(
                    blocked=False, retry={"at": NOW.timestamp(), "count": 1, "key": "due"}
                )
                with patch.object(account, "_start", side_effect=error):
                    await self.service.sync("test", dict(LOGIN, email=LOGIN["email"].upper()))
                restarted = self.open_app()
                self.assert_stopped(restarted)
                self.assertTrue(restarted.status()["sync_error"])

    async def post(self, action, **values):
        request = make_mocked_request(
            "POST", "/api",
            headers={"Content-Type": "application/json", "X-CSRF": self.service.token},
        )
        request.json = AsyncMock(return_value={"action": action, **values})
        return await self.service.api(request)

    async def test_blocked_initial_setup_never_reuses_password(self):
        self.service.db.put(blocked=True, setup_pending=True, sync_date=None)
        with self.assertRaises(web.HTTPConflict) as caught:
            await self.post("setup", email=LOGIN["email"], password="")
        self.assertIn("Passwort", caught.exception.text)
        self.assertIsNone(self.service.job)
        self.assert_stopped(self.open_app())

    async def test_blocked_pair_requires_explicit_password_and_save(self):
        self.service.db.put(blocked=True, sync_error="denied")
        with patch.object(monthly_client, "fetch_months", return_value={("2026-05", False): 7}):
            for action in ("save", "test", "manual", "history"):
                with self.subTest(action=action):
                    with self.assertRaises(web.HTTPConflict) as caught:
                        await self.post(action, email=LOGIN["email"], password="")
                    self.assertIn("Passwort", caught.exception.text)
                    self.assert_stopped(self.service)
                    self.assertIsNone(self.service.job)
            corrected = dict(LOGIN, password="updated")
            await self.post("test", **corrected)
            await self.service.job
            self.assert_stopped(self.open_app())
            await self.post("save", **corrected)
        restarted = self.open_app()
        self.assertFalse(restarted.db.get("blocked"))
        self.assertEqual(restarted.db.get("login"), corrected)
        self.assertIsNotNone(schedule(restarted.db, NOW))

    async def test_saved_login_check_missing_heating_link_keeps_retry(self):
        retry = {"at": NOW.timestamp() + 900, "count": 1, "key": "2026-06-regular"}
        self.service.db.put(
            retry=retry, notifications={"errors": True, "readings": False},
            sync_error="previous failure",
        )
        missing_link = account.FormatError("overview")
        with patch.object(account, "_start", side_effect=missing_link):
            await self.service.sync("test", LOGIN)
        self.assertEqual(self.service.message, str(missing_link))
        restarted = self.open_app()
        self.assertFalse(restarted.db.get("login_pending"))
        self.assertFalse(restarted.db.get("blocked"))
        self.assertEqual(restarted.db.get("retry"), retry)
        self.assertEqual(restarted.db.get("sync_error"), "previous failure")
        self.assertIsNone(restarted.db.get("notice_errors"))
