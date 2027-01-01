"""Exercise fresh setup and sensor changes in an isolated real HA Core.

Run separately with Python 3.14 and the versions listed in TESTS.md. All HTTP
requests are local. Only the portal and Supervisor are test doubles.
"""

import asyncio
import json
import os
import shutil
import sys
import tempfile
from contextlib import ExitStack
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

from aiohasupervisor.models import Discovery
from aiohttp import web
from aiohttp.test_utils import TestClient, TestServer
from homeassistant import bootstrap, config_entries, core, loader
from homeassistant.components.hassio.discovery import HassIODiscovery
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.setup import async_setup_component
from test_provision import Supervisor, catalog

from app.server import create

DOMAIN = "brunata_connect"
SLUG = "380910bd_brunata_connect"
HOST = "380910bd-brunata-connect"
SOURCE = Path(__file__).resolve().parents[2] / "custom_components" / DOMAIN


async def fresh_core(hass):
    loader.async_setup(hass)
    hass.config.skip_pip = True
    hass.config.language = "de"
    hass.config_entries = config_entries.ConfigEntries(hass, {})
    assert DOMAIN in await loader.async_get_custom_components(hass)
    assert await bootstrap.async_load_base_functionality(hass)
    for dependency in ("persistent_notification", "sensor"):
        assert await async_setup_component(hass, dependency, {})
    await hass.async_start()


