"""Local read-only connection to the BRUNATA Connect Supervisor app."""

import logging
from datetime import timedelta

from aiohttp import ClientError, ClientTimeout
from homeassistant.const import EVENT_HOMEASSISTANT_STOP, Platform
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .notifications import Delivery

DOMAIN = "brunata_connect"
NAME = "BRUNATA Connect"
HOSTS = {
    "380910bd_brunata_connect": "380910bd-brunata-connect",
    "local_brunata_connect": "local-brunata-connect",
}
SENSORS = (
    "last_month",
    "year_to_date",
    "prior_year_same_period",
    "change_percent",
    "forecast_year",
    "last_month_period",
    "sync_at",
)
DEFAULT = ["last_month", "year_to_date"]


async def async_setup(hass, config):
    """Expose the card once, also when the frontend starts after this component."""
    from homeassistant.setup import async_when_setup

    from .dashboard import register_card

    async_when_setup(hass, "frontend", register_card)
    return True


async def read(hass, token, host, *, dashboard=False, notices=False):
    if host not in HOSTS.values():
        raise UpdateFailed("Unbekannte App")
    params = {"view": "dashboard"} if dashboard else {}
    if notices:
        params["notices"] = "1"
    try:
        async with async_get_clientsession(hass).get(
            f"http://{host}:8099/device/v1",
            headers={"Authorization": "Bearer " + token},
            params=params or None,
            allow_redirects=False,
            timeout=ClientTimeout(total=8),
        ) as response:
            if response.status == 401:
                raise PermissionError
            if response.status != 200:
                raise UpdateFailed("App nicht erreichbar")
            data = await response.json()
            if not isinstance(data, dict) or not set(SENSORS).issubset(data):
                raise UpdateFailed("Unerwartetes Datenformat")
            return data
    except (TimeoutError, ClientError, ValueError) as err:
        raise UpdateFailed("App nicht erreichbar") from err


async def async_setup_entry(hass, entry):
    # Version 0.2 could save a replacement credential alongside the selection.
    if "token" in entry.options:
        hass.config_entries.async_update_entry(
            entry,
            data={**entry.data, "token": entry.options["token"]},
            options={"sensors": entry.options.get("sensors", DEFAULT)},
        )

    delivery = Delivery(hass, entry.entry_id)
    entry.async_on_unload(delivery.flush)
    entry.async_on_unload(hass.bus.async_listen_once(EVENT_HOMEASSISTANT_STOP, delivery.flush))

    async def refresh():
        try:
            values = await read(
                hass, entry.data["token"], entry.data["host"],
                dashboard="last_month" in entry.options.get("sensors", DEFAULT),
                notices=True,
            )
        except PermissionError as err:
            raise UpdateFailed("Verbinde die App erneut mit Home Assistant.") from err
        await delivery.update(values.pop("notices", None))
        return values

    coordinator = DataUpdateCoordinator(
        hass,
        logging.getLogger(__name__),
        config_entry=entry,
        name=NAME,
        update_interval=timedelta(seconds=60),
        update_method=refresh,
        always_update=False,
    )
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, [Platform.SENSOR])
    return True


async def async_unload_entry(hass, entry):
    return await hass.config_entries.async_unload_platforms(entry, [Platform.SENSOR])


async def async_remove_entry(hass, entry):
    await Delivery(hass, entry.entry_id).remove()
