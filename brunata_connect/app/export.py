"""Create a bounded monthly CSV in memory for an authenticated Ingress request."""

import csv
import io
import re
from decimal import Decimal

from .model import previous
from .tariff import period_costs


def _index(value):
    if not isinstance(value, str) or not re.fullmatch(r"20[0-9]{2}-(0[1-9]|1[0-2])", value):
        raise ValueError("Wähle einen Monat zwischen Januar 2000 und Dezember 2099.")
    return int(value[:4]) * 12 + int(value[5:]) - 1


def monthly_csv(db, today, request):
    if (
        not isinstance(request, dict)
        or set(request) != {"start", "end", "include_costs"}
        or type(request["include_costs"]) is not bool
    ):
        raise ValueError("Prüfe Zeitraum und Kostenoption.")
    start, end = _index(request["start"]), _index(request["end"])
    if not 0 <= end - start < 120:
        raise ValueError("Wähle einen aufsteigenden Zeitraum mit höchstens 120 Monaten.")
    months = [f"{i // 12}-{i % 12 + 1:02}" for i in range(start, end + 1)]
    target = previous(today)
    actual = {m: value for m, value in db.months(False).items() if m <= target}
    forecast = db.months(True)
    if not any(m in actual or m in forecast for m in months):
        raise ValueError("Für diesen Zeitraum liegen keine Messwerte oder Prognosen vor.")

    # Only controlled labels, canonical dates, and decimal numbers can enter a cell.
    header = ["Monat", "Status", "Verbrauch (kWh)"]
    if request["include_costs"]:
        costs, _, _ = period_costs(months, actual, db.get("tariff"), db.get("tariff_changes", {}))
        payments = db.get("payments", {})
        header.extend(["Geschätzte Kosten (EUR)", "Gezahlter Abschlag (EUR)"])

    output = io.StringIO(newline="")
    writer = csv.writer(output, delimiter=";")
    writer.writerow(header)
    for month in months:
        if month in actual:
            status, value = "Messwert", actual[month]
        elif month in forecast:
            status, value = "Prognose", forecast[month]
        else:
            status, value = ("Fehlt" if month <= target else "Offen"), None
        row = [month, status, format(value, "f").replace(".", ",") if value is not None else ""]
        if request["include_costs"]:
            paid = format(Decimal(payments[month]), ".2f") if month in payments else ""
            row.extend([costs.get(month, "").replace(".", ","), paid.replace(".", ",")])
        writer.writerow(row)
    return output.getvalue().encode("utf-8-sig")
