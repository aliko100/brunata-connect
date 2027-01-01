"""Fresh installs, interrupted imports and the public Ingress contract."""

import asyncio
import unittest
from datetime import UTC, datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import AsyncMock, patch

from aiohttp import web
from aiohttp.test_utils import AioHTTPTestCase, make_mocked_request

from app import portal
from app.server import Connect, create

LOGIN = {"email": "demo@example.org", "password": "test-secret"}
ROWS = {("2026-03", False): 12, ("2026-04", False): 0, ("2026-05", True): 100}
NOW = datetime(2026, 6, 18, 12, tzinfo=UTC)


class FirstRun(AioHTTPTestCase):
    async def get_application(self):
        self.path = Path(self.enterContext(TemporaryDirectory())) / "connect.sqlite"
        self.enterContext(patch("app.server.now", return_value=NOW))
        self.service = Connect(self.path)
        with patch("app.server.Connect", return_value=self.service):
            return create(self.path, "127.0.0.1", False)

    async def get(self):
        return await (await self.client.get("/api")).json()

    async def post(self, action, expected=200, **values):
        csrf = (await self.get())["csrf"]
        async with self.client.post(
            "/api", headers={"X-CSRF": csrf}, json={"action": action, **values}
        ) as response:
            self.assertEqual(response.status, expected, await response.text())
            if expected == 200:
                return await response.json()

    async def test_no_output_mode_or_manual_secret_even_with_existing_settings(self):
        self.service.db.put(output="mqtt", device_digest="from-an-older-app")
        status = await self.get()
        for key in (
            "output",
            "mqtt",
            "published",
            "paired",
            "pairing_code",
            "device_token",
        ):
            self.assertNotIn(key, status)
        self.assertEqual(status["device_state"], "idle")
        await self.post("output", 400, output="device")
        await self.post("pair", 400)
        await self.post("discover", 400)
        self.assertEqual((await self.client.get("/device/v1")).status, 401)

    async def test_only_a_committed_first_import_starts_discovery(self):
        with patch.object(self.service.discovery, "start") as announce:
            with patch("app.portal.fetch", return_value=ROWS):
                await self.service.sync("test", LOGIN)
            for exc in (
                portal.AuthError(),
                TimeoutError(),
                portal.FormatError("actual"),
            ):
                with patch("app.portal.fetch", side_effect=exc):
                    await self.post("setup", **LOGIN)
                    await self.service.job
            announce.assert_not_called()
            with patch("app.portal.fetch", return_value=ROWS):
                await self.post("setup", **LOGIN)
                await self.service.job
                announce.assert_called_once_with()
                self.assertEqual((await self.get())["setup"], "sensors")
                await self.service.sync("manual", LOGIN)
                announce.assert_called_once_with()

    async def test_successful_legacy_repair_resumes_a_missing_announcement(self):
        self.service.db.save(ROWS, NOW.isoformat(), "history")
        self.service.db.put(calendar_version=0, login=LOGIN)
        with patch.object(self.service.discovery, "start") as announce:
            with patch("app.portal.fetch", return_value={("2026-03", False): 12}):
                await self.service.sync("history", LOGIN)
            announce.assert_not_called()
            with patch("app.portal.fetch", return_value=ROWS):
                await self.service.sync("history", LOGIN)
            self.assertFalse(self.service.db.needs_repair)
            announce.assert_called_once_with()

    async def test_one_action_imports_history_and_resume_goes_to_sensors(self):
        self.assertEqual((await self.get())["setup"], "login")
        event = asyncio.Event()

        async def hold(*args, **kwargs):
            await event.wait()
            return ROWS

        with patch("app.portal.fetch", side_effect=hold) as fetch:
            state = await self.post("setup", **LOGIN)
            self.assertEqual(state["setup"], "import")
            self.assertTrue(state["busy"])
            self.assertNotIn(LOGIN["password"], str(state))
            try:
                await self.post("setup", 409, **LOGIN)
                await self.post("finish_setup", 409)
            finally:
                event.set()
            await self.service.job
            fetch.assert_awaited_once_with(
                LOGIN, "history", years=set(), mark_pending=self.service.mark_login_pending
            )
        completed = await self.get()
        self.assertEqual(completed["setup"], "sensors")
        self.assertEqual(completed["data"]["last_month"], 0)
        self.assertEqual(completed["missing_months"], ["2026-05"])
        self.assertEqual(
            completed["sync_result"], {"new": ["2026-03", "2026-04"], "corrected": []}
        )
        self.assertEqual(completed["next_reason"], "check")
        restarted = Connect(self.path)
        self.addCleanup(restarted.db.conn.close)
        self.assertEqual(restarted.status()["setup"], "sensors")
        self.assertEqual((await self.post("finish_setup"))["setup"], "done")
        self.assertEqual(restarted.status()["setup"], "done")
        await self.post("setup", 409, **LOGIN)

    async def test_recover_after_interruption_auth_failure_and_outage(self):
        self.service.db.put(login=LOGIN, setup_pending=True)
        self.assertEqual((await self.get())["setup"], "import")
        await self.post("finish_setup", 400)
        with patch("app.portal.fetch", side_effect=portal.AuthError()):
            await self.post("history")
            await self.service.job
        denied = await self.get()
        self.assertEqual(denied["setup"], "login")
        self.assertTrue(denied["blocked"])
        self.assertIsNone(denied["next_reason"])
        with patch("app.portal.fetch", side_effect=TimeoutError("private")):
            await self.post("setup", **dict(LOGIN, password="corrected"))
            await self.service.job
        offline = await self.get()
        self.assertFalse(offline["blocked"])
        self.assertEqual(offline["setup"], "import")
        self.assertNotIn("private", str(offline))
        with patch("app.portal.fetch", return_value=ROWS) as fetch:
            await self.post("history")
            await self.service.job
        fetch.assert_awaited_once_with(
            dict(LOGIN, password="corrected"), "history", years=set(),
            mark_pending=self.service.mark_login_pending,
        )
        self.assertEqual((await self.get())["setup"], "sensors")

    async def test_known_values_and_credentials_are_not_lost_on_upgrade(self):
        db = self.service.db
        db.save(ROWS, NOW.isoformat(), "manual")
        db.put(login=LOGIN, output="mqtt", tariff={"price_ct": "9", "base_eur": "2"})
        before = db.get("sync_date")
        restarted = Connect(self.path)
        self.addCleanup(restarted.db.conn.close)
        state = restarted.status()
        self.assertEqual(state["setup"], "done")
        self.assertNotIn("output", state)
        self.assertEqual(state["last"], before)
        self.assertEqual(state["data"]["last_month"], 0)
        self.assertEqual(state["tariff"]["base_eur"], "2")
        self.assertEqual(restarted.db.get("login"), LOGIN)
        self.assertEqual(state["device_state"], "idle")

    async def test_setup_actions_require_csrf(self):
        for action in ("setup", "discover", "finish_setup"):
            res = await self.client.post("/api", json={"action": action, **LOGIN})
            self.assertEqual(res.status, 403)
        self.assertIsNone(self.service.db.get("login"))

    async def test_blocked_after_success_never_reenters_first_login(self):
        self.service.db.put(login=LOGIN, setup_pending=True)
        self.service.db.save(ROWS, NOW.isoformat(), "history")
        with patch("app.portal.fetch", side_effect=portal.AuthError):
            self.service.start("auto", LOGIN, "2026-06-regular")
            await self.service.job
        denied = await self.get()
        self.assertTrue(denied["blocked"])
        self.assertEqual(denied["setup"], "done")
        recovered = await self.post("save", **dict(LOGIN, password="updated"))
        self.assertFalse(recovered["blocked"])
        self.assertEqual(recovered["data"], denied["data"])

    async def test_timer_recovers_full_history_on_interrupted_first_import(self):
        self.service.db.put(login=LOGIN, setup_pending=True)
        imported = {**ROWS, ("2020-04", False): 12}
        with patch("app.portal.fetch", return_value=imported) as fetch:
            self.service.start("auto", LOGIN, "2026-06-regular")
            await self.service.job
        fetch.assert_awaited_once_with(
            LOGIN, "history", years=set(), mark_pending=self.service.mark_login_pending
        )
        self.assertEqual((await self.get())["setup"], "sensors")

    async def test_late_request_cannot_replace_the_credentials_of_a_running_import(
        self,
    ):
        slow_request = make_mocked_request(
            "POST",
            "/api",
            headers={"Content-Type": "application/json", "X-CSRF": self.service.token},
        )
        started = asyncio.Event()
        release = asyncio.Event()

        async def late_login():
            started.set()
            await release.wait()
            return dict(LOGIN, action="setup", email="other@example.org")

        slow_request.json = AsyncMock(side_effect=late_login)
        late = asyncio.create_task(self.service.api(slow_request))
        await asyncio.wait_for(started.wait(), timeout=3)
        finish = asyncio.Event()

        async def import_first(*args, **kwargs):
            await finish.wait()
            return ROWS

        with patch("app.portal.fetch", side_effect=import_first):
            await self.post("setup", **LOGIN)
            release.set()
            try:
                with self.assertRaises(web.HTTPConflict):
                    await late
            finally:
                finish.set()
                await self.service.job
        self.assertEqual(self.service.db.get("login"), LOGIN)
        self.assertEqual((await self.get())["data"]["last_month"], 0)


