"""Run the custom component against isolated HA boundary doubles."""

import asyncio
import importlib
import json
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

ROOT = Path(__file__).resolve().parents[2]
COMPONENT = ROOT / "custom_components" / "brunata_connect"
SLUG = "380910bd_brunata_connect"
HOST = "380910bd-brunata-connect"
TOKEN = "a" * 32
VALUES = {
    "last_month": 0,
    "year_to_date": None,
    "prior_year_same_period": 50,
    "change_percent": None,
    "forecast_year": 123,
    "last_month_period": "2026-03",
    "sync_at": "2026-04-04T06:00:00+00:00",
}


class Flow:
    def __init_subclass__(cls, **kwargs):
        pass

    def async_show_form(self, **kwargs):
        return kwargs

    def async_abort(self, **kwargs):
        return kwargs

    def async_create_entry(self, **kwargs):
        return kwargs

    def async_show_progress(self, **kwargs):
        return {"type": "progress", **kwargs}

    def async_show_progress_done(self, **kwargs):
        return {"type": "progress_done", **kwargs}

    def async_external_step(self, **kwargs):
        return {"type": "external", **kwargs}

    def async_external_step_done(self, **kwargs):
        return {"type": "external_done", **kwargs}

    def _async_in_progress(self):
        return []


class Entity:
    def __init__(self, coordinator):
        self.coordinator = coordinator


def load_component():
    modules = {
        name: MagicMock()
        for name in (
            "probatio",
            "aiohasupervisor",
            "homeassistant",
            "homeassistant.core",
            "homeassistant.loader",
            "homeassistant.exceptions",
            "homeassistant.const",
            "homeassistant.helpers",
            "homeassistant.data_entry_flow",
            "homeassistant.helpers.network",
            "homeassistant.helpers.config_entry_oauth2_flow",
            "homeassistant.components",
            "homeassistant.components.hassio",
            "homeassistant.helpers.aiohttp_client",
            "homeassistant.helpers.update_coordinator",
            "homeassistant.components.sensor",
            "homeassistant.helpers.device_registry",
        )
    }
    modules["probatio"].Schema = dict
    modules["probatio"].Required = lambda name, default=(): (name, tuple(default))
    modules["homeassistant.core"].callback = lambda fn: fn
    modules["homeassistant.loader"].async_get_loaded_integration.return_value.version = "1.0.0-RC1"
    modules["homeassistant.exceptions"].HomeAssistantError = RuntimeError
    modules["homeassistant"].config_entries.SOURCE_IGNORE = "ignore"
    modules["homeassistant"].config_entries.SOURCE_USER = "user"
    modules["homeassistant.data_entry_flow"].UnknownFlow = LookupError
    modules["homeassistant.helpers.network"].NoURLAvailableError = ValueError
    modules[
        "homeassistant.helpers.config_entry_oauth2_flow"
    ].HEADER_FRONTEND_BASE = "HA-Frontend-Base"
    modules["homeassistant"].config_entries.ConfigFlow = Flow
    modules["homeassistant"].config_entries.OptionsFlowWithReload = Flow
    modules["homeassistant.helpers"].selector.SelectSelector = dict
    modules["homeassistant.helpers"].selector.SelectSelectorConfig = dict
    modules["homeassistant.helpers.update_coordinator"].UpdateFailed = RuntimeError
    modules["homeassistant.helpers.update_coordinator"].CoordinatorEntity = Entity
    modules["homeassistant.components.sensor"].SensorEntity = object
    modules["aiohasupervisor"].SupervisorError = OSError
    with (
        patch.dict(sys.modules, modules),
        patch.object(sys, "path", [str(ROOT), *sys.path]),
    ):
        flow = importlib.import_module("custom_components.brunata_connect.config_flow")
        sensor = importlib.import_module("custom_components.brunata_connect.sensor")
        component = importlib.import_module("custom_components.brunata_connect")
    return flow, sensor, component, modules


flow, sensor, component, modules = load_component()


