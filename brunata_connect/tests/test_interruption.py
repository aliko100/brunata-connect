"""An interrupted sign-in must not post the same password again on restart."""

import asyncio
import unittest
from datetime import UTC, datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from app import account, monthly_client
from app.model import schedule
from app.server import Connect

LOGIN = {"email": "test@example.invalid", "password": "dummy"}
NOW = datetime(2026, 6, 16, 8, tzinfo=UTC)


class InterruptedImport(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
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

    async def interrupt(self, module, method, mode="auto"):
        entered = asyncio.Event()

        async def hold(*args, **kwargs):
            entered.set()
            await asyncio.Future()

        with patch.object(module, method, side_effect=hold):
            self.service.start(mode, LOGIN, "2026-06-regular" if mode == "auto" else None)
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

    async def test_cancelled_connection_check_does_not_change_saved_login(self):
        self.assertFalse(await self.interrupt(account, "_start", mode="test"))
        restarted = self.open_app()
        self.assertFalse(restarted.db.get("blocked"))
        self.assertEqual(restarted.db.get("login"), LOGIN)
        self.assertIsNone(restarted.db.get("retry"))
