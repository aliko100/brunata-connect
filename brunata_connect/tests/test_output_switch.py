"""Run the real publisher and HTTP actions against an isolated MQTT client."""

import asyncio
import json
import threading
from unittest.mock import Mock, patch

from aiohttp.test_utils import AioHTTPTestCase

from app.broker import STATE, discovery
from app.server import Connect, create


class OutputSwitch(AioHTTPTestCase):
    async def get_application(self):
        self.service = Connect(":memory:")
        self.service.db.put(output="mqtt")
        self.save_reading(10)
        with patch("app.server.Connect", return_value=self.service):
            return create(":memory:", "127.0.0.1", False)

    def save_reading(self, kwh):
        self.service.db.save({("2024-01", False): kwh}, "2024-02-01T10:00:00Z", "history")

    async def post(self, action, **fields):
        async with asyncio.timeout(1):
            response = await self.client.post(
                "/api", headers={"X-CSRF": self.service.token},
                json={"action": action, **fields},
            )
            self.assertEqual(response.status, 200)
            return await response.json()

    async def run_switch(self, action, *, resume=False, failed_ack=False):
        broker = self.service.broker
        loop = asyncio.get_running_loop()
        waiting, closed, confirmed = asyncio.Event(), asyncio.Event(), asyncio.Event()
        release = threading.Event()
        timed_out = threading.Event()
        published = []

        def hold_ack(timeout):
            loop.call_soon_threadsafe(waiting.set)
            if not release.wait(5):
                timed_out.set()
            if failed_ack:
                raise TimeoutError

        def publish(topic, body, qos, retain):
            published.append((topic, json.loads(body), qos, retain))
            ack = Mock()
            if len(published) == 1:
                ack.wait_for_publish = hold_ack
            ack.is_published.return_value = True
            return ack

        def log_info(message, *args):
            if "Veröffentlichung bestätigt" in message:
                confirmed.set()

        broker.online = True
        broker.latest = None
        broker.history = set()
        broker.seen = set()
        broker.client = Mock()
        broker.client.publish.side_effect = publish
        broker.client.is_connected.return_value = True
        wait = broker.wake.wait

        async def idle():
            # Observe the run loop after disconnect and any error reporting.
            if not broker.online:
                closed.set()
            await wait()

        broker.wake.wait = idle
        with patch("app.broker.log.info", side_effect=log_info) as info, patch(
            "app.broker.service", side_effect=AssertionError("unexpected reconnect")
        ):
            worker = asyncio.create_task(broker.run(self.service))
            try:
                await asyncio.wait_for(waiting.wait(), 2)
                if action == "reset":
                    status = await self.post("reset")
                else:
                    status = await self.post("output", output="local")
                self.assertEqual(status["output"], "local")
                self.assertFalse(timed_out.is_set(), "Mode switch waited for the broker")
                if resume:
                    self.save_reading(25)
                    await self.post("output", output="mqtt")
                release.set()
                await asyncio.wait_for((confirmed if resume else closed).wait(), 2)
                self.assertEqual(self.service.db.errors(), [])
                successes = [c for c in info.call_args_list if "Veröffentlichung bestätigt" in c.args[0]]
                self.assertEqual(published[0][0], next(discovery())[0])
                if resume:
                    states = [body for topic, body, _, _ in published if topic == STATE]
                    self.assertEqual(states, [self.service.payload()])
                    self.assertEqual(states[0]["last_month"], 25)
                    self.assertTrue(all(qos == 1 and retain for _, _, qos, retain in published))
                else:
                    self.assertEqual(len(published), 1)
                    self.assertIsNone(broker.sent)
                self.assertEqual(len(successes), int(resume))
            finally:
                release.set()
                worker.cancel()
                await asyncio.gather(worker, return_exceptions=True)

    async def test_switch_during_discovery(self):
        await self.run_switch("output")

    async def test_reset_during_discovery(self):
        await self.run_switch("reset")

    async def test_return_to_mqtt_only_sends_fresh_state(self):
        await self.run_switch("output", resume=True)

    async def test_abandoned_ack_failure_is_not_an_outage(self):
        await self.run_switch("output", failed_ack=True)
