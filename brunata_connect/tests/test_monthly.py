"""Synthetic monthly HTML. Run with python -S to exclude site packages."""

import json
import unittest
from datetime import datetime, timezone
from decimal import Decimal
from zoneinfo import ZoneInfo

from app import monthly


def decode(
    year,
    points,
    *,
    unit="kWh",
    copies=1,
    title="Monatsvergleich Heizung",
    medium=None,
    marker='data-chart-id="demo"',
    chart="",
    suffix="",
    **options,
):
    series = [
        {"name": "Vorheriger Abrechnungszeitraum", "data": [{"y": 999}]},
        {"name": "Ausgewählter Abrechnungszeitraum", "data": points, **options},
    ]
    doc = monthly.MonthlyPage()
    medium_option = "" if medium is None else f"mediumType:{json.dumps(medium)},"
    axis = "" if unit is None else f"yAxis:{{title:{{text:'Verbrauch in {unit}'}}}},"
    doc.feed(
        f"""
        <script type="text/plain" {marker}>
        {{{medium_option}title:{{text:'{title}'}},
         subtitle:{{text:'01.01.{year} - 31.12.{year}'}},
         {axis}{chart}
         tooltip:{{formatter: uvi.TooltipFormatter, valueSuffix:'{suffix}'}},
         series:{json.dumps(series, ensure_ascii=False)}}}
        </script>"""
        * copies
    )
    doc.close()
    return monthly.decode_chart(doc, year)


# Local midnight in Berlin, first of January 2026.
JAN = {"x": 1767222000000, "y": 0, "isHochrechnung": False}


