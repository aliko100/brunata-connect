"""Exercise fresh setup and sensor changes in an isolated real HA Core.

Run separately with Python 3.14 and the versions listed in TESTS.md. All HTTP
requests are local. Only the portal and Supervisor are test doubles.
"""

import asyncio
import os
import shutil
import tempfile
from contextlib import ExitStack
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch
from uuid import uuid4

from aiohasupervisor.models import Discovery
from aiohttp import web
from aiohttp.test_utils import TestClient, TestServer
from homeassistant import bootstrap, config_entries, core, loader
from homeassistant.components.hassio.discovery import HassIODiscovery
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.setup import async_setup_component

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


async def exercise(hass, app, discovery, stack):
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

    state = await api()
    assert state["setup"] == "login"
    await api("setup", email="test@example.org", password="fixture")
    await wait_for("setup", "sensors")
    await api("discover")
    await wait_for("device_state", "ready")
    assert len(discovery) == 1

    supervisor = SimpleNamespace(
        addons=SimpleNamespace(
            addon_info=AsyncMock(return_value=SimpleNamespace(name="BRUNATA Connect"))
        )
    )
    stack.enter_context(
        patch(
            "homeassistant.components.hassio.discovery.get_supervisor_client",
            return_value=supervisor,
        )
    )
    view = HassIODiscovery(hass)
    await view.async_process_new(discovery[0])
    await hass.async_block_till_done(wait_background_tasks=True)
    flows = hass.config_entries.flow.async_progress_by_handler(DOMAIN)
    assert len(flows) == 1, "Expected exactly one discovery"
    flow_id = flows[0]["flow_id"]
    result = await hass.config_entries.flow.async_configure(flow_id, None)
    assert result["type"] == "form"
    form = result["data_schema"].schema
    assert list(map(str, form)) == ["sensors"]
    selection = next(iter(form)).default()
    assert selection == ["last_month", "year_to_date"]
    assert len(next(iter(form.values())).config["options"]) == 7
    stack.enter_context(
        patch(
            "custom_components.brunata_connect.async_get_clientsession",
            return_value=DeviceSession(),
        )
    )
    result = await hass.config_entries.flow.async_configure(
        flow_id, {"sensors": selection}
    )
    assert result["type"] == "create_entry", result.get("errors", result.get("reason"))
    await hass.async_block_till_done()
    entry = result["result"]
    assert entry.state is config_entries.ConfigEntryState.LOADED, entry.state
    assert (await api("finish_setup"))["device_connected"]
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
                    await exercise(hass, app, messages, stack)
        finally:
            await hass.async_stop(force=True)


if __name__ == "__main__":
    asyncio.run(main())