def message(slug=SLUG, token=TOKEN):
    return SimpleNamespace(
        slug=slug,
        addon=slug,
        config={"token": token},
        service="brunata_connect",
        name="BRUNATA Connect",
    )


class SensorFlow(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.enterContext(patch.dict(sys.modules, modules))
        self.flow = flow.BrunataFlow()
        self.flow.context = {}
        self.flow.flow_id = "guided-flow"
        self.flow.hass = MagicMock()
        self.flow.hass.config.components = {"hassio"}
        self.flow.hass.async_create_task = asyncio.create_task
        self.flow.hass.async_create_background_task = lambda coro, *a, **k: (
            asyncio.create_task(coro)
        )
        self.flow.hass.config_entries.flow.async_configure = AsyncMock()
        modules["homeassistant.helpers"].http.current_request.get.return_value = None
        modules[
            "homeassistant.helpers.network"
        ].get_url.return_value = "http://ha.test:8123"
        self.flow.async_set_unique_id = AsyncMock(return_value=None)
        self.flow._abort_if_unique_id_configured = MagicMock()
        self.flow.async_update_reload_and_abort = MagicMock()
        self.discovery = AsyncMock(return_value=[message()])
        supervisor = modules["homeassistant.components.hassio"].get_supervisor_client
        supervisor.return_value.discovery.list = self.discovery
        self.enterContext(patch.object(sensor, "er"))
        self.session = MagicMock()
        component.async_get_clientsession.return_value = self.session
        self.response = self.session.get.return_value.__aenter__.return_value
        self.response.status = 200
        self.response.json = AsyncMock(return_value=VALUES)

    def test_discovery_uses_local_app_icon(self):
        icon = COMPONENT / "brand" / "icon.png"
        self.assertEqual(
            icon.read_bytes(), (ROOT / "brunata_connect/icon.png").read_bytes()
        )

    async def test_discovery_title_complements_the_brand_in_both_languages(self):
        await self.flow.async_step_hassio(message())
        placeholders = self.flow.context["title_placeholders"]
        self.assertTrue(placeholders)
        for language in ("de", "en"):
            texts = json.loads(
                (COMPONENT / "translations" / f"{language}.json").read_text()
            )
            title = texts["config"]["flow_title"].format(**placeholders)
            self.assertNotIn(TOKEN, title)
            self.assertNotIn(title, ("", "brunata_connect", "BRUNATA Connect"))

    async def test_hassio_offers_only_sensors_and_pins_request(self):
        form = await self.flow.async_step_hassio(message())
        self.assertNotIn(TOKEN, str(form))
        self.assertEqual(
            list(form["data_schema"]), [("sensors", ("last_month", "year_to_date"))]
        )
        field = next(iter(form["data_schema"].values()))
        self.assertEqual(set(field["options"]), set(VALUES))
        self.assertTrue(field["multiple"])
        submit = getattr(self.flow, "async_step_" + form["step_id"])
        result = await submit({"sensors": ["forecast_year"]})
        self.assertEqual(result["options"], {"sensors": ["forecast_year"]})
        self.assertEqual(result["data"], {"host": HOST, "token": TOKEN})
        args, kwargs = self.session.get.call_args
        self.assertEqual(args, ("http://380910bd-brunata-connect:8099/device/v1",))
        self.assertFalse(kwargs["allow_redirects"])
        self.assertEqual(kwargs["headers"], {"Authorization": "Bearer " + TOKEN})

    async def test_manual_uses_only_supervisor_messages_for_this_service(self):
        other = message()
        other.service = "other"
        self.discovery.return_value = [
            other,
            message("other"),
            message("local_brunata_connect"),
        ]
        await self.flow.async_step_user()
        result = await self.flow.async_step_user({"sensors": ["sync_at"]})
        self.assertEqual(result["data"]["host"], "local-brunata-connect")
        self.assertEqual(result["options"], {"sensors": ["sync_at"]})

    async def test_untrusted_or_invalid_never_connects(self):
        for info in (message("other"), message(token="broken"), message(token=None)):
            result = await self.flow.async_step_hassio(info)
            self.assertIn("reason", result)
        self.session.get.assert_not_called()

    async def test_ambiguous_or_invalid_discovery_never_offers_a_new_install(self):
        self.discovery.return_value = [message(), message("local_brunata_connect")]
        self.assertEqual(await self.flow.async_step_user(), {"reason": "multiple_apps"})
        self.discovery.return_value = [message(token=None)]
        self.assertEqual(
            await self.flow.async_step_user(), {"reason": "invalid_discovery"}
        )
        self.session.get.assert_not_called()

    async def test_no_supervisor_writes_before_consent_and_no_password_in_ha(self):
        self.discovery.return_value = []
        client = modules[
            "homeassistant.components.hassio"
        ].get_supervisor_client.return_value
        client.reset_mock()
        result = await self.flow.async_step_user()
        self.assertEqual(result["step_id"], "confirm_app")
        self.assertEqual(result["data_schema"], {})
        self.assertEqual(len(client.mock_calls), 1)
        self.flow.async_remove()
        self.assertEqual(len(client.mock_calls), 1)

    async def prepare_app(self, slug=SLUG, error=None):
        self.discovery.return_value = []
        first = await self.flow.async_step_user()
        self.assertEqual(first["step_id"], "confirm_app")
        with (
            patch.object(
                flow.provision, "prepare", return_value=slug, side_effect=error
            ) as prepare,
            patch.object(flow, "wait_ready", new_callable=AsyncMock) as ready,
        ):
            start = await self.flow.async_step_confirm_app({})
            self.assertEqual(start["type"], "progress")
            self.assertIs(
                (await self.flow.async_step_prepare())["progress_task"],
                start["progress_task"],
            )
            await start["progress_task"]
            done = await self.flow.async_step_prepare()
            self.assertEqual(done["type"], "progress_done")
            prepare.assert_awaited_once()
            self.assertEqual(prepare.await_args.kwargs["integration_version"], "1.0.0-RC1")
            if not error:
                ready.assert_awaited_once_with(self.flow.hass, slug)
            return await getattr(self.flow, "async_step_" + done["next_step_id"])()

    async def test_install_opens_ingress_and_resumes_with_just_the_sensor_field(self):
        request = SimpleNamespace(
            headers={"HA-Frontend-Base": "https://home.example.org"}
        )
        modules["homeassistant.helpers"].http.current_request.get.return_value = request
        with patch.object(flow, "POLL_INTERVAL", 0.01):
            external = await self.prepare_app()
            self.addCleanup(self.flow.async_remove)
            self.assertEqual(external["type"], "external")
            self.assertEqual(external["url"], "https://home.example.org/app/" + SLUG)
            self.assertNotIn(TOKEN, str(external))
            self.discovery.return_value = [message()]
            await asyncio.wait_for(self.flow._poll_task, timeout=1)
            self.flow.hass.config_entries.flow.async_configure.assert_awaited_once_with(
                "guided-flow"
            )
            done = await self.flow.async_step_onboarding()
            self.assertEqual(done["type"], "external_done")
            form = await getattr(self.flow, "async_step_" + done["next_step_id"])()
            self.assertEqual(
                list(form["data_schema"]), [("sensors", ("last_month", "year_to_date"))]
            )
            self.session.get.assert_not_called()
            selected = await self.flow.async_step_user({"sensors": ["forecast_year"]})
            self.assertEqual(selected["options"], {"sensors": ["forecast_year"]})
            self.assertEqual(selected["data"], {"host": HOST, "token": TOKEN})

    async def test_closing_flow_stops_waiting_for_portal(self):
        first = await self.prepare_app("local_brunata_connect")
        task = self.flow._poll_task
        self.assertEqual(first["url"], "http://ha.test:8123/app/local_brunata_connect")
        self.assertEqual(await self.flow.async_step_onboarding(), first)
        self.assertIs(task, self.flow._poll_task)
        self.flow.async_remove()
        await asyncio.gather(task, return_exceptions=True)
        self.assertTrue(task.cancelled())
        self.flow.hass.config_entries.flow.async_configure.assert_not_awaited()

    async def test_install_failure_gives_safe_reason_without_starting_external_step(
        self,
    ):
        result = await self.prepare_app(
            error=flow.provision.ProvisionError("install_failed")
        )
        self.assertEqual(result["reason"], "install_failed")
        self.assertIsNone(self.flow._poll_task)

    async def test_hassio_cannot_start_a_second_flow_during_user_setup(self):
        self.flow._async_in_progress = lambda: [{"context": {"source": "user"}}]
        self.assertEqual(
            await self.flow.async_step_hassio(message()),
            {"reason": "already_in_progress"},
        )

    async def test_lost_onboarding_is_replaced_but_running_build_is_left_alone(self):
        self.flow.context = {"source": "user"}
        existing = {
            "flow_id": "old",
            "context": {"source": "user"},
            "step_id": "prepare",
        }
        self.flow._async_in_progress = lambda: [existing]
        self.assertEqual(
            await self.flow.async_step_user(), {"reason": "already_in_progress"}
        )
        abort = self.flow.hass.config_entries.flow.async_abort
        abort.assert_not_called()
        existing["step_id"] = "onboarding"
        result = await self.flow.async_step_user()
        abort.assert_called_once_with("old")
        self.assertEqual(result["step_id"], "user")

    async def test_discovery_cannot_choose_between_two_running_apps(self):
        self.discovery.return_value = [message(), message("local_brunata_connect")]
        self.assertEqual(
            await self.flow.async_step_hassio(message()), {"reason": "multiple_apps"}
        )
        self.session.get.assert_not_called()

    async def test_revoked_key_can_return_to_app_until_new_discovery(self):
        await self.flow.async_step_user()
        self.response.status = 401
        confirm = await self.flow.async_step_user({"sensors": ["sync_at"]})
        self.assertEqual(confirm["step_id"], "confirm_app")
        self.assertEqual(confirm["errors"]["base"], "invalid_auth")
        with (
            patch.object(flow.provision, "prepare", return_value=SLUG),
            patch.object(flow, "wait_ready", new_callable=AsyncMock),
            patch.object(flow, "POLL_INTERVAL", 0.01),
        ):
            start = await self.flow.async_step_confirm_app({})
            await start["progress_task"]
            done = await self.flow.async_step_prepare()
            external = await getattr(self.flow, "async_step_" + done["next_step_id"])()
            self.addCleanup(self.flow.async_remove)
            self.assertEqual(external["type"], "external")
            await asyncio.sleep(0.035)
            self.assertIsNone(self.flow._connection)
            self.discovery.return_value = [message(token="d" * 32)]
            await asyncio.wait_for(self.flow._poll_task, timeout=1)
            self.assertEqual(self.flow._connection["token"], "d" * 32)

    async def test_frontend_origin_never_supplies_a_redirect_or_credentials(self):
        for invalid in (
            "javascript:alert(1)",
            "https://user:pw@example.org",
            "https://ha.test/redirect?to=x",
        ):
            modules[
                "homeassistant.helpers"
            ].http.current_request.get.return_value = SimpleNamespace(
                headers={"HA-Frontend-Base": invalid}
            )
            self.assertEqual(flow.frontend_base(self.flow.hass), "http://ha.test:8123")

    async def test_ingress_waits_for_running_server_without_sending_credentials(self):
        self.response.status = 401
        await flow.wait_ready(self.flow.hass, SLUG)
        args, kwargs = self.session.get.call_args
        self.assertEqual(args, ("http://" + HOST + ":8099/device/v1",))
        self.assertFalse(kwargs["allow_redirects"])
        self.assertNotIn("Authorization", kwargs.get("headers", {}))

    async def test_new_key_for_same_app_keeps_selection(self):
        # Core skips discovery entirely for single-config-entry domains with an entry.
        manifest = json.loads((COMPONENT / "manifest.json").read_text())
        self.assertFalse(manifest.get("single_config_entry"))
        entry = SimpleNamespace(
            source="hassio",
            data={"host": HOST, "token": "b" * 32},
            options={"sensors": ["sync_at"]},
        )
        self.flow.async_set_unique_id.return_value = entry
        await self.flow.async_step_hassio(message("local_brunata_connect"))
        self.session.get.assert_not_called()
        self.response.status = 401
        await self.flow.async_step_hassio(message())
        self.flow.async_update_reload_and_abort.assert_not_called()
        self.response.status = 200
        await self.flow.async_step_hassio(message())
        args, kwargs = self.flow.async_update_reload_and_abort.call_args
        self.assertIs(args[0], entry)
        self.assertEqual(kwargs["data"], {"host": HOST, "token": TOKEN})
        self.assertEqual(kwargs["options"], {"sensors": ["sync_at"]})

    async def test_manual_setup_can_restore_ignored_discovery(self):
        self.flow.async_set_unique_id.return_value = SimpleNamespace(
            source="ignore", data={}
        )
        self.assertIn("data_schema", await self.flow.async_step_user())

    async def test_empty_selection_and_rejected_credential(self):
        await self.flow.async_step_user()
        result = await self.flow.async_step_user({"sensors": []})
        self.assertEqual(result["errors"]["base"], "no_sensors")
        self.response.status = 401
        result = await self.flow.async_step_user({"sensors": ["sync_at"]})
        self.assertNotIn("data", result)
        self.assertNotIn(TOKEN, str(result))

    async def test_options_and_entities_follow_selection(self):
        options = flow.Options()
        options.config_entry = SimpleNamespace(options={"sensors": ["last_month"]})
        self.assertIn("errors", await options.async_step_init({"sensors": []}))
        result = await options.async_step_init(
            {"sensors": ["sync_at", "forecast_year"]}
        )
        self.assertEqual(result["data"], {"sensors": ["sync_at", "forecast_year"]})
        entry = SimpleNamespace(
            options=result["data"],
            runtime_data=SimpleNamespace(data=VALUES),
            entry_id="test",
        )
        entities = []
        await sensor.async_setup_entry(self.flow.hass, entry, entities.extend)
        self.assertEqual(
            {e._attr_unique_id for e in entities},
            {"brunata_koeln_sync_at", "brunata_koeln_forecast_year"},
        )
        self.assertEqual(entities[1].native_value, 123)
        self.assertTrue(entities[1].extra_state_attributes["forecast"])

    async def test_old_credential_survives_sensor_option_changes(self):
        hass = self.flow.hass
        hass.config_entries.async_forward_entry_setups = AsyncMock()
        component.DataUpdateCoordinator.return_value.async_config_entry_first_refresh = AsyncMock()
        entry = SimpleNamespace(
            entry_id="test",
            async_on_unload=MagicMock(),
            data={"host": HOST, "token": "b" * 32},
            options={"sensors": ["sync_at"], "token": TOKEN},
        )
        await component.async_setup_entry(hass, entry)
        hass.config_entries.async_update_entry.assert_called_once_with(
            entry, data={"host": HOST, "token": TOKEN}, options={"sensors": ["sync_at"]}
        )

    async def test_failed_notification_save_retries_on_unload_or_stop_without_replay(self):
        hass = self.flow.hass
        hass.config_entries.async_forward_entry_setups = AsyncMock()
        coordinator = component.DataUpdateCoordinator
        coordinator.return_value.async_config_entry_first_refresh = AsyncMock()
        events = {"readings": "b" * 32, "errors": None}
        self.response.json.side_effect = lambda: {**VALUES, "notices": events}
        for boundary in ("reload", "stop"):
            for failure in ("silent", "raised"):
                with self.subTest(boundary=boundary, failure=failure):
                    callbacks = []
                    unsub = MagicMock(return_value=None)
                    hass.bus.async_listen_once.return_value = unsub
                    entry = SimpleNamespace(
                        entry_id="delivery", data={"host": HOST, "token": TOKEN},
                        options={}, async_on_unload=callbacks.append,
                    )
                    store = modules["homeassistant.helpers"].storage.Store.return_value
                    store.async_save = AsyncMock(side_effect=[
                        None if failure == "silent" else OSError(), None,
                    ])
                    store.async_load = AsyncMock(side_effect=(
                        [None, None, events] if failure == "silent" else [None, events]
                    ))
                    notices = modules["homeassistant.components"].persistent_notification
                    notices.async_create.reset_mock()
                    await component.async_setup_entry(hass, entry)
                    poll = coordinator.call_args.kwargs["update_method"]
                    self.assertEqual(await poll(), VALUES)
                    store.async_save.assert_awaited_once_with(events)
                    if boundary == "stop":
                        stop = hass.bus.async_listen_once.call_args.args[1]
                        await stop(None)
                    else:
                        for callback in reversed(callbacks):
                            if result := callback():
                                await result
                        unsub.assert_called_once()
                    self.assertEqual(store.async_save.await_count, 2)
                    self.assertEqual(store.async_save.await_args.args, (events,))
                    notices.async_create.assert_called_once()

    async def test_unselected_entities_leave_the_registry(self):
        registry = sensor.er
        registry.async_entries_for_config_entry.return_value = [
            SimpleNamespace(entity_id="sensor.old", unique_id="brunata_koeln_sync_at"),
            SimpleNamespace(
                entity_id="sensor.selected", unique_id="brunata_koeln_last_month"
            ),
            SimpleNamespace(entity_id="sensor.other", unique_id="unrelated"),
        ]
        entry = SimpleNamespace(
            options={"sensors": ["last_month"]},
            entry_id="test",
            runtime_data=SimpleNamespace(data=VALUES),
        )
        entities = []
        await sensor.async_setup_entry(self.flow.hass, entry, entities.extend)
        self.assertEqual(entities[0].native_value, 0)
        registry.async_get.return_value.async_remove.assert_called_once_with(
            "sensor.old"
        )

    async def test_duplicate_selection_cannot_create_duplicate_entities(self):
        result = await self.flow.async_step_user({"sensors": ["sync_at", "sync_at"]})
        self.assertEqual(result["options"], {"sensors": ["sync_at"]})

    async def test_supervisor_unavailable(self):
        self.flow.hass.config.components.clear()
        self.assertIn("reason", await self.flow.async_step_user())
        self.discovery.assert_not_called()
        self.flow.hass.config.components.add("hassio")
        self.discovery.side_effect = TimeoutError
        self.assertEqual(
            await self.flow.async_step_user(), {"reason": "cannot_connect"}
        )

    async def test_bad_payload_and_no_redirects(self):
        self.response.json.return_value = {"last_month": 0}
        for status in (200, 302):
            self.response.status = status
            result = await self.flow.async_step_user({"sensors": ["last_month"]})
            self.assertEqual(result["errors"]["base"], "cannot_connect")

    def test_both_languages_cover_all_choices_and_entities(self):
        for language in ("de", "en"):
            texts = json.loads(
                (COMPONENT / "translations" / f"{language}.json").read_text()
            )
            self.assertEqual(set(texts["selector"]["sensors"]["options"]), set(VALUES))
            self.assertEqual(set(texts["entity"]["sensor"]), set(VALUES))
            for section in ("config", "options"):
                for step in texts[section]["step"].values():
                    if "data" in step:
                        self.assertEqual(list(step["data"]), ["sensors"])
                        description = step["description"].casefold()
                        for word in (("leserecht", "monatsverbrauch", "kosten") if language == "de"
                                     else ("read", "monthly", "costs")):
                            self.assertIn(word, description)
                        self.assertIn("abschläge" if language == "de" else "payments", description)
            config = texts["config"]
            self.assertIn("confirm_app", config["step"])
            self.assertIn("onboarding", config["step"])
            self.assertIn("prepare", config["progress"])
            for reason in (
                "install_failed",
                "start_failed",
                "multiple_apps",
                "repository_failed",
                "update_required",
                "onboarding_timeout",
                "no_url",
            ):
                self.assertIn(reason, config["abort"])
