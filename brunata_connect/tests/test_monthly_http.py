"""Exercise the monthly reader against a loopback-only HTTP service."""

import unittest
from datetime import datetime, timezone

from aiohttp import ClientSession, DummyCookieJar, web
from aiohttp.test_utils import TestServer

from app import monthly_http
from app.monthly import FormatError

YEARS = (2026, 2025, 2024, 2023)
OPTIONS = (
    '<select id="StartHp">'
    + "".join(f'<option value="01.01.{year}">{year}</option>' for year in YEARS)
    + '</select><select id="Nutzergruppe"><option value="demo">kWh</option></select>'
)


def chart(year):
    def stamp(month):
        return int(datetime(year, month, 1, tzinfo=timezone.utc).timestamp() * 1000)

    return f"""
    <script type="text/plain" data-chart-id="demo">
    Monatsvergleich Heizung kWh 01.01.{year} - 31.12.{year}
    series:[{{"name":"Ausgewählter Abrechnungszeitraum","data":[
        {{"x":{stamp(1)},"y":0,"isHochrechnung":false}},
        null,
        {{"x":{stamp(3)},"y":42,"isHochrechnung":true}}
    ]}}]</script>"""


class LoopbackMonths(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.queries = []
        self.failure = None

        async def respond(request):
            self.queries.append(dict(request.query))
            period = request.query.get("startHp")
            body = chart(int(period[-4:])) if period else OPTIONS
            if self.failure and period == self.failure[0]:
                # Even a parseable error page must never produce readings.
                return web.Response(
                    text=body, status=self.failure[1], headers={"Location": "/other"}
                )
            return web.Response(text=body)

        async def redirected(request):
            self.queries.append("redirect")
            return web.Response(text=OPTIONS)

        app = web.Application()
        app.router.add_get("/monthly", respond)
        app.router.add_get("/other", redirected)
        server = await self.enterAsyncContext(TestServer(app, host="127.0.0.1"))
        self.url = server.make_url("/monthly")
        self.client = await self.enterAsyncContext(
            ClientSession(cookie_jar=DummyCookieJar(), trust_env=False)
        )

    async def get(self, params, ajax):
        self.assertEqual(ajax, "startHp" in params)
        headers = {"X-Requested-With": "XMLHttpRequest"} if ajax else {}
        async with self.client.get(
            self.url, params=params, headers=headers, allow_redirects=False
        ) as response:
            return response.status, await response.text()

    async def test_recent_years_and_only_available_requested_gaps(self):
        rows = await monthly_http.read_months(self.get, False, years={2021, 2023, 2025})
        self.assertEqual(
            self.queries,
            [
                {"mediumType": "Heizung"},
                *[
                    {
                        "startHp": f"01.01.{year}",
                        "mediumType": "Heizung",
                        "nutzergruppennummer": "demo",
                        "chartType": "Column",
                        "witterungsbereinigt": "false",
                        "relative": "false",
                        "cumulated": "false",
                    }
                    for year in (2026, 2025, 2023)
                ],
            ],
        )
        self.assertEqual(
            rows,
            {
                ("2026-01", False): 0,
                ("2026-03", True): 42,
                ("2025-01", False): 0,
                ("2025-03", True): 42,
                ("2023-01", False): 0,
                ("2023-03", True): 42,
            },
        )

    async def test_history_includes_every_offered_year(self):
        rows = await monthly_http.read_months(self.get, True)
        self.assertEqual(len(rows), 8)
        self.assertEqual(rows["2024-01", False], 0)
        self.assertEqual(rows["2024-03", True], 42)

    async def test_errors_abort_before_redirect_or_partial_result(self):
        for period in (None, "01.01.2025"):
            for status in (401, 403, 302):
                with self.subTest(period=period, status=status):
                    self.queries.clear()
                    self.failure = period, status
                    error = FormatError if status == 302 else monthly_http.AuthError
                    with self.assertRaises(error) as caught:
                        await monthly_http.read_months(self.get, True)
                    if status == 302:
                        self.assertEqual(caught.exception.reason, "http_status")
                    self.assertNotIn("redirect", self.queries)
                    self.assertEqual(len(self.queries), 3 if period else 1)
