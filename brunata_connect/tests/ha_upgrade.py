"""Restart real HA Core and a local SQLite app across source versions.

Run python -B tests/ha_upgrade.py /path/to/051 from the
target's brunata_connect directory. Each argument is a repository root
containing brunata_connect/app and custom_components/brunata_connect.
"""

import argparse
import asyncio
import json
import multiprocessing
import sys
import tempfile
from datetime import UTC, datetime
from pathlib import Path
from types import MappingProxyType, ModuleType
from unittest.mock import AsyncMock, patch

from aiohttp.test_utils import TestClient, TestServer
from homeassistant import config_entries, core
from homeassistant.components import persistent_notification
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.setup import async_setup_component

DOMAIN = "brunata_connect"
TOKEN = "a" * 32
HOST = "380910bd-brunata-connect"
RENAMED = "sensor.heizung_unser_monat"
EXPECTED = {"last_month": 0, "year_to_date": 125, "forecast_year": 225}
TARIFF = {"price_ct": "12.4", "base_eur": "7.50"}
CHANGES = {"2026-02": {"price_ct": "13.2", "base_eur": "8.00"}}
PAYMENTS = {"2026-01": "32.00", "2026-02": "0.00", "2026-03": "40.00"}
SETTINGS = {"enabled": False, "regular": 8, "check": 22, "time": "06:45", "zone": "Europe/Berlin"}
FORECAST = {f"2026-{month:02}": 10 for month in range(3, 13)}
LOGIN = {"email": "upgrade@example.org", "password": "fixture"}


async def check(hass, app, first, snapshot, restarted=False):
    if first:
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
            options={"sensors": list(EXPECTED)},
        )
        await hass.config_entries.async_add(entry)
    else:
        assert await async_setup_component(hass, DOMAIN, {})
    await hass.async_block_till_done()
    (entry,) = hass.config_entries.async_entries(DOMAIN)
    assert entry.state is config_entries.ConfigEntryState.LOADED, entry.state
    assert entry.data["token"] == TOKEN
    assert set(entry.options["sensors"]) == EXPECTED.keys()
    registry = er.async_get(hass)
    if first:
        original = registry.async_get_entity_id(
            "sensor", DOMAIN, "brunata_koeln_last_month"
        )
        registry.async_update_entity(original, new_entity_id=RENAMED)
        await hass.async_block_till_done()

    (device,) = dr.async_entries_for_config_entry(dr.async_get(hass), entry.entry_id)
    rows = er.async_entries_for_config_entry(registry, entry.entry_id)
    assert len(rows) == len(EXPECTED), "Unexpected or duplicate sensors after restart"
    ids = {}
    for row in rows:
        assert row.device_id == device.id
        key = row.unique_id.removeprefix("brunata_koeln_")
        state = hass.states.get(row.entity_id)
        assert state and float(state.state) == EXPECTED[key], key
        ids[key] = [row.id, row.entity_id]
    assert ids["last_month"][1] == RENAMED
    identity = [entry.entry_id, device.id, ids]
    if first:
        snapshot.write_text(json.dumps(identity))
    else:
        assert json.loads(snapshot.read_text()) == identity, "HA identities changed"

    status = await (await app.get("/api")).json()
    assert status["device_connected"] and status["setup"] == "done"
    months = {"2026-01": 125, "2026-02": 0}
    if restarted:
        months["2025-12"] = 25
    assert status["data"]["monthly_kwh"] == months
    assert status["forecast_kwh"] == FORECAST
    assert status["tariff"] == TARIFF
    assert status["settings"] == SETTINGS
    assert status["tariff_changes"] == CHANGES and status["payments"] == PAYMENTS
    assert status["cost_month_eur"] == "8.00" and status["cost_ytd_eur"] == "31.00"
    assert status["billing"]["paid_eur"] == "32.00"
    assert status["billing"]["balance_eur"] == "-1.00"


