"""Verify the card in a temporary real Home Assistant frontend on loopback."""

import argparse
import asyncio
import json
import os
import shutil
import socket
import tempfile
import time
from pathlib import Path
from types import MappingProxyType
from unittest.mock import patch

from aiohttp import ClientSession
from aiohttp.test_utils import TestClient, TestServer
from homeassistant import bootstrap, config_entries, core, loader
from homeassistant.auth import auth_manager_from_config
from homeassistant.auth.const import GROUP_ID_ADMIN, GROUP_ID_READ_ONLY
from homeassistant.components.frontend import DATA_EXTRA_MODULE_URL
from homeassistant.components.lovelace import LOVELACE_DATA
from homeassistant.components.onboarding.const import STEPS
from homeassistant.helpers import recorder
from homeassistant.setup import async_setup_component
from playwright.async_api import async_playwright, expect
from visual_qa import NOW, SIZES, fixture

from app.server import create

DOMAIN = "brunata_connect"
CARD = "brunata-connect-card"


async def check_readers(hass, base):
    """Use actual HA groups and the WS endpoint, including a user without rights."""
    async with ClientSession() as session:
        for groups in ([GROUP_ID_READ_ONLY], []):
            user = await hass.auth.async_create_user(
                "Lokaler Lesetest", group_ids=groups
            )
            assert not user.is_admin
            refresh = await hass.auth.async_create_refresh_token(
                user, client_id=base + "/"
            )
            async with session.ws_connect(base + "/api/websocket") as ws:
                assert (await ws.receive_json())["type"] == "auth_required"
                await ws.send_json(
                    {
                        "type": "auth",
                        "access_token": hass.auth.async_create_access_token(refresh),
                    }
                )
                assert (await ws.receive_json())["type"] == "auth_ok"
                await ws.send_json({"id": 1, "type": "brunata_connect/dashboard"})
                result = await ws.receive_json()
                if not groups:
                    assert (
                        not result["success"]
                        and result["error"]["code"] == "unauthorized"
                    )
                    assert "result" not in result
                    continue
                assert (
                    result["success"] and result["result"]["cost_month_eur"] == "77.71"
                )
                assert result["result"]["data"]["monthly_kwh"]["2026-07"] == 0
                assert result["result"]["billing"]["paid_eur"] == "445.50"
                assert result["result"]["billing"]["balance_eur"] == "-3.85"
                assert all(
                    key not in str(result)
                    for key in ("password", "token", "tariff", "payments", "@")
                )
    print("Zugriff geprüft mit zwei nicht administrativen Testkonten", flush=True)


