"""Manual app preview with synthetic data. Run from brunata_connect with
PYTHONPATH=. python -B tests/preview.py --case dashboard
"""

import argparse
import asyncio
from contextlib import asynccontextmanager
from datetime import UTC, datetime
from unittest.mock import patch

from aiohttp.test_utils import TestServer

from app.model import DEFAULT
from app.server import Connect, create

NOW = datetime(2026, 12, 17, 7, 0, tzinfo=UTC)
CURRENT = [681.4, 548.2, 397.1, 172.5, 65, 21.2, 0, 0, 51.7, 210.4, 406.7]
PRIOR = [795.5, 618.2, 424.9, 190.5, 84.8, 13.3, 0, 0, 44.9, 224.1, 497.5, 676.2]


CASES = (
    "dashboard", "setup", "partial", "import", "interrupted", "login-error",
    "sensors-idle", "sensors-connecting", "sensors-ready", "sensors-error",
    "sensors-connected", "empty", "full", "comparison", "one-year", "missing",
    "forced-prior", "long", "long-tariff", "zero-prior", "zero", "no-tariff",
    "payment-due", "payment-zero", "payment-even", "payment-gap", "price-gap",
    "changes", "auth", "sync-error", "busy", "zone", "repair",
    "weather", "weather-partial",
)


async def sample_stations(_session, month):
    days = (550, 418, 330, 175, 72, 10, 0, 0, 52, 200, 400, 512)
    value = days[int(month[-2:]) - 1]
    if month.startswith("2025"):
        value = round(value * 1.05, 1)
    return {
        "00001": ("Test West", value),
        "00002": ("Test an der langen Wetterbeobachtungsstation Süd", value + 25),
    }


def sample_rows():
    rows = {(f"2025-{m:02}", False): v for m, v in enumerate(PRIOR, 1)}
    rows.update({(f"2026-{m:02}", False): v for m, v in enumerate(CURRENT, 1)})
    rows["2026-12", True] = 590
    return rows


def fixture(case, clock):
    service = Connect(":memory:")
    if case == "setup":
        return service
    db = service.db
    if case == "partial":
        db.put(device_token="fixture", settings=dict(DEFAULT, enabled=False))
        return service
    db.put(
        login={"email": "demo@example.org", "password": "fixture-only"},
        since=clock.timestamp(),
    )
    if case in {"import", "interrupted", "login-error"}:
        db.put(setup_pending=True, blocked=case == "login-error")
        service.busy = case == "import"
        return service
    if case == "empty":
        return service
    rows = sample_rows()
    if case == "full":
        rows.update({(f"2024-{m:02}", False): v * 1.15 for m, v in enumerate(PRIOR, 1)})
        rows = {k: v for k, v in rows.items() if not k[0].startswith("2026")}
    if case == "comparison":
        rows.update({("2022-01", False): 800, ("2022-02", False): 500, ("2022-07", False): 0})
    if case == "one-year":
        rows = {k: v for k, v in rows.items() if k[0].startswith("2026")}
    if case == "missing":
        del rows["2026-04", False], rows["2026-11", False]
    if case == "forced-prior":
        del rows["2025-03", False], rows["2025-07", False], rows["2026-04", False]
        rows["2025-03", True] = 424.9
        rows["2025-07", True] = 0
    if case.startswith("long"):
        rows.update({(f"2026-{m:02}", False): 9999999.999 for m in range(1, 12)})
    if case == "zero-prior":
        rows.update({(f"2025-{m:02}", False): 0 for m in range(1, 13)})
    if case == "zero":
        rows["2026-11", False] = 0
    db.save(rows, clock.replace(day=16).isoformat(), "history")
    if case != "no-tariff":
        db.put(tariff={"price_ct": "12.7", "base_eur": "6.90"})
    if case in {"dashboard", "comparison", "price-gap"} or case.startswith(("payment-", "weather")):
        changes = {
            "2026-03": {"price_ct": "13.79", "base_eur": "6.90"},
            "2026-09": {"price_ct": "16.92", "base_eur": "8.90"},
        }
        value = {"payment-due": "35", "payment-zero": "0"}.get(case, "40.50")
        # A December payment must not affect the January–November balance.
        payments = {f"2026-{i:02}": value for i in range(1, 13)}
        if case == "payment-gap":
            del payments["2026-02"], payments["2026-10"]
        elif case == "price-gap":
            db.put(tariff=None)
        elif case == "payment-even":
            payments["2026-01"] = "36.65"
        db.put(tariff_changes=changes, payments=payments)
    if case == "long-tariff":
        db.put(tariff={"price_ct": "999999.9999", "base_eur": "999999.99"})
    if case.startswith("sensors-"):
        service.discovery.state = case.removeprefix("sensors-")
        db.put(setup_pending=case != "sensors-connected")
    if case == "changes":
        db.save({("2026-03", False): 357, ("2026-11", False): 0}, clock.isoformat(), "manual")
    if case == "auth":
        service.message = "Anmeldung fehlgeschlagen. Zugangsdaten im Portal prüfen."
        db.put(blocked=True, sync_error=service.message)
    if case == "sync-error":
        service.message = "Technischer Abruffehler. Portal und Netzwerk prüfen."
        db.put(sync_error=service.message)
    if case == "busy":
        service.message, service.busy = "Portal wird gelesen …", True
    if case == "zone":
        # Valid in the server tzdata, missing from some browser Intl builds.
        db.put(settings=dict(DEFAULT, zone="Factory"))
        db.error(clock.isoformat(), "Früherer Abruf fehlgeschlagen.")
    if case == "repair":
        db.put(calendar_version=0)
        service.message = "Monatskorrektur ausstehend. Bitte Verlauf importieren."
    return service


@asynccontextmanager
async def local_app(case):
    clock = NOW.replace(month=1) if case == "full" else NOW
    service = fixture(case, clock)
    if case.startswith("weather"):
        months = {}
        for month in service.db.months(False):
            name, value = (await sample_stations(None, month))["00001"]
            months[month] = {"value": value, "due": 4102444800}
        if case == "weather-partial":
            months["2026-03"] = {"failed": True, "due": 4102444800}
        service.db.put(weather={
            "id": "00001", "name": name, "updated_at": clock.isoformat(), "months": months,
        })

    def simulate_discovery():
        service.discovery.state = "ready"

    # Keep overrides active for interactive writes, reset and server shutdown.
    with (
        patch("app.server.now", return_value=clock),
        patch("app.server.Connect", return_value=service),
        patch("app.portal.fetch", return_value=sample_rows()),
        patch("app.weather._download", sample_stations),
        patch.object(service.discovery, "start", simulate_discovery),
        patch.object(service.discovery, "withdraw", return_value=None),
    ):
        app = create(":memory:", "127.0.0.1", background=False)
        async with TestServer(app, host="127.0.0.1", port=0) as server:
            yield server.make_url("/")


async def preview(case):
    async with local_app(case) as url:
        print(f"Vorschau {case} · {url}", flush=True)
        print("Nur Testdaten eingeben. Strg+C beendet die Vorschau und verwirft Änderungen.", flush=True)
        await asyncio.Event().wait()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Lokale Vorschau mit simuliertem Portal und Supervisor.")
    parser.add_argument("--case", choices=CASES, default="dashboard")
    try:
        asyncio.run(preview(parser.parse_args().case))
    except KeyboardInterrupt:
        pass
