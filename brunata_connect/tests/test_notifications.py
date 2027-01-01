"""Only new readings or an active error episode may reach the HA notification bell."""

from datetime import UTC, datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from aiohttp.test_utils import AioHTTPTestCase

from app import portal
from app.server import Connect, create

LOGIN = {"email": "private@example.org", "password": "do-not-export"}
AUTH = {"Authorization": "Bearer local-fixture"}
BOTH = {"readings": True, "errors": True}
OFF = {"readings": False, "errors": False}
LIVE = {("2026-01", False): 12}
NOW = datetime(2026, 4, 17, tzinfo=UTC)


class Notices(AioHTTPTestCase):
    async def get_application(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "db"
        self.service = Connect(self.path)
        self.service.db.put(login=LOGIN, device_token="local-fixture")
        self.enterContext(patch("app.server.now", return_value=NOW))
        self.enterContext(patch.object(self.service.discovery, "start"))
        with patch("app.server.Connect", return_value=self.service):
            return create(self.path, "127.0.0.1", False)

    async def opt(self, settings, expected=200, *, saved=None):
        response = await self.client.post(
            "/api", headers={"X-CSRF": self.service.token},
            json={"action": "notifications", "notifications": settings},
        )
        self.assertEqual(response.status, expected, await response.text())
        if expected == 200:
            self.assertEqual((await response.json())["notifications"], saved or settings)

    async def notices(self):
        response = await self.client.get("/device/v1?notices=1", headers=AUTH)
        self.assertEqual(response.status, 200)
        data = await response.json()
        self.assertNotIn("dashboard", data)
        self.assertEqual(set(data["notices"]), {"readings", "errors"})
        for value in data["notices"].values():
            if value is not None:
                self.assertRegex(value, r"^[0-9a-f]{32}$")
        return data["notices"]

    async def sync(self, response, mode="manual"):
        fake = {"side_effect": response} if isinstance(response, Exception) else {"return_value": response}
        with patch.object(portal, "fetch", **fake):
            await self.service.sync(mode, LOGIN)

    async def test_opt_in_is_validated_scoped_and_persists(self):
        current = await (await self.client.get("/api")).json()
        self.assertEqual(current["notifications"], OFF)
        self.assertNotIn("notices", current)
        self.assertEqual((await self.client.post("/api", json={
            "action": "notifications", "notifications": BOTH,
        })).status, 403)
        await self.opt(BOTH)
        for settings in (None, {}, {"errors": True}, {**BOTH, "errors": 1},
                         {**BOTH, "readings": "true"}, {**BOTH, "extra": False}):
            await self.opt(settings, 400)
        reopened = Connect(self.path)
        self.addCleanup(reopened.db.conn.close)
        self.assertEqual(reopened.status()["notifications"], BOTH)
        for url in ("/device/v1", "/device/v1?view=dashboard"):
            data = await (await self.client.get(url, headers=AUTH)).json()
            self.assertNotIn("notices", data)
            self.assertNotIn("notifications", str(data))
        self.assertEqual((await self.client.get("/device/v1?notices=1")).status, 401)

    async def test_two_tabs_save_only_changes_since_their_last_read(self):
        initial = {"readings": True, "errors": False}
        await self.opt(initial)
        await self.opt({**OFF, "previous": initial}, saved=OFF)
        merged = {"readings": False, "errors": True}
        await self.opt({**BOTH, "previous": initial}, saved=merged)
        self.assertEqual(self.service.status()["notifications"], merged)
        for previous in (None, {}, {"errors": False}, {**OFF, "errors": 0},
                         {**OFF, "extra": False}):
            await self.opt({**BOTH, "previous": previous}, 400)
        self.assertEqual(self.service.status()["notifications"], merged)

    async def test_one_event_for_new_actuals_and_no_replay_after_disabling(self):
        await self.opt(BOTH)
        await self.sync(LIVE, "history")
        await self.sync({**LIVE, ("2026-02", True): 90, ("2026-03", True): 120})
        await self.sync({("2026-01", False): 17})
        self.assertEqual(await self.notices(), {"readings": None, "errors": None})
        await self.sync({**LIVE, ("2026-02", False): 0, ("2026-04", False): 123})
        new = (await self.notices())["readings"]
        self.assertIsNotNone(new)
        await self.sync({**LIVE, ("2026-02", False): 5})
        self.assertEqual((await self.notices())["readings"], new)
        await self.sync({**LIVE, ("2026-03", False): 2})
        next_event = (await self.notices())["readings"]
        self.assertIsNotNone(next_event)
        self.assertNotEqual(next_event, new)
        await self.opt({"readings": False, "errors": True})
        await self.opt(BOTH)
        self.assertIsNone((await self.notices())["readings"])

    async def test_two_failures_one_warning_until_recovery_tests_do_not_count(self):
        await self.opt(BOTH)
        await self.sync(TimeoutError("secret"))
        await self.sync(TimeoutError("secret"), "test")
        self.assertIsNone((await self.notices())["errors"])
        await self.sync(TimeoutError(), "auto")
        error_id = (await self.notices())["errors"]
        self.assertIsNotNone(error_id)
        await self.sync(LIVE, "test")
        await self.sync(TimeoutError())
        self.assertEqual((await self.notices())["errors"], error_id)
        await self.sync(LIVE)
        self.assertEqual(await self.notices(), {"readings": None, "errors": None})
        await self.sync(TimeoutError())
        self.assertIsNone((await self.notices())["errors"])
        await self.sync(TimeoutError())
        self.assertNotIn((await self.notices())["errors"], [None, error_id])

    async def test_saving_same_login_preserves_failure_count_and_active_notice(self):
        async def save():
            response = await self.client.post(
                "/api", headers={"X-CSRF": self.service.token},
                json={"action": "save", "email": LOGIN["email"], "password": ""},
            )
            self.assertEqual(response.status, 200)
            self.assertTrue((await response.json())["sync_error"])

        await self.opt(BOTH)
        await self.sync(TimeoutError())
        await save()
        self.assertIsNone((await self.notices())["errors"])
        await self.sync(TimeoutError())
        warning = (await self.notices())["errors"]
        self.assertIsNotNone(warning)
        await save()
        self.assertEqual((await self.notices())["errors"], warning)
        await self.sync(LIVE)
        self.assertIsNone((await self.notices())["errors"])

    async def test_blocked_login_is_immediate_including_when_opting_in_later(self):
        await self.sync(portal.AuthError())
        self.assertIsNone((await self.notices())["errors"])
        await self.opt(BOTH)
        warning = (await self.notices())["errors"]
        self.assertIsNotNone(warning)
        await self.opt(BOTH)
        self.assertEqual((await self.notices())["errors"], warning)
        await self.sync(LIVE)
        await self.sync(portal.AuthError())
        self.assertNotIn((await self.notices())["errors"], [None, warning])
        await self.opt(OFF)
        self.assertIsNone((await self.notices())["errors"])

    async def test_crash_during_login_warns_once_and_data_reset_forgets_opt_in(self):
        await self.opt(BOTH)
        self.service.db.put(login_pending=True)
        recovered = Connect(self.path)
        self.addCleanup(recovered.db.conn.close)
        after = await self.notices()
        self.assertIsNotNone(after["errors"])
        restarted = Connect(self.path)
        self.addCleanup(restarted.db.conn.close)
        self.assertEqual(await self.notices(), after)
        await self.service.reset()
        self.assertEqual(self.service.status()["notifications"], OFF)
        self.assertEqual((await self.client.get("/device/v1?notices=1", headers=AUTH)).status, 401)