class SyncStatus(unittest.IsolatedAsyncioTestCase):
    async def test_selects_gap_years_and_distinguishes_success_from_failure(self):
        service = Connect(":memory:")
        self.addCleanup(service.db.conn.close)
        self.enterContext(patch("app.server.now", return_value=NOW))
        rows = {
            (f"{y}-{m:02}", False): 0
            for y in range(2023, 2027)
            for m in range(1, 13)
            if y < 2026 or m < 6
        }
        del rows["2023-08", False]
        service.db.put(login=LOGIN, since=NOW.timestamp())
        service.db.save(rows, NOW.isoformat(), "history")
        with patch("app.portal.fetch", return_value={("2026-05", False): 0}) as fetch:
            await service.sync("auto", LOGIN)
            fetch.assert_awaited_once_with(
                LOGIN, "auto", years={2023}, mark_pending=service.mark_login_pending
            )
        unchanged = service.status()
        self.assertIsNone(unchanged["sync_error"])
        self.assertEqual(unchanged["sync_result"], {"new": [], "corrected": []})
        self.assertEqual(unchanged["missing_months"], ["2023-08"])
        with patch(
            "app.portal.fetch",
            return_value={("2023-08", False): 0, ("2026-05", False): 21},
        ):
            await service.sync("manual", LOGIN)
        updated = service.status()
        self.assertEqual(updated["missing_months"], [])
        self.assertEqual(updated["next_reason"], "regular")
        self.assertEqual(
            updated["sync_result"], {"new": ["2023-08"], "corrected": ["2026-05"]}
        )
        with patch("app.portal.fetch", side_effect=TimeoutError):
            service.start("auto", LOGIN, "2026-06-regular")
            await service.job
        failed = service.status()
        self.assertTrue(failed["sync_error"])
        self.assertEqual(failed["next_reason"], "retry")
        self.assertEqual(failed["data"], updated["data"])
        self.assertEqual(failed["last"], updated["last"])
