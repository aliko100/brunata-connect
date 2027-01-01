"""Serve static Lovelace code and authorize each local dashboard read."""

import re
from datetime import datetime
from pathlib import Path

from homeassistant.auth.permissions.const import POLICY_READ
from homeassistant.components import websocket_api
from homeassistant.core import callback
from homeassistant.helpers import entity_registry as er

from . import DEFAULT, DOMAIN, SENSORS

URL = "/brunata_connect/brunata-connect-card.js"


async def register_card(hass, _component):
    from homeassistant.components.frontend import add_extra_js_url
    from homeassistant.components.http import StaticPathConfig
    from homeassistant.loader import async_get_loaded_integration

    version = async_get_loaded_integration(hass, DOMAIN).version
    script = Path(__file__).parent / "www" / "brunata-connect-card.js"
    await hass.http.async_register_static_paths(
        [StaticPathConfig(URL, str(script), cache_headers=False)]
    )
    websocket_api.async_register_command(hass, websocket_dashboard)
    add_extra_js_url(hass, f"{URL}?v={version}")


def _billing(summary, period):
    """Keep 0.4 usable. Reject mismatched periods or incomplete monetary data."""
    if not isinstance(summary, dict) or not isinstance(period, str):
        return None
    if summary.get("end") != period or summary.get("start") != period[:4] + "-01":
        return None
    gaps = {
        key: summary.get(key) for key in ("reading_gaps", "price_gaps", "payment_gaps")
    }
    if not all(type(count) is int and 0 <= count <= 12 for count in gaps.values()):
        return None
    paid, balance = summary.get("paid_eur"), summary.get("balance_eur")
    for value in (paid, balance):
        if value is not None and (
            not isinstance(value, str) or not re.fullmatch(r"-?[0-9]+\.[0-9]{2}", value)
        ):
            return None
    if paid is not None and gaps["payment_gaps"]:
        return None
    if balance is not None and (any(gaps.values()) or paid is None):
        return None
    return {
        "start": summary["start"],
        "end": period,
        "paid_eur": paid,
        "balance_eur": balance,
        **gaps,
    }


def _weather(value, actual):
    """Keep location, station catalogue and unrelated months out of the card."""
    if not isinstance(value, dict) or value.get("status") not in (
        "ok", "pending", "partial", "unavailable"
    ):
        return None
    days = value.get("monthly_degree_days")
    if not isinstance(days, dict) or len(days) > 60:
        return None
    if value.get("source") != "DWD CDC" or value.get("method") != "VDI 3807 20/15":
        return None
    stamp = value.get("updated_at")
    if stamp is not None:
        try:
            updated = datetime.fromisoformat(stamp)
            if updated.tzinfo is None:
                return None
            stamp = updated.isoformat()
        except (TypeError, ValueError):
            return None
    status = value["status"]
    if status == "unavailable" or stamp is None:
        days = {}
        if status != "pending":
            status = "unavailable"
    result = {}
    for month, number in days.items():
        if month not in actual:
            continue
        if (
            not isinstance(month, str) or not re.fullmatch(r"[0-9]{4}-(0[1-9]|1[0-2])", month)
            or type(number) not in (int, float) or not 0 <= number <= 3100
        ):
            return None
        result[month] = number
    return {
        "source": value["source"], "method": value["method"], "status": status,
        "updated_at": stamp, "monthly_degree_days": result,
    }


@websocket_api.websocket_command({"type": "brunata_connect/dashboard"})
@callback
def websocket_dashboard(hass, connection, msg):
    """Resolve the actual monthly sensor server-side, including after a rename."""
    registry = er.async_get(hass)
    entity_id = registry.async_get_entity_id(
        "sensor", DOMAIN, "brunata_koeln_last_month"
    )
    entity = registry.async_get(entity_id) if entity_id else None
    if not entity or entity.disabled or not entity.config_entry_id:
        connection.send_error(msg["id"], "no_sensor", "Monatsverbrauch aktivieren.")
        return
    if not connection.user.permissions.check_entity(entity_id, POLICY_READ):
        connection.send_error(msg["id"], "unauthorized", "Leserecht fehlt.")
        return
    entry = hass.config_entries.async_get_entry(entity.config_entry_id)
    if (
        not entry
        or entry.domain != DOMAIN
        or entry not in hass.config_entries.async_loaded_entries(DOMAIN)
        or "last_month" not in entry.options.get("sensors", DEFAULT)
        or hass.states.get(entity_id) is None
        or not entry.runtime_data.last_update_success
    ):
        connection.send_error(msg["id"], "unavailable", "App nicht erreichbar.")
        return
    values = entry.runtime_data.data
    report = values.get("dashboard")
    if (
        not isinstance(report, dict)
        or not isinstance(report.get("monthly_kwh"), dict)
        or not isinstance(report.get("forecast_kwh"), dict)
        or not isinstance(report.get("target"), str)
        or not isinstance(report.get("sync_state"), str)
        or not {"cost_month_eur", "cost_ytd_eur"}.issubset(report)
    ):
        connection.send_error(msg["id"], "update_required", "Bitte App aktualisieren.")
        return

    # Only the public report. Never forward the coordinator or config entry.
    data = {key: values.get(key) for key in SENSORS}
    data["monthly_kwh"] = report["monthly_kwh"]
    connection.send_result(
        msg["id"],
        {
            "entity_id": entity_id,
            "data": data,
            "target": report["target"],
            "forecast_kwh": report["forecast_kwh"],
            "sync_state": report["sync_state"],
            "cost_month_eur": report["cost_month_eur"],
            "cost_ytd_eur": report["cost_ytd_eur"],
            "billing": _billing(report.get("billing"), values.get("last_month_period")),
            "weather": _weather(report.get("weather"), report["monthly_kwh"]),
        },
    )
