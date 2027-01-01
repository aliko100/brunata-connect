"""Cologne period labels and chart fragments, without executing embedded scripts."""

import unittest
from datetime import datetime, timezone

from app import monthly, monthly_http

OPTIONS = """
<select id="StartHp">
<option selected value="01.01.2026">01.01.2026 - 31.12.2026</option>
<option value="01.01.2025">01.01.2025 - 31.12.2025</option>
<option value="01.01.2024">01.01.2024 - 31.12.2024</option>
</select>
<select id="Nutzergruppe"><option value="dummy">Verschiedene Zähler - kWh</option></select>
"""


def fragment(year):
    def stamp(month):
        return str(int(datetime(year, month, 1, tzinfo=timezone.utc).timestamp() * 1000))

    template = """<script type="text/plain" data-chart-id="demo">
    {title:{text:'Monatsvergleich Heizung'},subtitle:{text:'01.01.YEAR - 31.12.YEAR'},
    yAxis:{title:{text:'Verbrauch in kWh'}},tooltip:{formatter: uvi.TooltipFormatter},
    "series":[{"name":"Vorheriger Abrechnungszeitraum","data":[]},
    {"name":"Ausgewählter Abrechnungszeitraum","data":[
    {"x":JANUARY,"y":0,"isHochrechnung":false},
    {"x":DECEMBER,"y":7.5,"isHochrechnung":true}]}]}
    </script>"""
    return (
        template.replace("YEAR", str(year))
        .replace("JANUARY", stamp(1))
        .replace("DECEMBER", stamp(12))
    )


class Monthly(unittest.IsolatedAsyncioTestCase):
    async def test_full_period_labels_and_quoted_series(self):
        async def respond(params, ajax):
            if not ajax:
                return 200, OPTIONS
            return 200, fragment(int(params["startHp"][-4:]))

        rows = await monthly_http.read_months(respond, True)
        self.assertEqual(len(rows), 6)
        self.assertEqual(rows["2025-01", False], 0)
        self.assertEqual(rows["2026-12", True], 7.5)
        self.assertNotIn(("2026-12", False), rows)

    def test_strict_period(self):
        self.assertIsNone(monthly.period("01.07.2024 - 30.06.2025"))
        doc = monthly.MonthlyPage()
        doc.feed(fragment(2026))
        doc.close()
        with self.assertRaises(monthly.FormatError) as caught:
            monthly.decode_chart(doc, 2025)
        self.assertEqual(caught.exception.reason, "year")