async def check_target(hass, app, root):
    from app.model import Store

    snapshot = root / "dismissed.txt"
    restarted = snapshot.exists()
    changes = []

    @core.callback
    def received(kind, items):
        changes.extend((kind, key) for key in items if key.startswith("brunata_connect_"))

    # Observe the first coordinator poll during setup as well as manual refreshes.
    unsubscribe = persistent_notification.async_register_callback(hass, received)
    store = Store(root / "app.sqlite")
    try:
        await check(hass, app, False, root / "identity.json", restarted)
        (entry,) = hass.config_entries.async_entries(DOMAIN)
        notice = f"brunata_connect_{entry.entry_id}_readings"
        previous = store.get("notice_readings")
        if restarted:
            assert previous == snapshot.read_text()
            await entry.runtime_data.async_refresh()
            assert not changes, "Dismissed event returned after Core restart"
        else:
            store.put(notifications={"readings": True, "errors": False})
        month = "2025-11" if restarted else "2025-12"
        store.save({(month, False): 25}, "2026-03-16T09:00:00+01:00", "history")
        current = store.get("notice_readings")
        assert current and current != previous
        await entry.runtime_data.async_refresh()
        await entry.runtime_data.async_refresh()
        assert changes == [(persistent_notification.UpdateType.ADDED, notice)], changes
        persistent_notification.async_dismiss(hass, notice)
        assert changes[-1] == (persistent_notification.UpdateType.REMOVED, notice)
        snapshot.write_text(current)
    finally:
        store.conn.close()
        unsubscribe()


async def stage(source, root, first):
    from ha_core import fresh_core

    from app.model import Store
    from app.server import create

    server = Path(sys.modules["app.server"].__file__).resolve()
    assert server == source / DOMAIN / "app" / "server.py"
    db = root / "app.sqlite"
    if first:
        store = Store(db)
        store.put(
            login=LOGIN, device_token=TOKEN, settings=SETTINGS,
            tariff=TARIFF, tariff_changes=CHANGES, payments=PAYMENTS,
        )
        readings = {(month, True): value for month, value in FORECAST.items()}
        readings.update({("2026-01", False): 125, ("2026-02", False): 0})
        store.save(readings, "2026-03-16T09:00:00+01:00", "history")
        store.conn.close()

    class LocalSession:
        def get(self, url, **kwargs):
            assert url == f"http://{HOST}:8099/device/v1"
            assert kwargs["allow_redirects"] is False
            return app.session.get(app.make_url("/device/v1"), **kwargs)

    hass = core.HomeAssistant(str(root))
    try:
        await fresh_core(hass)
        with (
            patch("app.server.now", return_value=datetime(2026, 3, 16, 8, tzinfo=UTC)),
            patch("app.portal.fetch", side_effect=AssertionError("Unexpected import")) as fetch,
            patch(
                f"custom_components.{DOMAIN}.async_get_clientsession",
                return_value=LocalSession(),
            ),
        ):
            component = sys.modules[f"custom_components.{DOMAIN}"]
            assert Path(component.__file__).resolve().parent == (
                source / "custom_components" / DOMAIN
            )
            async with TestClient(TestServer(create(db, "127.0.0.1", False))) as app:
                if source == Path(__file__).resolve().parents[2] and not first:
                    await check_target(hass, app, root)
                else:
                    await check(hass, app, first, root / "identity.json")
            fetch.assert_not_called()
    finally:
        await hass.async_stop(force=True)
    store = Store(db)
    try:
        assert store.get("login") == LOGIN and store.get("device_token") == TOKEN
    finally:
        store.conn.close()


def run(source, root, first):
    sys.path.insert(0, str(source / DOMAIN))
    if source != Path(__file__).resolve().parents[2]:
        # This stage needs the old app, schema and integration, never a live
        # importer. Stub it before loading the old server and its dependencies.
        offline = ModuleType("app.portal")
        offline.fetch = AsyncMock(side_effect=AssertionError("Unexpected import"))
        sys.modules["app.portal"] = offline
    asyncio.run(stage(source, root, first))


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Assertions must be enabled")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("previous", type=Path, nargs="+")
    target = Path(__file__).resolve().parents[2]
    sources = [*parser.parse_args().previous, target, target]
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        component = root / "custom_components" / DOMAIN
        component.parent.mkdir()
        for index, source in enumerate(sources):
            component.symlink_to(source.resolve() / "custom_components" / DOMAIN)
            version = json.loads((component / "manifest.json").read_text())["version"]
            process = multiprocessing.get_context("spawn").Process(
                target=run, args=(source.resolve(), root, index == 0)
            )
            process.start()
            process.join(timeout=90)
            if process.is_alive():
                process.kill()
                process.join()
                raise SystemExit(f"Upgrade test timed out at {version}")
            if process.exitcode:
                raise SystemExit(f"Upgrade test failed at {version}")
            component.unlink()
            print(f"{version} OK (PID {process.pid})", flush=True)
