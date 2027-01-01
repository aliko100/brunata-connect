"""Run real HA WebSocket permission and card billing checks on loopback only."""

import asyncio
import json
import shutil
import tempfile
from datetime import UTC, datetime
from pathlib import Path
from types import MappingProxyType
from unittest.mock import patch

from aiohttp.test_utils import TestClient, TestServer, unused_port
from ha_core import DOMAIN, HOST, SOURCE, fresh_core
from homeassistant import config_entries, core
from homeassistant.auth import auth_manager_from_config
from homeassistant.auth.const import GROUP_ID_READ_ONLY
from homeassistant.components import persistent_notification, websocket_api
from homeassistant.helpers import storage
from homeassistant.setup import async_setup_component

from app.server import Connect, create

LOCAL = "127.0.0.1"
NOW = datetime(2026, 3, 16, 8, tzinfo=UTC)
TOKEN = "a" * 32


async def check_readers(hass, session, base):
    # Core makes the first user the owner regardless of the requested groups.
    await hass.auth.async_create_user("Lokaler Testinhaber")
    for groups in ([GROUP_ID_READ_ONLY], []):
        user = await hass.auth.async_create_user("Lokaler Lesetest", group_ids=groups)
        assert not user.is_admin
        refresh = await hass.auth.async_create_refresh_token(user, client_id=base + "/")
        async with session.ws_connect(base + "/api/websocket") as ws:
            assert (await ws.receive_json())["type"] == "auth_required"
            await ws.send_json({
                "type": "auth",
                "access_token": hass.auth.async_create_access_token(refresh),
            })
            assert (await ws.receive_json())["type"] == "auth_ok"
            await ws.send_json({"id": 1, "type": "brunata_connect/dashboard"})
            reply = await ws.receive_json()
            assert reply["type"] == "result" and reply["id"] == 1
            if not groups:
                assert not reply["success"] and reply["error"]["code"] == "unauthorized"
                assert "result" not in reply
                continue
            assert reply["success"]
            report = reply["result"]
            assert report["data"]["monthly_kwh"] == {"2026-01": 125, "2026-02": 0}
            assert report["cost_month_eur"] == "2.00"
            assert report["cost_ytd_eur"] == "16.50"
            assert report["weather"] == {
                "monthly_degree_days": {"2026-01": 350, "2026-02": 0},
                "status": "ok", "source": "DWD CDC", "method": "VDI 3807 20/15",
                "updated_at": "2026-03-15T11:00:00+00:00",
            }
            assert report["billing"] == {
                "start": "2026-01", "end": "2026-02",
                "paid_eur": "20.35", "balance_eur": "-3.85",
                "reading_gaps": 0, "price_gaps": 0, "payment_gaps": 0,
            }
            assert not any(key in str(report) for key in (
                "password", "token", TOKEN, "tariff", "payments", "@", "Station", "station_id",
            ))


async def check_notices(hass, entry, service):
    changes = []

    @core.callback
    def received(kind, items):
        for key, item in items.items():
            if key.startswith("brunata_connect_"):
                changes.append((kind, key, item["message"]))

    unsubscribe = persistent_notification.async_register_callback(hass, received)
    try:
        db = service.db
        db.put(notifications={"readings": True, "errors": True})
        db.save({("2026-02", False): 55}, NOW.isoformat(), "manual")
        await entry.runtime_data.async_refresh()
        assert not changes, "Corrections must not produce new reading notifications"
        db.save({("2025-12", False): 1234}, NOW.isoformat(), "history")
        await entry.runtime_data.async_refresh()
        assert len(changes) == 1, changes
        _, notice, text = changes.pop()
        assert "Messwert" in text and "1234" not in text and "€" not in text
        assert "notices" not in entry.runtime_data.data
        persistent_notification.async_dismiss(hass, notice)
        changes.clear()
        await entry.runtime_data.async_refresh()
        assert await hass.config_entries.async_reload(entry.entry_id)
        await hass.async_block_till_done()
        assert not changes, "Dismissed event returned after coordinator reload"

        service.message = "Private information must stay in the app"
        service.sync_failure("auto")
        await entry.runtime_data.async_refresh()
        assert not changes
        service.sync_failure("auto")
        await entry.runtime_data.async_refresh()
        assert len(changes) == 1
        _, error, text = changes.pop()
        assert error != notice and "Abruf" in text and "Private" not in text
        db.save({("2025-12", False): 1234}, NOW.isoformat(), "manual")
        await entry.runtime_data.async_refresh()
        assert len(changes) == 1
        kind, cleared, _ = changes.pop()
        assert kind == persistent_notification.UpdateType.REMOVED and cleared == error

        # If HA unloads the integration before the next poll, it still gets
        # one chance to persist the dismissed event before the next setup.
        await fail_delivery_write(entry, db, "2025-11", silent=True)
        assert len(changes) == 1 and changes[0][1] == notice
        persistent_notification.async_dismiss(hass, notice)
        changes.clear()
        assert await hass.config_entries.async_reload(entry.entry_id)
        await hass.async_block_till_done()
        assert not changes, "Dismissed event returned after failed save and reload"
        assert entry.runtime_data.last_update_success
        assert entry.runtime_data.data["last_month"] == 55

        # Leave a new event pending, then stop Core without another poll.
        await fail_delivery_write(entry, db, "2025-10", silent=False)
        assert len(changes) == 1 and changes[0][1] == notice
        persistent_notification.async_dismiss(hass, notice)
        return f"brunata_connect_{entry.entry_id}_notices", db.get("notice_readings")
    finally:
        unsubscribe()


