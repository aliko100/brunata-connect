"""Offline import examples checked against the 0.5.0 release and hand totals."""

import json
import unittest
from datetime import date, datetime, timezone
from decimal import Decimal
from zoneinfo import ZoneInfo

from app import monthly
from app.model import Store

BERLIN = ZoneInfo("Europe/Berlin")
YEARS = (2023, 2024, 2025, 2026)
# The year identifies January. Distinct values expose swaps even within a year.
FEB_TO_DEC = ("0.1", "0.2", "4.004", "5.05", "6", "0", "8.88", "9", "10", "11", "12.125")


def point(year, month, kwh, forecast=False, zone=BERLIN):
    midnight = datetime(year, month, 1, tzinfo=zone)
    return {
        "x": int(midnight.timestamp()) * 1000,
        "y": kwh,
        "isHochrechnung": forecast,
    }


def response(year, points, unit="kWh"):
    chart = {
        "title": {"text": "Monatsvergleich Heizung"},
        "subtitle": {"text": f"01.01.{year} - 31.12.{year}"},
        "yAxis": {"title": {"text": f"Verbrauch in {unit}"}},
        "series": [
            {"name": "Vorheriger Abrechnungszeitraum", "data": [point(year, 1, 99999)]},
            {"name": "Ausgewählter Abrechnungszeitraum", "data": points},
        ],
    }
    return f'<script type="text/plain" data-chart-id="demo">{json.dumps(chart)}</script>'


def decode(year, points, **options):
    page = monthly.MonthlyPage()
    page.feed(response(year, points, **options))
    page.close()
    return monthly.decode_chart(page, year)


class ImportParityTest(unittest.TestCase):
    def store(self):
        db = Store(":memory:")
        self.addCleanup(db.conn.close)
        return db

    def test_calendar_and_sqlite_preserve_every_month_across_years(self):
        for zone in (BERLIN, timezone.utc):
            with self.subTest(zone=zone):
                rows, expected = {}, {}
                for year in YEARS:
                    values = (str(year), *FEB_TO_DEC)
                    points = []
                    for month, value in enumerate(values, 1):
                        expected[f"{year}-{month:02}"] = Decimal(value)
                        points.append(point(year, month, json.loads(value), zone=zone))
                    rows.update(decode(year, points[::-1]))

                self.assertEqual(rows, {(m, False): v for m, v in expected.items()})
                db = self.store()
                db.save(rows, "2027-01-01T06:00:00+01:00", "history")
                self.assertEqual(db.months(False), expected)
                self.assertEqual(db.months(True), {})
                payload = db.payload(date(2027, 1, 1))
                self.assertEqual(
                    payload["monthly_kwh"], {m: float(v) for m, v in expected.items()}
                )
                self.assertEqual(payload["through"], "2026-12-31")
                self.assertEqual(payload["year_to_date"], 2092.359)
                self.assertEqual(payload["prior_year_same_period"], 2091.359)
                self.assertEqual(db.payload(date(2024, 3, 1))["through"], "2024-02-29")

    def test_projection_excludes_forecasts_from_measured_consumption(self):
        points = [
            point(2026, m, json.loads(value), forecast=m > 10)
            for m, value in enumerate(("2026", *FEB_TO_DEC), 1)
        ]
        db = self.store()
        db.save(decode(2026, points), "2026-11-01T06:00:00+01:00", "history")
        payload = db.payload(date(2026, 11, 1))
        self.assertEqual(payload["last_month_period"], "2026-10")
        self.assertEqual(payload["year_to_date"], 2069.234)
        self.assertEqual(payload["forecast_year"], 2092.359)
        self.assertEqual(payload["forecast_december"], 12.125)
        self.assertNotIn("2026-11", payload["monthly_kwh"])
        self.assertNotIn("2026-12", payload["monthly_kwh"])

    def test_gap_zero_forecast_and_revised_actual_survive_reimport(self):
        db = self.store()
        initial = [
            point(2026, 1, 0), point(2026, 2, None), None,
            point(2026, 5, 10.01), point(2026, 12, 1234.567, True),
        ]
        rows = decode(2026, initial)
        self.assertEqual(rows, {
            ("2026-01", False): Decimal("0"),
            ("2026-05", False): Decimal("10.01"),
            ("2026-12", True): Decimal("1234.567"),
        })
        db.save(rows, "2026-06-01T06:00:00+02:00", "history")
        day = date(2026, 6, 1)
        self.assertEqual(db.missing_months(day), ["2026-02", "2026-03", "2026-04"])
        payload = db.payload(day)
        self.assertEqual(payload["monthly_kwh"], {"2026-01": 0, "2026-05": 10.01})
        self.assertEqual(payload["forecast_december"], 1234.567)
        self.assertIsNone(payload["year_to_date"])
        self.assertIsNone(payload["forecast_year"])

        revised = decode(2026, [point(2026, 5, 10.011), point(2026, 12, 1234.568)])
        at = "2027-01-01T06:00:00+01:00"
        changes = db.save(revised, at, "auto")
        self.assertEqual(changes, {"new": ["2026-12"], "corrected": ["2026-05"]})
        self.assertEqual(db.save(revised, at, "auto"), {"new": [], "corrected": []})
        self.assertEqual(db.months(True), {})
        payload = db.payload(date(2027, 1, 1))
        self.assertEqual(payload["monthly_kwh"], {
            "2026-01": 0, "2026-05": 10.011, "2026-12": 1234.568,
        })
        self.assertIsNone(payload["forecast_december"])
        self.assertIsNone(payload["year_to_date"])

    def test_ambiguous_responses_are_rejected_before_storage(self):
        jan = point(2026, 1, 1)
        for case, points, unit in (
            ("other year", [point(2025, 1, 1)], "kWh"),
            ("second day", [dict(jan, x=jan["x"] + 86400000)], "kWh"),
            ("wrong month", [dict(jan, name="Februar")], "kWh"),
            ("forecast conflict", [dict(jan, isForecast=True)], "kWh"),
            ("two statuses", [jan, point(2026, 1, 2, True)], "kWh"),
            ("relative unit", [jan], "kWh/m²"),
        ):
            with self.subTest(case=case), self.assertRaises(monthly.FormatError):
                decode(2026, points, unit=unit)
