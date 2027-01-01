"""Cross-check the decimal calculation using integer arithmetic only."""

import unittest
from decimal import Decimal
from random import Random

from app.tariff import billing_status


class Example(dict):
    def months(self, forecast):
        if forecast:
            raise AssertionError("Forecasts must never affect costs")
        return {key: Decimal(wh).scaleb(-3) for key, wh in self["readings"].items()}


def euros(cents):
    return str(Decimal(cents).scaleb(-2)) if cents is not None else None


def tariff(rate):
    if rate is None:
        return None
    return {"price_ct": str(Decimal(rate[0]).scaleb(-4)), "base_eur": euros(rate[1])}


def rounded_cents(units):
    # One Wh times 0.0001 ct/kWh is one ten-millionth of a cent.
    return (units + 5_000_000) // 10_000_000


class HeatingReference(unittest.TestCase):
    def test_calendar_periods_against_integer_costs(self):
        rng = Random(4711)

        def price():
            return rng.randrange(500000), rng.randrange(20000)

        for count in range(1, 13):
            months = [f"2026-{m:02}" for m in range(1, count + 1)]
            for case in range(350):
                readings = {
                    m: rng.randrange(2000000) if rng.random() < 0.85 else 0
                    for m in months
                    if m == months[-1] or rng.random() > 0.06
                }
                base = price() if rng.random() > 0.3 else None
                changes = {
                    m: price()
                    for m in ["2025-04", "2025-12", *months, "2027-01"]
                    if rng.random() < 0.21
                }
                paid = {
                    m: rng.randrange(18000) if rng.random() < 0.88 else 0
                    for m in [*months, "2027-01", "2025-12"]
                    if rng.random() > 0.075
                }
                with self.subTest(months=count, case=case):
                    self.check_totals(months, readings, base, changes, paid)

    def check_totals(self, months, readings, base, changes, paid):
        db = Example(
            readings=readings,
            tariff=tariff(base),
            tariff_changes={m: tariff(t) for m, t in changes.items()},
            payments={m: euros(c) for m, c in paid.items()},
        )
        last = months[-1]
        result = billing_status(db, {"last_month_period": last})
        costs = {}
        for month in months:
            latest = max((key for key in changes if key <= month), default=None)
            rate = changes.get(latest, base)
            if rate and month in readings:
                costs[month] = readings[month] * rate[0] + rate[1] * 10_000_000
        total = (
            rounded_cents(sum(costs.values())) if len(costs) == len(months) else None
        )
        monthly = rounded_cents(costs[last]) if last in costs else None
        payments = sum(paid[m] for m in months) if set(months) <= set(paid) else None
        due = total - payments if total is not None and payments is not None else None
        self.assertEqual(result["cost_ytd_eur"], euros(total))
        self.assertEqual(result["cost_month_eur"], euros(monthly))
        self.assertEqual(result["billing"]["paid_eur"], euros(payments))
        self.assertEqual(result["billing"]["balance_eur"], euros(due))
