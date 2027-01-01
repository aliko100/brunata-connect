import re
from decimal import ROUND_HALF_UP, Decimal, localcontext


class BillingConflict(Exception):
    """The saved entry no longer matches the editor's original value."""


def _price(text, places):
    if not isinstance(text, str) or not re.fullmatch(
        rf"[0-9]{{1,6}}(?:[.,][0-9]{{1,{places}}})?", text
    ):
        raise ValueError
    return text.replace(",", ".")


def parse_tariff(value):
    if value is None:
        return None
    if not isinstance(value, dict) or set(value) != {"price_ct", "base_eur"}:
        raise ValueError
    return {
        "price_ct": _price(value["price_ct"], 4),
        "base_eur": _price(value["base_eur"], 2),
    }


def update_billing(db, body):
    """Change one entry, preserving edits to other months and safe retries."""
    action = body["action"]
    month = None
    if action != "tariff":
        month = body.get("month")
        if not isinstance(month, str) or not re.fullmatch(r"20[0-9]{2}-(0[1-9]|1[0-2])", month):
            raise ValueError("Monat zwischen Januar 2000 und Dezember 2099 auswählen.")
        if "expected" not in body:
            raise ValueError("Bisherigen Eintrag prüfen und erneut speichern.")

    if action == "payment":
        key, label = "payments", "Abschlag"
        try:
            amount = body["amount_eur"]
            value = None if amount is None else _price(amount, 2)
        except (KeyError, ValueError):
            raise ValueError(
                "Abschlag ab 0 mit höchstens 6 Vor- und 2 Nachkommastellen eingeben."
            ) from None
    else:
        key, label = ("tariff_changes", "Tarifwechsel") if month else ("tariff", "Tarif")
        try:
            value = parse_tariff(body["tariff"])
        except (KeyError, ValueError):
            raise ValueError(
                "Beide Preise ab 0 mit höchstens 6 Vorkommastellen eingeben. "
                "Für den Arbeitspreis sind bis zu 4 Nachkommastellen erlaubt, "
                "für den Grundpreis bis zu 2."
            ) from None

    # Lock before reading, even if a different SQLite connection writes too.
    with db.conn:
        db.conn.execute("BEGIN IMMEDIATE")
        stored = db.get(key, {}) if month else db.get(key)
        current = stored.get(month) if month else stored
        # Older clients omit expected for the original base tariff only.
        if current != value and current != body.get("expected", current):
            raise BillingConflict
        if month is None:
            db.put(tariff=value)
        else:
            if value is None:
                stored.pop(month, None)
            else:
                stored[month] = value
            db.put(**{key: stored})
    return f"{label} entfernt." if value is None else f"{label} gespeichert."


def _euros(value):
    return str(value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def period_costs(months, actual, tariff, changes):
    """Estimate a chronological period and round the total only once."""
    missing_tariffs = []
    costs = {}
    previous = max((m for m in changes if m < months[0]), default=None)
    active = changes.get(previous, tariff)
    with localcontext() as context:
        # Keep every fractional kWh digit in addition to the precision needed
        # for the bounded integer part, tariff prices and annual sum.
        places = (-actual[m].as_tuple().exponent for m in months if m in actual)
        context.prec += max(0, max(places, default=0))
        for month in months:
            active = changes.get(month, active)
            if active is None:
                missing_tariffs.append(month)
            elif month in actual:
                costs[month] = (
                    actual[month] * Decimal(active["price_ct"]) / 100
                    + Decimal(active["base_eur"])
                )

        total = _euros(sum(costs.values())) if len(costs) == len(months) else None
        return {key: _euros(v) for key, v in costs.items()}, missing_tariffs, total


def billing_status(db, data):
    """Ingress-only details and estimates through the last measured month."""
    tariff = db.get("tariff")
    changes = db.get("tariff_changes", {})
    payments = db.get("payments", {})
    result = dict(
        tariff=tariff, tariff_changes=changes, payments=payments,
        cost_month_eur=None, cost_ytd_eur=None, billing=None,
    )
    if not data:
        return result

    last = data["last_month_period"]
    months = [f"{last[:4]}-{i:02}" for i in range(1, int(last[-2:]) + 1)]
    actual = db.months(False)  # Keep the original decimal precision.
    missing_readings = [m for m in months if m not in actual]
    missing_payments = [m for m in months if m not in payments]
    costs, missing_tariffs, result["cost_ytd_eur"] = period_costs(months, actual, tariff, changes)
    result["cost_month_eur"] = costs.get(last)
    paid = balance = None
    if not missing_payments:
        paid = sum(Decimal(payments[m]) for m in months)
        if result["cost_ytd_eur"] is not None:
            # Subtract exact cents from the rounded total, including half-cent ties.
            balance = _euros(Decimal(result["cost_ytd_eur"]) - paid)
    result["billing"] = dict(
        start=months[0], end=last, missing_readings=missing_readings,
        missing_tariffs=missing_tariffs, missing_payments=missing_payments,
        paid_eur=_euros(paid) if paid is not None else None, balance_eur=balance,
    )
    return result
