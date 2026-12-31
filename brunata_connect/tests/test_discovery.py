"""Only the Supervisor receives the device credential. No real network needed."""

import asyncio
import os
import re
from unittest.mock import patch

from aiohttp import web
from aiohttp.test_utils import AioHTTPTestCase, TestClient, TestServer

from app.server import Connect, create

ID = "9caa463d1b014447b0c5d2298ce36e61"
SUPERVISOR = "local-supervisor-fixture"


class Discovery(AioHTTPTestCase):
    async def get_application(self):
        self.requests = []
        self.deleted = []
        self.fail_registration = False
        self.redirected = False
        self.hold = asyncio.Event()
        self.hold.set()

        async def register(request):
            self.requests.append(
                (request.headers.get("Authorization"), await request.json())
            )
            await self.hold.wait()
            if self.fail_registration:
                raise web.HTTPFound(location="/unexpected")
            return web.json_response({"result": "ok", "data": {"uuid": ID}})

        async def remove(request):
            self.deleted.append(request.match_info["uuid"])
            return web.json_response({"result": "ok", "data": {}})

        async def unexpected(request):
            self.redirected = True
            return web.Response(status=500)

        api = web.Application()
        api.router.add_post("/discovery", register)
        api.router.add_delete("/discovery/{uuid}", remove)
        api.router.add_get("/unexpected", unexpected)
        supervisor = TestServer(api)
        await supervisor.start_server()
        self.addAsyncCleanup(supervisor.close)
        self.enterContext(patch.dict(os.environ, SUPERVISOR_TOKEN=SUPERVISOR))
        self.enterContext(
            patch("app.discovery.URL", str(supervisor.make_url("/discovery")))
        )
        self.service = Connect(":memory:")
        self.service.db.save(
            {("2025-01", False): 0, ("2025-02", False): 7},
            "2025-03-16T08:00:00+01:00",
            "history",
        )
        with patch("app.server.Connect", return_value=self.service):
            return create(":memory:", "127.0.0.1", False)

    async def status(self):
        return await (await self.client.get("/api")).json()

    async def post(self, action):
        csrf = (await self.status())["csrf"]
        async with self.client.post(
            "/api", headers={"X-CSRF": csrf}, json={"action": action}
        ) as result:
            self.assertEqual(result.status, 200, await result.text())
            return await result.json()

    async def sensor(self, token):
        return await self.client.get(
            "/device/v1", headers={"Authorization": "Bearer " + token}
        )

    async def test_automatic_handoff_ends_on_authenticated_sensor_read(self):
        await self.post("reset")
        status = await self.status()
        with patch("app.portal.fetch", return_value={("2023-12", False): 0}):
            response = await self.client.post(
                "/api",
                headers={"X-CSRF": status["csrf"]},
                json={
                    "action": "setup",
                    "email": "test@example.org",
                    "password": "test",
                },
            )
            self.assertEqual(response.status, 200)
            await self.service.job
        self.assertIsNotNone(self.service.discovery.job)
        await self.service.discovery.job
        self.assertEqual(len(self.requests), 1)
        self.assertEqual((await self.status())["device_state"], "ready")
        self.assertEqual((await self.sensor("wrong")).status, 401)
        self.assertEqual((await self.status())["setup"], "sensors")
        key = self.requests[0][1]["config"]["token"]
        response = await self.sensor(key)
        self.assertEqual((await response.json())["last_month"], 0)
        self.assertEqual((await self.status())["setup"], "done")
        self.assertFalse(self.service.db.get("setup_pending"))

    async def test_resume_imported_app_after_restart_without_manual_link(self):
        from app.model import Store

        db = Store(":memory:")
        db.save({("2024-01", False): 3}, "2024-02-01T10:00:00+01:00", "history")
        db.put(setup_pending=True)
        with patch("app.server.Store", return_value=db):
            app = create(":memory:", "127.0.0.1")
        async with TestClient(TestServer(app)) as restarted:
            for _ in range(50):
                state = await (await restarted.get("/api")).json()
                if state["device_state"] != "connecting":
                    break
                await asyncio.sleep(0.01)
            self.assertEqual(state["device_state"], "ready")
            self.assertEqual(len(self.requests), 1)

    async def test_only_trusted_supervisor_sees_key_and_reset_revokes_it(self):
        self.assertEqual((await self.status())["device_state"], "idle")
        self.assertEqual(self.requests, [])
        self.assertEqual((await self.sensor("wrong")).status, 401)
        self.hold.clear()
        pending = await self.post("discover")
        self.assertEqual(pending["device_state"], "connecting")
        await self.post("discover")
        self.hold.set()
        await self.service.discovery.job
        self.assertEqual(len(self.requests), 1)
        auth, payload = self.requests[0]
        self.assertEqual(auth, "Bearer " + SUPERVISOR)
        key = payload["config"]["token"]
        self.assertTrue(re.fullmatch(r"[a-zA-Z0-9_-]{32}", key))
        self.assertEqual(
            payload, {"service": "brunata_connect", "config": {"token": key}}
        )
        self.assertNotIn(key, str(pending))
        self.assertNotIn(SUPERVISOR, str(pending))
        self.assertEqual((await self.status())["device_state"], "ready")
        self.assertEqual((await self.sensor(key + "x")).status, 401)
        data = await (await self.sensor(key)).json()
        self.assertEqual(data["last_month"], 7)
        self.assertEqual(data["year_to_date"], 7)
        self.assertNotIn(key, str(data))
        state = await self.status()
        self.assertEqual(state["device_state"], "connected")
        self.assertNotIn(key, str(state))
        self.assertNotIn(SUPERVISOR, str(state))
        reset = await self.post("reset")
        self.assertEqual(reset["device_state"], "idle")
        self.assertEqual(reset["setup"], "login")
        self.assertIsNone(self.service.db.get("device_token"))
        self.assertEqual(self.deleted, [ID])
        self.assertEqual((await self.sensor(key)).status, 401)

    async def test_error_is_recoverable_without_portal_retry_or_redirect(self):
        self.fail_registration = True
        with self.assertLogs("brunata", level="WARNING") as emitted:
            await self.post("discover")
            await self.service.discovery.job
        failed = await self.status()
        self.assertEqual(failed["device_state"], "error")
        self.assertFalse(self.redirected)
        self.assertEqual(failed["data"]["last_month"], 7)
        self.assertFalse(failed["sync_error"])
        self.assertNotIn(SUPERVISOR, str(emitted.output))
        key = self.requests[0][1]["config"]["token"]
        self.assertNotIn(key, str(emitted.output))
        self.fail_registration = False
        await self.post("discover")
        await self.service.discovery.job
        self.assertEqual(self.requests[1], self.requests[0])
        self.assertEqual((await self.status())["device_state"], "ready")

    async def test_reset_while_waiting_does_not_restore_token(self):
        self.hold.clear()
        await self.post("discover")
        key = self.service.db.get("device_token")
        self.assertTrue(key)
        try:
            reset = await asyncio.wait_for(self.post("reset"), timeout=2)
        finally:
            self.hold.set()
        self.assertEqual(reset["device_state"], "idle")
        self.assertEqual((await self.sensor(key)).status, 401)
        self.assertIsNone(self.service.db.get("device_token"))

    async def test_restart_reannounces_only_an_activated_connection(self):
        key = "a" * 32
        from app.model import Store

        db = Store(":memory:")
        db.put(device_token=key)
        with patch("app.server.Store", return_value=db):
            app = create(":memory:", "192.0.2.1")
        async with TestClient(TestServer(app)) as outside:
            for _ in range(100):
                if self.requests:
                    break
                await asyncio.sleep(0.01)
            self.assertEqual(self.requests[0][1]["config"], {"token": key})
            self.assertEqual((await outside.get("/api")).status, 403)
            self.assertEqual((await outside.get("/")).status, 403)
            self.assertEqual((await outside.get("/device/v1")).status, 401)
            valid = await outside.get(
                "/device/v1", headers={"Authorization": "Bearer " + key}
            )
            self.assertEqual(valid.status, 200)
            self.assertIsNone((await valid.json())["last_month"])

    async def test_missing_supervisor_never_exposes_or_fakes_connection(self):
        with patch.dict(os.environ, SUPERVISOR_TOKEN=""):
            state = await self.post("discover")
        self.assertEqual(state["device_state"], "error")
        self.assertFalse(state["device_connected"])
        self.assertEqual(self.requests, [])
