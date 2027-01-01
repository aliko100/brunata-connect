"""Pair one Supervisor app and let the user choose its sensors."""

import asyncio
import re
from contextlib import suppress
from urllib.parse import urlsplit

from aiohttp import ClientError, ClientTimeout

try:
    import probatio as vol
except ImportError:
    import voluptuous as vol

from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.data_entry_flow import UnknownFlow
from homeassistant.helpers import http, selector
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.config_entry_oauth2_flow import HEADER_FRONTEND_BASE
from homeassistant.helpers.network import NoURLAvailableError, get_url
from homeassistant.helpers.update_coordinator import UpdateFailed

from . import DEFAULT, DOMAIN, HOSTS, NAME, SENSORS, provision, read

POLL_INTERVAL = 3
ONBOARDING_TIMEOUT = 30 * 60


def frontend_base(hass):
    """Keep the browser's reachable HA origin, never an Ingress session URL."""
    request = http.current_request.get()
    if request is not None and (base := request.headers.get(HEADER_FRONTEND_BASE)):
        with suppress(ValueError):
            origin = urlsplit(base)
            if (
                origin.scheme in ("https", "http")
                and origin.hostname
                and origin.username is None
                and origin.path in ("", "/")
                and not origin.query
                and not origin.fragment
                and not re.search(r"[\\\s]", base)
            ):
                return base.rstrip("/")
    return get_url(hass).rstrip("/")


async def wait_ready(hass, slug):
    """Supervisor can report started before the app is accepting connections."""
    url = f"http://{HOSTS[slug]}:8099/device/v1"
    session = async_get_clientsession(hass)
    for attempt in range(20):
        if attempt:
            await asyncio.sleep(1)
        try:
            async with session.get(
                url, allow_redirects=False, timeout=ClientTimeout(total=2)
            ) as response:
                # This endpoint must reject us until we present the read key.
                if response.status == 401:
                    return
        except (ClientError, TimeoutError):
            pass
    raise provision.ProvisionError("start_failed")


def schema(selected):
    return vol.Schema(
        {
            vol.Required("sensors", default=selected): selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=list(SENSORS),
                    multiple=True,
                    mode=selector.SelectSelectorMode.LIST,
                    translation_key="sensors",
                )
            ),
        }
    )


def connection(slug, config):
    """Only trust Supervisor's app identity, never an address from config."""
    token = config.get("token") if isinstance(config, dict) else None
    if slug not in HOSTS or not isinstance(token, str):
        return None
    if not re.fullmatch(r"[a-zA-Z0-9_-]{32}", token):
        return None
    return {"host": HOSTS[slug], "token": token}


async def discover(hass, expected_slug=None):
    """Read the Supervisor's current messages, including those sent on startup."""
    from aiohasupervisor import SupervisorError
    from homeassistant.components.hassio import get_supervisor_client

    try:
        messages = await get_supervisor_client(hass).discovery.list()
    except (SupervisorError, TimeoutError):
        raise provision.ProvisionError("cannot_connect") from None
    apps = [msg for msg in messages if msg.service == DOMAIN and msg.addon in HOSTS]
    if not apps:
        return None
    if len(apps) > 1 or (expected_slug and apps[0].addon != expected_slug):
        raise provision.ProvisionError("multiple_apps")
    data = connection(apps[0].addon, apps[0].config)
    if not data:
        raise provision.ProvisionError("invalid_discovery")
    return data


async def check(hass, data):
    try:
        await read(hass, data["token"], data["host"])
    except PermissionError:
        return "invalid_auth"
    except UpdateFailed:
        return "cannot_connect"
    return None


class BrunataFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    def __init__(self):
        self._connection = None
        self._rejected = None
        self._origin = None
        self._slug = None
        self._problem = None
        self._prepare_task = None
        self._poll_task = None

    async def async_step_confirm_app(self, user_input=None):
        """Only an explicit confirmation may install or start an app."""
        if user_input is None:
            return self.async_show_form(
                step_id="confirm_app",
                data_schema=vol.Schema({}),
                errors={"base": "invalid_auth"} if self._rejected else {},
            )
        try:
            self._origin = frontend_base(self.hass)
        except NoURLAvailableError:
            return self.async_abort(reason="no_url")
        return await self.async_step_prepare()

    async def _current_connection(self):
        data = await discover(self.hass, self._slug)
        # A failed withdrawal after a reset can leave an obsolete announcement.
        return data if data != self._rejected else None

    async def _prepare(self):
        from homeassistant.components.hassio import get_supervisor_client
        from homeassistant.loader import async_get_loaded_integration

        try:
            integration = async_get_loaded_integration(self.hass, DOMAIN)
            self._slug = await provision.prepare(
                get_supervisor_client(self.hass), integration_version=str(integration.version)
            )
            await wait_ready(self.hass, self._slug)
            self._connection = await self._current_connection()
        except provision.ProvisionError as err:
            self._problem = err.reason

    async def async_step_prepare(self, user_input=None):
        if self._prepare_task is None:
            self._prepare_task = self.hass.async_create_task(self._prepare())
        if not self._prepare_task.done():
            return self.async_show_progress(
                step_id="prepare",
                progress_action="prepare",
                progress_task=self._prepare_task,
            )
        await self._prepare_task
        return self.async_show_progress_done(next_step_id="ready")

    async def async_step_ready(self, user_input=None):
        if self._problem:
            return self.async_abort(reason=self._problem)
        if self._connection:
            return await self.async_step_user()
        return await self.async_step_onboarding()

    async def async_step_onboarding(self, user_input=None):
        """The portal password stays in the app, outside the config flow."""
        if self._connection or self._problem:
            return self.async_external_step_done(next_step_id="ready")
        if self._poll_task is None:
            self._poll_task = self.hass.async_create_background_task(
                self._wait_for_import(), "BRUNATA Connect setup"
            )
        return self.async_external_step(
            step_id="onboarding", url=f"{self._origin}/app/{self._slug}"
        )

    async def _wait_for_import(self):
        failures = 0
        try:
            async with asyncio.timeout(ONBOARDING_TIMEOUT):
                while not self._connection:
                    await asyncio.sleep(POLL_INTERVAL)
                    try:
                        self._connection = await self._current_connection()
                        failures = 0
                    except provision.ProvisionError as err:
                        failures += 1
                        if err.reason != "cannot_connect" or failures >= 5:
                            self._problem = err.reason
                            break
        except TimeoutError:
            self._problem = "onboarding_timeout"
        with suppress(UnknownFlow):
            await self.hass.config_entries.flow.async_configure(self.flow_id)

    @callback
    def async_remove(self):
        if (
            self._poll_task
            and not self._poll_task.done()
            and self._poll_task is not asyncio.current_task()
        ):
            self._poll_task.cancel()

    async def async_step_hassio(self, discovery_info):
        if any(
            f["context"]["source"] == config_entries.SOURCE_USER
            for f in self._async_in_progress()
        ):
            return self.async_abort(reason="already_in_progress")
        data = connection(discovery_info.slug, discovery_info.config)
        if not data:
            return self.async_abort(reason="invalid_discovery")
        try:
            current = await discover(self.hass, discovery_info.slug)
        except provision.ProvisionError as err:
            return self.async_abort(reason=err.reason)
        if current != data:
            return self.async_abort(reason="invalid_discovery")
        self.context["title_placeholders"] = {"name": NAME}
        self._connection = data
        return await self.async_step_user()

    async def async_step_user(self, user_input=None):
        if (
            self.context.get("source") == config_entries.SOURCE_USER
            and user_input is None
            and self._connection is None
        ):
            # User flows are hidden in Devices & services after a tab is lost.
            # A new explicit setup can take over, except during an active build.
            for other in self._async_in_progress():
                if other["context"]["source"] != config_entries.SOURCE_USER:
                    continue
                if other["step_id"] == "prepare":
                    return self.async_abort(reason="already_in_progress")
                self.hass.config_entries.flow.async_abort(other["flow_id"])
        entry = await self.async_set_unique_id(DOMAIN)
        if self._connection is None:
            if "hassio" not in self.hass.config.components:
                return self.async_abort(reason="no_app")

            try:
                self._connection = await discover(self.hass)
            except provision.ProvisionError as err:
                return self.async_abort(reason=err.reason)
            if not self._connection:
                return await self.async_step_confirm_app()

        data = self._connection
        if entry and entry.source == config_entries.SOURCE_IGNORE:
            # Core lets a manual flow restore a previously ignored discovery.
            self._abort_if_unique_id_configured()
        elif entry:
            if entry.data["host"] != data["host"] or entry.data == data:
                return self.async_abort(reason="already_configured")
            if error := await check(self.hass, data):
                return self.async_abort(reason=error)
            return self.async_update_reload_and_abort(
                entry,
                data=data,
                options={"sensors": entry.options.get("sensors", DEFAULT)},
                reason="reconnected",
            )

        errors = {}
        selected = DEFAULT
        if user_input is not None:
            selected = list(dict.fromkeys(user_input["sensors"]))
            if not selected:
                errors["base"] = "no_sensors"
            elif error := await check(self.hass, data):
                self._connection = None
                if error == "invalid_auth":
                    self._rejected = data
                    self._prepare_task = self._poll_task = None
                    return await self.async_step_confirm_app()
                errors["base"] = error
            else:
                self._abort_if_unique_id_configured()
                return self.async_create_entry(
                    title=NAME, data=data, options={"sensors": selected}
                )
        return self.async_show_form(
            step_id="user", data_schema=schema(selected), errors=errors
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return Options()


class Options(config_entries.OptionsFlowWithReload):
    async def async_step_init(self, user_input=None):
        selected = self.config_entry.options.get("sensors", DEFAULT)
        errors = {}
        if user_input is not None:
            selected = list(dict.fromkeys(user_input["sensors"]))
            if selected:
                return self.async_create_entry(data={"sensors": selected})
            errors["base"] = "no_sensors"
        return self.async_show_form(
            step_id="init", data_schema=schema(selected), errors=errors
        )
