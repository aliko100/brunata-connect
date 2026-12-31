"""Pair one Supervisor app and let the user choose its sensors."""

import re

try:
    import probatio as vol
except ImportError:
    import voluptuous as vol

from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.helpers import selector
from homeassistant.helpers.update_coordinator import UpdateFailed

from . import DEFAULT, DOMAIN, HOSTS, NAME, SENSORS, read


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
    token = config.get("token")
    if slug not in HOSTS or not isinstance(token, str):
        return None
    if not re.fullmatch(r"[a-zA-Z0-9_-]{32}", token):
        return None
    return {"host": HOSTS[slug], "token": token}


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
    _connection = None

    async def async_step_hassio(self, discovery_info):
        data = connection(discovery_info.slug, discovery_info.config)
        if not data:
            return self.async_abort(reason="invalid_discovery")
        self.context["title_placeholders"] = {"name": NAME}
        self._connection = data
        return await self.async_step_user()

    async def async_step_user(self, user_input=None):
        entry = await self.async_set_unique_id(DOMAIN)
        if self._connection is None:
            if "hassio" not in self.hass.config.components:
                return self.async_abort(reason="no_app")

            # Only Supervisor installations have this optional dependency.
            from aiohasupervisor import SupervisorError
            from homeassistant.components.hassio import get_supervisor_client

            try:
                messages = await get_supervisor_client(self.hass).discovery.list()
            except (SupervisorError, TimeoutError):
                return self.async_abort(reason="cannot_connect")
            apps = [
                connection(msg.addon, msg.config)
                for msg in messages
                if msg.service == DOMAIN and msg.addon in HOSTS
            ]
            if len(apps) != 1 or not apps[0]:
                return self.async_abort(reason="no_app")
            self._connection = apps[0]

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
                errors["base"] = error
                self._connection = None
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