async def run(hass, app, port, output):
    loader.async_setup(hass)
    recorder.async_initialize_recorder(hass)
    hass.config.skip_pip = True
    hass.config.language = "de"
    hass.config.time_zone = "Europe/Berlin"
    config = {
        "http": {"server_host": ["127.0.0.1"], "server_port": port},
        "frontend": {},
        "lovelace": {},
    }
    hass.config_entries = config_entries.ConfigEntries(hass, config)
    await loader.async_get_custom_components(hass)
    assert await bootstrap.async_load_base_functionality(hass)
    hass.auth = await auth_manager_from_config(hass, [{"type": "homeassistant"}], [])
    for dep in (
        "homeassistant",
        "persistent_notification",
        "sensor",
        "http",
        "brands",
        "labs",
        "recorder",
        "frontend",
    ):
        assert await async_setup_component(hass, dep, config), dep
    await hass.async_start()
    print("Core started", flush=True)
    entry = config_entries.ConfigEntry(
        data={"host": "380910bd-brunata-connect", "token": "a" * 32},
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

    class Local:
        def get(self, url, **kwargs):
            assert url == "http://380910bd-brunata-connect:8099/device/v1"
            return app.session.get(app.make_url("/device/v1"), **kwargs)

    with patch(
        "custom_components.brunata_connect.async_get_clientsession",
        return_value=Local(),
    ):
        await hass.config_entries.async_add(entry)
        await hass.async_block_till_done()
        print(
            "entry",
            entry.state,
            "front",
            hass.data[DATA_EXTRA_MODULE_URL].urls,
            flush=True,
        )
        assert entry.state is config_entries.ConfigEntryState.LOADED
        assert any(
            "brunata-connect-card" in url
            for url in hass.data[DATA_EXTRA_MODULE_URL].urls
        )
        dash = hass.data[LOVELACE_DATA].dashboards["dashboard-test"]
        view = {
            "title": "Heizung",
            "path": "heizung",
            "type": "masonry",
            "cards": [{"type": "custom:brunata-connect-card"}],
        }
        section = {
            "title": "Abschnitte",
            "path": "abschnitte",
            "type": "sections",
            "sections": [{"type": "grid", "cards": view["cards"]}],
        }
        await dash.async_save({"title": "Wohnung", "views": [view, section]})
        base = "http://127.0.0.1:" + str(port)
        user = await hass.auth.async_create_user(
            "Lokaler Test", group_ids=[GROUP_ID_ADMIN]
        )
        await check_readers(hass, base)
        async with async_playwright() as pw:
            browser = await pw.chromium.launch(executable_path=os.getenv("CHROMIUM"))
            context = await browser.new_context(
                viewport={"width": 1024, "height": 900},
                locale="de-DE",
                service_workers="block",
            )

            async def local_only(route):
                if route.request.url.startswith(
                    base + "/"
                ) and not route.request.url.startswith(base + "/api/brands/"):
                    await route.continue_()
                else:
                    await route.abort()

            await context.route("**/*", local_only)
            refresh = await hass.auth.async_create_refresh_token(
                user, client_id=base + "/"
            )
            params = {
                "access_token": hass.auth.async_create_access_token(refresh),
                "refresh_token": refresh.token,
                "expires": int(time.time() * 1000) + 1200000,
                "expires_in": 1200,
                "token_type": "Bearer",
                "hassUrl": base,
                "clientId": base + "/",
            }
            await context.add_init_script(
                'localStorage.setItem("hassTokens",JSON.stringify('
                + json.dumps(params)
                + '));localStorage.setItem("selectedLanguage", JSON.stringify("de"));'
            )
            page = await context.new_page()
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e).split("?")[0][:130]))
            page.set_default_timeout(7000)
            await page.goto(base + "/dashboard-test/heizung")
            try:
                card = page.locator(CARD)
                await card.locator("#bars button").first.wait_for(timeout=18000)
                confirm = page.get_by_role(
                    "dialog", name="Neue HTTP-Serverkonfiguration bestätigen"
                )
                if await confirm.is_visible():
                    await page.get_by_role(
                        "button", name="Bestätigen", exact=True
                    ).click(timeout=5000)
                await page.wait_for_timeout(500)
                print("Karte sichtbar", flush=True)
                # Keep the last reading selected after dismissing the local HTTP dialog.
                await page.mouse.move(2, 2)
                await page.screenshot(path=output / "dashboard.png")
                await page.set_viewport_size({"width": 1024, "height": 900})
                for mode in ("dark", "light"):
                    await page.emulate_media(color_scheme=mode, reduced_motion="reduce")
                    await expect(card).to_have_attribute("data-scheme", mode)
                    for w, h in SIZES.items():
                        await page.set_viewport_size({"width": w, "height": h})
                        await page.wait_for_timeout(350)
                        await expect(card.locator("#month")).to_have_text("406,7 kWh")
                        await expect(card.locator("#monthCost")).to_contain_text(
                            "77,71"
                        )
                        await expect(card.locator("#totalCost")).to_contain_text(
                            "441,65"
                        )
                        await expect(card.locator("#paidAmount")).to_contain_text(
                            "445,50"
                        )
                        await expect(card.locator("#balance")).to_have_text(
                            "Guthaben ca. 3,85 €"
                        )
                        bounds = await card.bounding_box()
                        print(mode, w, "card width", int(bounds["width"]), flush=True)
                        assert (
                            bounds["x"] >= 0
                            and bounds["x"] + bounds["width"] <= w + 0.5
                        )
                        assert await card.evaluate(
                            "node=>node.scrollWidth<=node.clientWidth+1"
                        )
                        await page.screenshot(
                            path=output / f"dashboard-{w}-{mode}.png",
                            animations="disabled",
                            full_page=True,
                        )
                await page.set_viewport_size({"width": 1024, "height": 900})
                await page.get_by_role("button", name="Dashboard bearbeiten").click(
                    timeout=6000
                )
                await page.get_by_role(
                    "button", name="Karte hinzufügen", exact=True
                ).click(timeout=5000)
                await page.get_by_role("tab", name="Nach Karte").click(timeout=5000)
                await page.get_by_role("textbox").first.fill("BRUNATA", timeout=5000)
                await page.get_by_role(
                    "button", name="BRUNATA Connect", exact=True
                ).click(timeout=5000)
                await page.get_by_role("textbox", name="Titel", exact=True).fill(
                    "Heizung kompakt"
                )
                await page.get_by_role("switch", name="Monatsvergleich anzeigen").press(
                    "Space"
                )
                await page.get_by_role(
                    "switch", name="Kosten und Abschläge anzeigen"
                ).press("Space")
                await expect(
                    page.get_by_role("heading", name="Heizung kompakt")
                ).to_be_visible()
                await page.wait_for_timeout(500)
                await page.screenshot(path=output / "editor.png")
                await page.get_by_role("button", name="Speichern", exact=True).click()
                await page.get_by_role("button", name="Fertig", exact=True).click()
                await expect(card).to_have_count(2)
                await page.reload()
                await expect(card).to_have_count(2)
                compact = page.locator(CARD).filter(has_text="Heizung kompakt")
                await expect(compact.locator("#month")).to_have_text("406,7 kWh")
                await expect(compact.locator("#chart")).to_be_hidden()
                assert "€" not in await compact.locator("ha-card").inner_text()
                assert not errors, errors
                await page.screenshot(path=output / "saved.png", full_page=True)
                print(
                    "Karte per Editor hinzugefügt und nach Neuladen geprüft", flush=True
                )
                await page.goto(base + "/dashboard-test/abschnitte")
                await expect(card).to_have_count(1)
                await expect(card.locator("#month")).to_have_text("406,7 kWh")
                await page.set_viewport_size({"width": 360, "height": 800})
                await page.wait_for_timeout(350)
                await page.evaluate("window.scrollTo(0,0)")
                await page.screenshot(path=output / "sections.png", full_page=True)
                await card.locator("#bars button").first.focus()
                await page.keyboard.press("End")
                await expect(card.get_by_role("tooltip")).to_contain_text("Prognose")
                await page.screenshot(path=output / "sections-focus.png")
                await expect(card.get_by_role("tooltip")).to_be_in_viewport()
                assert not errors, errors
                print("Abschnittsansicht und Tastatur geprüft", flush=True)
            except Exception:
                await page.screenshot(path=output / "failure.png", full_page=True)
                raise
            finally:
                await browser.close()