async def fail_delivery_write(entry, db, month, *, silent):
    original = storage.Store.async_save
    failed = []

    async def fail_once(store, data):
        if store.key == f"brunata_connect_{entry.entry_id}_notices" and not failed:
            failed.append(True)
            if not silent:
                raise OSError("Temporary storage failure")
            return
        await original(store, data)

    db.save({(month, False): 12}, NOW.isoformat(), "history")
    with patch.object(storage.Store, "async_save", fail_once):
        await entry.runtime_data.async_refresh()
    assert failed and entry.runtime_data.last_update_success


async def check_save_retry(hass, entry_id, error):
    from custom_components.brunata_connect.notifications import Delivery

    changes = []

    @core.callback
    def received(kind, items):
        changes.extend(key for key in items if key.startswith(f"brunata_connect_{entry_id}_"))

    unsubscribe = persistent_notification.async_register_callback(hass, received)
    try:
        events = {"readings": "b" * 32, "errors": None}
        delivery = Delivery(hass, entry_id)
        with patch.object(delivery.store, "async_save", side_effect=error, return_value=None):
            await delivery.update(events)
        assert changes == [f"brunata_connect_{entry_id}_readings"]
        persistent_notification.async_dismiss(hass, changes[0])
        changes.clear()
        await delivery.update(events)
        await Delivery(hass, entry_id).update(events)
        assert not changes, "Dismissed event returned after a transient storage error"
    finally:
        unsubscribe()


async def exercise(hass, app, service):
    await fresh_core(hass)
    hass.auth = await auth_manager_from_config(hass, [{"type": "homeassistant"}], [])
    port = unused_port()
    config = {"http": {"server_host": [LOCAL], "server_port": port}}
    with patch("homeassistant.components.http.async_get_source_ip", return_value=LOCAL):
        assert await async_setup_component(hass, "websocket_api", config)

    # Without a frontend the integration's registration hook does not run.
    from custom_components.brunata_connect.dashboard import websocket_dashboard

    websocket_api.async_register_command(hass, websocket_dashboard)
    # fresh_core has already fired the startup event before loading HTTP.
    await hass.http.start()
    entry = config_entries.ConfigEntry(
        data={"host": HOST, "token": TOKEN},
        domain=DOMAIN,
        discovery_keys=MappingProxyType({}),
        version=1,
        minor_version=1,
        title="BRUNATA Connect",
        source=config_entries.SOURCE_USER,
        unique_id=DOMAIN,
        subentries_data=None,
        options={"sensors": ["last_month", "year_to_date"]},
    )

    class LocalDevice:
        def get(self, url, **kwargs):
            assert url == f"http://{HOST}:8099/device/v1"
            assert kwargs["allow_redirects"] is False
            return app.session.get(app.make_url("/device/v1"), **kwargs)

    with patch(
        "custom_components.brunata_connect.async_get_clientsession",
        return_value=LocalDevice(),
    ):
        await hass.config_entries.async_add(entry)
        await hass.async_block_till_done()
        assert entry.state is config_entries.ConfigEntryState.LOADED
        await check_readers(hass, app.session, f"http://{LOCAL}:{port}")
        await check_save_retry(hass, "retry", OSError)
        # Core logs some write failures internally and returns normally.
        await check_save_retry(hass, "silent", None)
        return await check_notices(hass, entry, service)


async def main():
    with tempfile.TemporaryDirectory() as temp, patch("app.server.now", return_value=NOW):
        shutil.copytree(SOURCE, Path(temp) / "custom_components" / DOMAIN)
        hass = core.HomeAssistant(temp)
        service = Connect(":memory:")
        service.db.put(
            device_token=TOKEN,
            weather={
                "id": "00001", "name": "Private Station", "updated_at": "2026-03-15T11:00:00+00:00",
                "months": {"2026-01": {"value": 350}, "2026-02": {"value": 0}},
            },
            tariff={"price_ct": "10", "base_eur": "2"},
            payments={"2026-01": "10", "2026-02": "10.35"},
        )
        service.db.save({("2026-01", False): 125, ("2026-02", False): 0}, NOW.isoformat(), "history")
        with patch("app.server.Connect", return_value=service):
            server = TestServer(create(":memory:", LOCAL, False))
        async with TestClient(server) as app:
            try:
                async with asyncio.timeout(45):
                    key, reading = await exercise(hass, app, service)
            finally:
                await hass.async_stop(force=True)
        stored = json.loads((Path(temp) / ".storage" / key).read_text())
        assert stored["data"] == {"readings": reading, "errors": None}, "Stop lost pending delivery"
    print("WebSocket permissions, billing and persistent notifications OK")


if __name__ == "__main__":
    asyncio.run(main())
