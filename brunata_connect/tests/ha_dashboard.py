"""Run real HA WebSocket permission and card billing checks on loopback only."""

import asyncio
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
from homeassistant.components import websocket_api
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
            assert report["billing"] == {
                "start": "2026-01", "end": "2026-02",
                "paid_eur": "20.35", "balance_eur": "-3.85",
                "reading_gaps": 0, "price_gaps": 0, "payment_gaps": 0,
            }
            assert not any(key in str(report) for key in (
                "password", "token", TOKEN, "tariff", "payments", "@",
            ))


async def exercise(hass, app):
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


async def main():
    with tempfile.TemporaryDirectory() as temp, patch("app.server.now", return_value=NOW):
        shutil.copytree(SOURCE, Path(temp) / "custom_components" / DOMAIN)
        hass = core.HomeAssistant(temp)
        service = Connect(":memory:")
        service.db.put(
            device_token=TOKEN,
            tariff={"price_ct": "10", "base_eur": "2"},
            payments={"2026-01": "10", "2026-02": "10.35"},
        )
        service.db.save({("2026-01", False): 125, ("2026-02", False): 0}, NOW.isoformat(), "history")
        with patch("app.server.Connect", return_value=service):
            server = TestServer(create(":memory:", LOCAL, False))
        async with TestClient(server) as app:
            try:
                async with asyncio.timeout(45):
                    await exercise(hass, app)
            finally:
                await hass.async_stop(force=True)
    print("WebSocket: read-only billing and denied access OK")


if __name__ == "__main__":
    asyncio.run(main())
