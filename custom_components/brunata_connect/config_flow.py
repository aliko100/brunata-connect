"""Pair one app and select its sensors from Devices & Services."""

import re

try:
    import probatio as vol
except ImportError:
    import voluptuous as vol

from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import selector
from homeassistant.helpers.update_coordinator import UpdateFailed

from . import DEFAULT, DOMAIN, HOSTS, NAME, SENSORS, read


def schema(selected, required):
    key = vol.Required if required else vol.Optional
    return vol.Schema(
        {
            key("token"): selector.TextSelector(
                selector.TextSelectorConfig(type=selector.TextSelectorType.PASSWORD)
            ),
            vol.Required("sensors", default=selected): cv.multi_select(SENSORS),
        }
    )


async def connect(hass, user_input, hosts):
    if not user_input["sensors"]:
        return None, "no_sensors"
    token = user_input["token"].strip()
    if not re.fullmatch(r"[a-zA-Z0-9_-]{32}", token):
        return None, "invalid_auth"
    for host in hosts:
        try:
            await read(hass, token, host)
        except PermissionError:
            return None, "invalid_auth"
        except UpdateFailed:
            continue
        return host, None
    return None, "cannot_connect"


class BrunataFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input=None):
        await self.async_set_unique_id(DOMAIN)
        self._abort_if_unique_id_configured()
        errors = {}
        if user_input is not None:
            host, error = await connect(self.hass, user_input, HOSTS)
            if not error:
                return self.async_create_entry(
                    title=NAME,
                    data={"host": host, "token": user_input["token"].strip()},
                    options={"sensors": user_input["sensors"]},
                )
            errors["base"] = error
        return self.async_show_form(
            step_id="user", data_schema=schema(DEFAULT, True), errors=errors
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return Options()


class Options(config_entries.OptionsFlowWithReload):
    async def async_step_init(self, user_input=None):
        entry = self.config_entry
        errors = {}
        if user_input is not None:
            token = user_input.get("token", "").strip() or entry.options.get(
                "token", entry.data["token"]
            )
            _, error = await connect(
                self.hass, dict(user_input, token=token), [entry.data["host"]]
            )
            if not error:
                return self.async_create_entry(
                    data={"sensors": user_input["sensors"], "token": token}
                )
            errors["base"] = error
        return self.async_show_form(
            step_id="init",
            data_schema=schema(entry.options.get("sensors", DEFAULT), False),
            errors=errors,
        )