async def main(output):
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as temp:
        path = Path(temp)
        store = path / ".storage"
        store.mkdir()
        (store / "lovelace_dashboards").write_text(
            json.dumps(
                {
                    "version": 1,
                    "minor_version": 1,
                    "key": "lovelace_dashboards",
                    "data": {
                        "items": [
                            {
                                "id": "dashboard_test",
                                "url_path": "dashboard-test",
                                "title": "Wohnung",
                                "show_in_sidebar": True,
                                "require_admin": False,
                                "mode": "storage",
                            }
                        ]
                    },
                }
            )
        )
        (store / "onboarding").write_text(
            json.dumps(
                {
                    "version": 4,
                    "minor_version": 1,
                    "key": "onboarding",
                    "data": {"done": STEPS},
                }
            )
        )
        shutil.copytree(
            Path(__file__).resolve().parents[2] / "custom_components" / DOMAIN,
            path / "custom_components" / DOMAIN,
            ignore=shutil.ignore_patterns("__pycache__"),
        )
        hass = core.HomeAssistant(temp)
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        service = fixture("dashboard", NOW)
        service.db.put(device_token="a" * 32)
        try:
            with (
                patch("app.server.now", return_value=NOW),
                patch("app.server.Connect", return_value=service),
            ):
                async with TestClient(
                    TestServer(create(":memory:", "127.0.0.1", False))
                ) as app:
                    async with asyncio.timeout(135):
                        await run(hass, app, port, output)
        finally:
            await hass.async_stop(force=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    asyncio.run(main(parser.parse_args().output))
