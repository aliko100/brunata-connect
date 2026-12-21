import asyncio
import json
import os
import threading
import time

import aiohttp
import paho.mqtt.client as mqtt

from .diagnostics import log

STATE = "brunata_koeln/uvi/heizung"
DEVICE = {
    "identifiers": ["brunata_koeln_uvi"],
    "name": "BRUNATA Köln – Verbrauchsinformation",
}


def discovery():
    for suffix, key, title in (
        ("jahr", "year_to_date", "Abrechnungsjahr"),
        ("monat", "last_month", "letzter Abrechnungsmonat"),
    ):
        uid = "brunata_koeln_heizung_" + suffix
        yield (
            "homeassistant/sensor/brunata_koeln/heizung_" + suffix + "/config",
            {
                "unique_id": uid,
                "default_entity_id": "sensor." + uid,
                "name": "Heizung " + title,
                "state_topic": STATE,
                "device": DEVICE,
                "device_class": "energy",
                "unit_of_measurement": "kWh",
                "value_template": "{{ value_json." + key + " }}",
                "json_attributes_topic": STATE,
            },
        )


async def service():
    headers = {"Authorization": "Bearer " + os.environ["SUPERVISOR_TOKEN"]}
    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=10)) as client:
        async with client.get(
            "http://supervisor/services/mqtt", headers=headers, allow_redirects=False
        ) as r:
            r.raise_for_status()
            return (await r.json())["data"]


class Broker:
    def __init__(self):
        self.online = False
        self.wake = asyncio.Event()
        self.sent = None

    def connect(self, cfg):
        self.ready = threading.Event()
        self.seen = set()
        self.latest = None
        self.history = set()
        self.accepted = False
        client = mqtt.Client(
            mqtt.CallbackAPIVersion.VERSION2, reconnect_on_failure=False
        )
        client.username_pw_set(cfg["username"], cfg["password"])
        if cfg.get("ssl"):
            client.tls_set()

        def connected(c, userdata, flags, reason, props):
            if reason.is_failure:
                self.ready.set()
            else:
                c.subscribe([(k, 1) for k, _ in discovery()] + [(STATE, 1)])

        def subscribed(c, userdata, mid, codes, props):
            self.accepted = bool(codes) and not any(code.is_failure for code in codes)
            self.ready.set()

        def message(c, userdata, msg):
            self.seen.add(msg.topic)
            if msg.topic == STATE and msg.retain:
                try:
                    self.latest = json.loads(msg.payload).get("last_month_period")
                    history = json.loads(msg.payload).get("monthly_kwh", {})
                    self.history = set(history.keys())
                    if not isinstance(self.latest, str):
                        self.latest = "invalid"
                except (ValueError, AttributeError):
                    self.latest = "invalid"

        client.on_connect, client.on_subscribe, client.on_message = (
            connected,
            subscribed,
            message,
        )
        self.client = client
        client.connect(cfg["host"], int(cfg["port"]), 60)
        client.loop_start()
        if not self.ready.wait(10) or not self.accepted:
            raise ConnectionError
        time.sleep(
            1
        )  # Allow retained discovery messages to arrive before creating missing entities.
        self.online = client.is_connected()
        self.sent = None

    def publish(self, payload):
        if (
            self.latest and self.latest > payload["last_month_period"]
        ) or self.history.difference(payload.get("monthly_kwh", {})):
            raise ValueError("newer broker state")
        for topic, body in [*discovery(), (STATE, payload)]:
            if topic != STATE and topic in self.seen:
                continue
            info = self.client.publish(
                topic, json.dumps(body, allow_nan=False), qos=1, retain=True
            )
            info.wait_for_publish(timeout=10)
            if not info.is_published():
                raise ConnectionError
            self.seen.add(topic)
        self.sent = payload

    def close(self):
        self.online = False
        if hasattr(self, "client"):
            self.client.disconnect()
            self.client.loop_stop()

    async def run(self, app):
        try:
            while True:
                self.wake.clear()
                try:
                    if not self.online or not self.client.is_connected():
                        await asyncio.to_thread(self.close)
                        await asyncio.to_thread(self.connect, await service())
                        log.info(
                            "MQTT verbunden. Vorhandene Discovery-Topics=%d",
                            sum(t in self.seen for t, _ in discovery()),
                        )
                    payload = app.payload()
                    if payload and payload != self.sent:
                        await asyncio.to_thread(self.publish, payload)
                        log.info("MQTT Veröffentlichung bestätigt (QoS 1).")
                except ValueError:
                    app.log(
                        "MQTT enthält weitere oder unlesbare Daten. Veröffentlichung gestoppt. Verlauf importieren und prüfen."
                    )
                except Exception:
                    await asyncio.to_thread(self.close)
                    app.log(
                        "MQTT nicht erreichbar. Mosquitto und Supervisor-Dienst prüfen."
                    )
                try:
                    await asyncio.wait_for(self.wake.wait(), 15 if self.online else 60)
                except TimeoutError:
                    pass
        finally:
            await asyncio.to_thread(self.close)