async def exercise(hass, app, discovery, stack, guided):
    async def api(action=None, **values):
        if not action:
            return await (await app.get("/api")).json()
        state = await api()
        response = await app.post(
            "/api",
            headers={"X-CSRF": state["csrf"]},
            json={"action": action, **values},
        )
        assert response.status == 200
        return await response.json()

    async def wait_for(field, value):
        async with asyncio.timeout(8):
            while (await api())[field] != value:
                await asyncio.sleep(0.02)

    class DeviceSession:
        def get(self, url, **kwargs):
            assert url == f"http://{HOST}:8099/device/v1"
            assert kwargs["allow_redirects"] is False
            return app.session.get(app.make_url("/device/v1"), **kwargs)

    supervisor = Supervisor()
    version = json.loads((SOURCE / "manifest.json").read_text())["version"]
    supervisor.pending = [catalog(version=version)]
    supervisor.discovery = SimpleNamespace(list=AsyncMock(return_value=discovery))
    # Explicit doubles for the Supervisor service and the internal app hostname.
    stack.enter_context(
        patch(
            "homeassistant.components.hassio.discovery.get_supervisor_client",
            return_value=supervisor,
        )
    )
    stack.enter_context(
        patch(
            "homeassistant.components.hassio.get_supervisor_client",
            return_value=supervisor,
        )
    )
    stack.enter_context(
        patch(
            "custom_components.brunata_connect.async_get_clientsession",
            return_value=DeviceSession(),
        )
    )
    stack.enter_context(
        patch(
            "custom_components.brunata_connect.config_flow.async_get_clientsession",
            return_value=DeviceSession(),
        )
    )
    stack.enter_context(
        patch("custom_components.brunata_connect.config_flow.POLL_INTERVAL", 0.05)
    )
    hass.config.components.add("hassio")
    hass.config.internal_url = "http://ha.test:8123"
    manager = hass.config_entries.flow
    assert (await api())["setup"] == "login"
    if guided:
        init = await manager.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_USER}
        )
        assert init.get("step_id") == "confirm_app", init.get("reason")
        # A browser can disappear without sending DELETE. A fresh explicit
        # setup must recover the invisible user flow, without writing twice.
        lost = init["flow_id"]
        assert not supervisor.writes
        init = await manager.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_USER}
        )
        assert init.get("step_id") == "confirm_app", init.get("reason")
        assert init["flow_id"] != lost
        assert len(manager.async_progress_by_handler(DOMAIN)) == 1
        flow_id = init["flow_id"]
        progress = await manager.async_configure(flow_id, {})
        assert progress["type"] == "progress"
        await hass.async_block_till_done()
        external = await manager.async_configure(flow_id)
        assert external["type"] == "external", external.get("reason")
        assert external["url"] == f"http://ha.test:8123/app/{SLUG}"
        assert supervisor.writes == [
            ("add", "https://github.com/aliko100/brunata-connect"),
            ("install", SLUG),
            ("start", SLUG),
        ]
        assert supervisor.installed[SLUG].version == version
        supervisor.installed[SLUG].name = "BRUNATA Connect"
        print("Consent, single install, start and protected app tab OK")
    else:
        supervisor.addon_info = AsyncMock(
            return_value=SimpleNamespace(name="BRUNATA Connect")
        )
    await api("setup", email="test@example.org", password="fixture")
    await wait_for("setup", "sensors")
    await wait_for("device_state", "ready")
    assert len(discovery) == 1
    view = HassIODiscovery(hass)
    await view.async_process_new(discovery[0])
    if guided:
        async with asyncio.timeout(5):
            while manager.async_get(flow_id)["step_id"] != "ready":
                await asyncio.sleep(0.01)
    await hass.async_block_till_done(wait_background_tasks=True)
    flows = manager.async_progress_by_handler(DOMAIN)
    assert len(flows) == 1, "Expected exactly one discovery"
    if guided:
        assert flows[0]["flow_id"] == flow_id
    else:
        assert not supervisor.writes
    flow_id = flows[0]["flow_id"]
    result = await hass.config_entries.flow.async_configure(flow_id, None)
    assert result["type"] == "form"
    form = result["data_schema"].schema
    assert list(map(str, form)) == ["sensors"]
    selection = next(iter(form)).default()
    assert selection == ["last_month", "year_to_date"]
    assert len(next(iter(form.values())).config["options"]) == 7
    assert (await api())["setup"] == "sensors"
    if guided:
        resumed = await manager.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_USER}
        )
        assert resumed.get("step_id") == "user", resumed.get("reason")
        assert resumed["flow_id"] != flow_id
        assert len(manager.async_progress_by_handler(DOMAIN)) == 1
        assert len(supervisor.writes) == 3
        flow_id = resumed["flow_id"]
        print("Lost setup tab recovered before consent and after import OK")
    result = await hass.config_entries.flow.async_configure(
        flow_id, {"sensors": selection}
    )
    assert result["type"] == "create_entry", result.get("errors", result.get("reason"))
    await hass.async_block_till_done()
    entry = result["result"]
    assert entry.state is config_entries.ConfigEntryState.LOADED, entry.state
    after = await api()
    assert after["device_connected"] and after["setup"] == "done"
    print(
        "Portal import, Supervisor discovery, single sensor field and two defaults OK"
    )

    def entities():
        registry = er.async_get(hass)
        rows = er.async_entries_for_config_entry(registry, entry.entry_id)
        devices = dr.async_entries_for_config_entry(dr.async_get(hass), entry.entry_id)
        assert len(devices) == 1
        assert all(row.device_id == devices[0].id for row in rows)
        return {
            row.unique_id.removeprefix("brunata_koeln_"): hass.states.get(row.entity_id)
            for row in rows
        }

    before = entities()
    assert set(before) == set(selection)
    assert float(before["last_month"].state) == 0
    assert float(before["year_to_date"].state) == 125
    assert before["last_month"].attributes["unit_of_measurement"] == "kWh"
    assert "Heizverbrauch" in before["last_month"].attributes["friendly_name"]
    print("One device with two named entities, kWh and a genuine zero OK")

    # Use the real HA registry and the same callback that serves the dashboard.
    from custom_components.brunata_connect.dashboard import websocket_dashboard

    connection = MagicMock()
    connection.user.is_admin = False
    connection.user.permissions.check_entity.return_value = False

    def request_dashboard():
        connection.reset_mock()
        websocket_dashboard(hass, connection, {"id": 8, "type": "brunata_connect/dashboard"})

    request_dashboard()
    connection.send_result.assert_not_called()
    connection.send_error.assert_called_once()
    connection.user.permissions.check_entity.assert_called_once_with(
        before["last_month"].entity_id, "read"
    )
    connection.user.permissions.check_entity.return_value = True
    request_dashboard()
    result = connection.send_result.call_args.args[1]
    assert result["entity_id"] == before["last_month"].entity_id
    assert result["data"]["monthly_kwh"] == {"2026-01": 125, "2026-02": 0}
    assert "token" not in str(result) and "password" not in str(result)
    assert "monthly_kwh" not in before["last_month"].attributes
    coordinator = entry.runtime_data
    report = coordinator.data["dashboard"]
    climate = {
        "method": "VDI 3807 20/15", "source": "DWD CDC", "status": "ok",
        "monthly_degree_days": {"2026-01": 300}, "updated_at": "2026-03-16T08:00:00+00:00",
    }
    coordinator.data["dashboard"] = {
        **report, "weather": {
            **climate, "station_id": "00001", "station_name": "West",
            "monthly_degree_days": {"2026-01": 300, "2024-12": 400},
        },
    }
    request_dashboard()
    assert connection.send_result.call_args.args[1]["weather"] == climate
    for status in ("unavailable", "pending", "ok", "partial"):
        for stamp in (None, climate["updated_at"]):
            weather = {**climate, "status": status, "updated_at": stamp}
            coordinator.data["dashboard"] = {**report, "weather": weather}
            request_dashboard()
            projected = connection.send_result.call_args.args[1]["weather"]
            if status == "unavailable" or stamp is None:
                assert projected["monthly_degree_days"] == {}
                assert projected["status"] == ("pending" if status == "pending" else "unavailable")
            else:
                assert projected == weather
    for invalid in (
        {"monthly_degree_days": {"2026-01": True}}, {"monthly_degree_days": {"2026-01": -1}},
        {"source": "sensitive"}, {"updated_at": "private"}, {"status": []},
    ):
        coordinator.data["dashboard"] = {**report, "weather": {**climate, **invalid}}
        request_dashboard()
        assert connection.send_result.call_args.args[1]["weather"] is None
    # The card must handle a previous 0.4 app and project only billing totals.
    coordinator.data["dashboard"] = {k:v for k,v in report.items() if k != "billing"}
    request_dashboard()
    assert connection.send_result.call_args.args[1].get("billing") is None
    summary = {
        "start": "2026-01", "end":"2026-02", "paid_eur":"23.00", "balance_eur":"1.13",
        "reading_gaps":0,"price_gaps":0,"payment_gaps":0,
    }
    coordinator.data["dashboard"] = {
        **report, "billing": {**summary,"payments":{"2026-01":"23"},"token":"private"},
    }
    request_dashboard()
    assert connection.send_result.call_args.args[1]["billing"] == summary
    for invalid in (
        {"end": "2025-02"}, {"paid_eur": {"payments": {}}}, {"price_gaps": 1},
    ):
        coordinator.data["dashboard"] = {**report, "billing": {**summary, **invalid}}
        request_dashboard()
        assert connection.send_result.call_args.args[1]["billing"] is None
    connection.user.permissions.check_entity.return_value = False
    request_dashboard()
    connection.send_result.assert_not_called()
    connection.user.permissions.check_entity.return_value = True
    for incomplete in (None, {}, {**report, "monthly_kwh": []}):
        coordinator.data["dashboard"] = incomplete
        request_dashboard()
        connection.send_result.assert_not_called()
        assert connection.send_error.call_args.args[1] == "update_required"
    coordinator.data["dashboard"] = report
    original = before["last_month"].entity_id
    renamed = "sensor.heizung_unser_monat"
    registry = er.async_get(hass)
    registry.async_update_entity(original, new_entity_id=renamed)
    await hass.async_block_till_done()
    request_dashboard()
    connection.user.permissions.check_entity.assert_called_once_with(renamed, "read")
    assert connection.send_result.call_args.args[1]["entity_id"] == renamed
    registry.async_update_entity(renamed, new_entity_id=original)
    await hass.async_block_till_done()
    print("Card follows monthly sensor permission and renames, rejects incomplete data OK")

    async def select(keys):
        options = await hass.config_entries.options.async_init(entry.entry_id)
        assert list(map(str, options["data_schema"].schema)) == ["sensors"]
        changed = await hass.config_entries.options.async_configure(
            options["flow_id"], {"sensors": keys}
        )
        assert changed["type"] == "create_entry"
        await hass.async_block_till_done()
        assert entry.state is config_entries.ConfigEntryState.LOADED
        assert set(entities()) == set(keys)

    all_keys = list(next(iter(form.values())).config["options"])
    await select(all_keys)
    assert entities()["last_month_period"].state == "2026-02"
    assert entities()["change_percent"].state == "unknown"
    assert entities()["sync_at"].state.startswith("2026-03-16")
    await select(["year_to_date", "sync_at"])
    assert hass.states.get(before["last_month"].entity_id) is None
    request_dashboard()
    connection.send_result.assert_not_called()
    connection.send_error.assert_called_once()
    assert entities()["year_to_date"].entity_id == before["year_to_date"].entity_id
    await view.async_process_new(discovery[0])
    await hass.async_block_till_done(wait_background_tasks=True)
    assert len(hass.config_entries.async_entries(DOMAIN)) == 1
    assert not hass.config_entries.flow.async_progress_by_handler(DOMAIN)
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert set(entities()) == {"year_to_date", "sync_at"}
    print("Selection 2 -> 7 -> 2, deselection, rediscovery and reload OK")