class MonthlyHTML(unittest.TestCase):
    def test_selected_years_keep_zero_gaps_and_forecasts_separate(self):
        rows = decode(2025, [dict(JAN, x=1735686000000, y=12.25)])
        rows.update(
            decode(
                2026,
                [
                    JAN,
                    None,
                    dict(JAN, x=1769900400000, y=None),
                    dict(JAN, x=1796079600000, y=7.5, isHochrechnung=True),
                ],
            )
        )
        self.assertEqual(
            rows,
            {
                ("2025-01", False): Decimal("12.25"),
                ("2026-01", False): 0,
                ("2026-12", True): Decimal("7.5"),
            },
        )

    def test_utc_and_berlin_midnight_agree_in_winter_and_summer(self):
        for zone in (timezone.utc, ZoneInfo("Europe/Berlin")):
            with self.subTest(zone=zone):
                points = [
                    dict(
                        JAN,
                        x=int(datetime(2026, month, 1, tzinfo=zone).timestamp() * 1000),
                        y=month,
                    )
                    for month in range(1, 13)
                ]
                self.assertEqual(
                    decode(2026, points),
                    {(f"2026-{month:02}", False): month for month in range(1, 13)},
                )

    def test_rejects_wrong_year_and_shifted_dates(self):
        for stamp in (1735686000000, 1769817600000):
            with self.subTest(stamp=stamp), self.assertRaises(monthly.FormatError):
                decode(2026, [dict(JAN, x=stamp)])

    def test_explicit_month_name_must_match_local_date(self):
        for name in ("Februar 2026", "Mrz", "Jan. 2025"):
            with self.subTest(name=name), self.assertRaises(monthly.FormatError):
                decode(2026, [dict(JAN, name=name)])
        self.assertEqual(
            decode(2026, [dict(JAN, name="Januar 2026")]), {("2026-01", False): 0}
        )

    def test_rejects_unclear_flags_and_malformed_points(self):
        for point in (
            dict(JAN, isHochrechnung=0),
            {"x": JAN["x"], "y": 4},
            dict(JAN, x=1769900400000, y="4*"),
            dict(JAN, x=1769900400000, isForecast=True),
            5,
        ):
            with self.subTest(point=point), self.assertRaises(monthly.FormatError):
                decode(2026, [JAN, point])

    def test_rejects_forecast_metadata_on_apparent_actual(self):
        for metadata in (
            {"name": "Januar *"},
            {"description": "Prognose"},
            {"description": "gesch&auml;tzt"},
            {"custom": {"status": "Hochrechnung"}},
            {"custom": {"isForecast": True}},
            {"custom": {"detail": {"type": "Prognose"}}},
            {"dataLabels": {"enabled": True, "format": "{y} *"}},
        ):
            with (
                self.subTest(metadata=metadata),
                self.assertRaises(monthly.FormatError),
            ):
                decode(2026, [dict(JAN, y=42, **metadata)])

    def test_rejects_adjusted_or_cumulative_chart_titles(self):
        for title in (
            "Monatsvergleich Heizung (kumuliert)",
            "Monatsvergleich Heizung (witterungsbereinigt)",
            "Kumuliert – Monatsvergleich Heizung",
        ):
            with self.subTest(title=title), self.assertRaises(monthly.FormatError):
                decode(2026, [JAN], title=title)

    def test_series_label_cannot_mark_an_actual_as_forecast(self):
        with self.assertRaises(monthly.FormatError):
            decode(2026, [JAN], dataLabels={"format": "{y} *"})

    def test_conflicting_projection_markers_on_series_reject_apparent_actual(self):
        for info in (
            {"isForecast": True},
            {"isHochrechnung": True},
            {"description": "Hochrechnung"},
            {"custom": {"isForecast": True}},
        ):
            with self.subTest(info=info), self.assertRaises(monthly.FormatError):
                decode(2026, [dict(JAN, y=42)], **info)
            self.assertEqual(
                decode(2026, [dict(JAN, y=42, isHochrechnung=True)], **info),
                {("2026-01", True): 42},
            )
        self.assertEqual(
            decode(2026, [JAN], custom={"isForecast": False}, isForecast=False),
            {("2026-01", False): 0},
        )

    def test_adjusted_modes_are_rejected_on_chart_and_selected_series(self):
        for mode in ("cumulated", "relative", "witterungsbereinigt"):
            for options in ({"chart": f"{mode}:true,"}, {mode: True}):
                with (
                    self.subTest(options=options),
                    self.assertRaises(monthly.FormatError),
                ):
                    decode(2026, [JAN], **options)
            self.assertEqual(
                decode(2026, [JAN], chart=f'"{mode}":false,', **{mode: False}),
                {("2026-01", False): 0},
            )

    def test_unlabelled_axis_preserves_series_unit(self):
        for axis in ("{min:0}", "{title:{text:null}}", "{title:{text:''}}"):
            with self.subTest(axis=axis):
                self.assertEqual(
                    decode(
                        2026, [JAN], unit=None, chart=f"yAxis:{axis},", valueType="kWh"
                    ),
                    {("2026-01", False): 0},
                )

    def test_tooltip_cannot_override_axis_unit(self):
        for axis in (
            "{title:{text:'m³'}}",
            '[{"min":0,"title":{"style":{"color":"red"},"text":"Liter"}}]',
        ):
            with self.subTest(axis=axis), self.assertRaises(monthly.FormatError):
                decode(
                    2026,
                    [JAN],
                    unit=None,
                    chart=f"yAxis:{axis},",
                    suffix=" kWh",
                    valueType="kWh",
                )

    def test_chart_strings_are_not_modes_or_axis_labels(self):
        chart = (
            "yAxis:{min:0},xAxis:{title:{text:'Monat'}},"
            "note:'relative:true, cumulated:true',"
        )
        self.assertEqual(
            decode(2026, [JAN], chart=chart, unit=None, valueType="kWh"),
            {("2026-01", False): 0},
        )

    def test_chart_and_series_units_must_agree(self):
        for unit, value_type in (("MWh", "kWh"), ("kWh", "MWh")):
            with self.subTest(unit=unit), self.assertRaises(monthly.FormatError):
                decode(2026, [JAN], unit=unit, valueType=value_type)
        self.assertEqual(decode(2026, [JAN], valueType="kWh"), {("2026-01", False): 0})

    def test_metadata_cannot_supply_the_chart_unit(self):
        point = dict(JAN, y=42, custom={"hint": "kWh"})
        with self.assertRaises(monthly.FormatError):
            decode(2026, [point], unit="MWh")

    def test_chart_data_id_with_selected_series_unit(self):
        opts = dict(
            unit=None, valueType="kWh", medium="Heizung", marker='id="chart-data-demo"'
        )
        self.assertEqual(decode(2026, [JAN], **opts), {("2026-01", False): 0})
        with self.assertRaises(monthly.FormatError):
            decode(2026, [JAN], title="", **opts)
        with self.assertRaises(monthly.FormatError):
            point = dict(JAN, description="Monatsvergleich Heizung")
            decode(2026, [point], title="Warmwasser", **opts)

    def test_conflicting_medium_is_rejected(self):
        with self.assertRaises(monthly.FormatError):
            decode(2026, [JAN], medium="Warmwasser")

    def test_rejects_non_absolute_units_and_ambiguous_charts(self):
        for options in (
            {"unit": "MWh (Tooltip in kWh)"},
            {"unit": "kWh/m²"},
            {"unit": r"kWh\/m²"},
            {"unit": r"kWh\u002fm²"},
            {"unit": "kWh · m⁻²"},
            {"unit": "kWh je m²"},
            {"unit": "kWh pro m&sup2;"},
            {"unit": "MWh"},
            {"copies": 2},
        ):
            with self.subTest(options=options), self.assertRaises(monthly.FormatError):
                decode(2026, [JAN], **options)

    def test_rejects_empty_or_conflicting_months(self):
        for points in (
            [None],
            [JAN, dict(JAN, y=5)],
            [JAN, dict(JAN, isHochrechnung=True)],
        ):
            with self.subTest(points=points), self.assertRaises(monthly.FormatError):
                decode(2026, points)

    def test_rejects_malformed_or_ambiguous_series(self):
        series = (
            'series:[{"name":"Ausgewählter Abrechnungszeitraum","data":['
            '{"x":1767222000000,"y":1,"isHochrechnung":false}]}]'
        )
        for body in (
            "series:[",
            "series:[1]",
            series + ", series:[]",
            series.replace('"y":1', '"y":2,"y":1'),
            'series:[{"name":"Ausgewählter Abrechnungszeitraum","data":5}]',
        ):
            doc = monthly.MonthlyPage()
            doc.charts = ["Monatsvergleich Heizung kWh 01.01.2026 - 31.12.2026 " + body]
            with self.subTest(body=body), self.assertRaises(monthly.FormatError):
                monthly.decode_chart(doc, 2026)