async def main():
    messages = []

    async def register(request):
        assert request.headers["Authorization"] == "Bearer fixture"
        body = await request.json()
        assert body["service"] == DOMAIN
        assert set(body["config"]) == {"token"}
        uid = uuid4()
        messages.append(
            Discovery(addon=SLUG, service=DOMAIN, uuid=uid, config=body["config"])
        )
        return web.json_response({"result": "ok", "data": {"uuid": uid.hex}})

    supervisor = web.Application()
    supervisor.router.add_post("/discovery", register)
    with tempfile.TemporaryDirectory() as temp, ExitStack() as stack:
        shutil.copytree(
            SOURCE,
            Path(temp) / "custom_components" / DOMAIN,
            ignore=shutil.ignore_patterns("__pycache__"),
        )
        hass = core.HomeAssistant(temp)
        stack.enter_context(patch.dict(os.environ, SUPERVISOR_TOKEN="fixture"))
        stack.enter_context(
            patch("app.server.now", return_value=datetime(2026, 3, 16, 8, tzinfo=UTC))
        )
        stack.enter_context(
            patch(
                "app.portal.fetch",
                return_value={("2026-01", False): 125, ("2026-02", False): 0},
            )
        )
        try:
            await fresh_core(hass)
            async with (
                TestServer(supervisor) as endpoint,
                TestClient(TestServer(create(":memory:", "127.0.0.1", False))) as app,
            ):
                stack.enter_context(
                    patch("app.discovery.URL", str(endpoint.make_url("/discovery")))
                )
                async with asyncio.timeout(45):
                    await exercise(
                        hass, app, messages, stack, "--discovery" not in sys.argv
                    )
        finally:
            await hass.async_stop(force=True)


if __name__ == "__main__":
    asyncio.run(main())
