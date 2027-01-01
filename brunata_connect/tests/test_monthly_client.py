"""Synthetic logged-in sessions on loopback only."""

import asyncio
import unittest
from datetime import date
from decimal import Decimal
from unittest.mock import patch

from aiohttp import ClientError, ClientSession, CookieJar, web
from aiohttp.test_utils import TestServer

from app import monthly_client
from app.model import Store
from app.monthly import FormatError
from app.monthly_http import AuthError

PATH = "/legacy/Uvi/Nutzer/MonthCompare"
OPTIONS = """
<select id="StartHp">
<option value="01.01.2024">2024</option>
<option value="01.01.2026">2026</option>
<option value="01.01.2025">2025</option>
</select>
<select id="Nutzergruppe"><option value="local-only">kWh</option></select>
"""
CHART = """
<script type="text/plain" data-chart-id="demo">
Monatsvergleich Heizung kWh 01.01.YEAR - 31.12.YEAR
series:[{"name":"Ausgewählter Abrechnungszeitraum","data":[
    {"x":STAMP,"y":VALUE,"isHochrechnung":FLAG}]}]
</script>"""


def chart(year, stamp, value, flag="false"):
    return (
        CHART.replace("YEAR", year)
        .replace("STAMP", stamp)
        .replace("VALUE", value)
        .replace("FLAG", flag)
    )


class MonthlyClientTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.fetch = monthly_client.fetch_months
        self.pages = {
            None: OPTIONS,
            "01.01.2026": chart("2026", "1767225600000", "33.3", "true"),
            "01.01.2025": chart("2025", "1764547200000", "0"),
            "01.01.2024": chart("2024", "1704067200000", "7.5"),
        }
        self.calls = []
        self.group = "local-only"
        self.failure = None

        async def login(request):
            response = web.Response(status=204)
            response.set_cookie("loopback", "demo", httponly=True)
            return response

        async def monthly(request):
            period = request.query.get("startHp")
            self.calls.append(period)
            if request.cookies.get("loopback") != "demo":
                return web.Response(status=401)
            if period and (
                request.headers.get("X-Requested-With") != "XMLHttpRequest"
                or request.headers.get("Referer") != self.url + "?mediumType=Heizung"
                or request.query.get("nutzergruppennummer") != self.group
            ):
                return web.Response(status=400)
            if period == "01.01.2025" and self.failure:
                return await self.failure(request)
            return web.Response(text=self.pages[period], content_type="text/html")

        async def redirected(request):
            self.calls.append("redirect")
            return web.Response(status=401)

        app = web.Application()
        app.router.add_post("/login", login)
        app.router.add_get(PATH, monthly)
        app.router.add_get("/{tail:.*}", redirected)
        self.server = await self.enterAsyncContext(TestServer(app, host="127.0.0.1"))
        self.assertEqual(
            monthly_client.MONTH_COMPARE, "https://online.brunata-koeln.de" + PATH
        )
        self.url = str(self.server.make_url(PATH))
        self.enterContext(patch.object(monthly_client, "MONTH_COMPARE", self.url))
        # Loopback has an IP address, so only this test jar accepts IP cookies.
        self.session = await self.enterAsyncContext(
            ClientSession(cookie_jar=CookieJar(unsafe=True), raise_for_status=True)
        )

    async def login(self):
        async with self.session.post(self.server.make_url("/login")) as response:
            self.assertEqual(response.status, 204)

    async def test_one_login_then_history_and_refresh(self):
        with self.assertRaises(AuthError):
            await self.fetch(self.session, True)
        await self.login()
        rows = await self.fetch(self.session, True)
        self.assertEqual(
            rows,
            {
                ("2024-01", False): Decimal("7.5"),
                ("2025-12", False): Decimal("0"),
                ("2026-01", True): Decimal("33.3"),
            },
        )
        self.assertTrue(all(isinstance(value, Decimal) for value in rows.values()))
        self.pages["01.01.2026"] = chart("2026", "1767225600000", "25.6")
        self.assertEqual(
            await self.fetch(self.session, False),
            {("2025-12", False): Decimal("0"), ("2026-01", False): Decimal("25.6")},
        )
        self.assertEqual(
            await self.fetch(self.session, False, years=(2024, 2022)),
            {
                ("2024-01", False): Decimal("7.5"),
                ("2025-12", False): Decimal("0"),
                ("2026-01", False): Decimal("25.6"),
            },
        )

    async def test_application_history_then_forecast_replacement_in_memory(self):
        store = Store(":memory:")
        self.addCleanup(store.conn.close)
        await self.login()
        history = await self.fetch(self.session, True)
        store.save(history, "2026-01-21T07:00:00+00:00", "history")
        december = store.payload(date(2026, 1, 21))
        self.assertEqual(december["last_month_period"], "2025-12")
        self.assertEqual(december["last_month"], 0)
        self.assertIsNone(december["year_to_date"])
        self.assertEqual(store.months(True), {"2026-01": Decimal("33.3")})
        self.pages["01.01.2026"] = chart("2026", "1767225600000", "25.6")
        january = await self.fetch(self.session, False)
        result = store.save(january, "2026-02-20T07:00:00+00:00", "latest")
        self.assertEqual(result["new"], ["2026-01"])
        self.assertEqual(store.months(True), {})
        self.assertEqual(store.payload(date(2026, 2, 20))["year_to_date"], 25.6)
        self.assertEqual(store.months(False)["2024-01"], Decimal("7.5"))
        self.assertEqual(
            store.save(january, "2026-02-21T07:00:00+00:00", "latest"),
            {"new": [], "corrected": []},
        )
        self.assertIsNone(store.get("login"))

    async def test_declines_redirect_and_expired_or_missing_year(self):
        await self.login()
        for status, error in (
            (302, FormatError),
            (401, AuthError),
            (403, AuthError),
            (404, FormatError),
        ):
            with self.subTest(status=status):

                async def fail(request, status=status):
                    return web.Response(
                        status=status,
                        headers={"Location": PATH + "?private-demo"},
                        text=self.pages["01.01.2025"],
                    )

                self.calls.clear()
                self.failure = fail
                with self.assertRaises(error) as caught:
                    await self.fetch(self.session, True)
                self.assertNotIn("private-demo", str(caught.exception))
                self.assertEqual(self.calls, [None, "01.01.2026", "01.01.2025"])

    async def test_only_same_origin_login_redirect_signals_expired_session(self):
        await self.login()
        absolute = str(self.server.make_url("/legacy/login"))
        for status, location, error in (
            (301, "/legacy/login", AuthError),
            (302, "/LEGACY/Login?returnUrl=private-demo", AuthError),
            (303, absolute + "?private-demo", AuthError),
            (307, "../../login", AuthError),
            (308, absolute, AuthError),
            (302, "//other.invalid/legacy/login", FormatError),
            (302, absolute.replace("http:", "https:"), FormatError),
            (302, "/legacy/login/other?private-demo", FormatError),
            (302, "/other?next=/legacy/login", FormatError),
        ):
            with self.subTest(status=status, error=error):
                async def fail(request, status=status, location=location):
                    return web.Response(status=status, headers={"Location": location})

                self.calls.clear()
                self.failure = fail
                with self.assertRaises(error) as caught:
                    await self.fetch(self.session, True)
                self.assertNotIn("private-demo", str(caught.exception))
                self.assertEqual(self.calls, [None, "01.01.2026", "01.01.2025"])

    async def test_rejects_misleading_success_pages(self):
        await self.login()
        valid = self.pages["01.01.2025"]
        for body, error in (
            ('<form><input type="password"></form>' + valid, AuthError),
            ('<input name="CaptchaInputText">', AuthError),
            ('<input name="captchainputtext">' + valid, AuthError),
            ("<title>Dashboard</title>", FormatError),
            (valid.replace("kWh", "kWh/m²"), FormatError),
            (valid.replace("Heizung", "Warmwasser"), FormatError),
            (self.pages["01.01.2024"], FormatError),
            (valid.replace("2025", ""), FormatError),
        ):
            with self.subTest(body=body):
                self.calls.clear()
                self.pages["01.01.2025"] = body + "private-demo"
                with self.assertRaises(error) as caught:
                    await self.fetch(self.session, True)
                self.assertNotIn("private-demo", str(caught.exception))
                self.assertEqual(self.calls, [None, "01.01.2026", "01.01.2025"])

    async def test_rejects_invalid_selection(self):
        await self.login()
        for body in (
            "<html></html>",
            OPTIONS.replace("kWh", "MWh"),
            OPTIONS.split("kWh")[0] + "kWh",
            OPTIONS.replace("local-only", ""),
            OPTIONS.replace("local-only", "  "),
            OPTIONS.replace("</select>", "", 1),
            OPTIONS + '<select id="MediumType"><option value="Warmwasser" selected>'
            'Warmwasser</option><option value="Heizung">Heizung</option></select>',
        ):
            with self.subTest(body=body):
                self.calls.clear()
                self.pages[None] = body
                with self.assertRaises(FormatError):
                    await self.fetch(self.session, True)
                self.assertEqual(self.calls, [None])

    async def test_selected_heating_with_other_unselected_media_is_valid(self):
        await self.login()
        self.group = "0"
        self.pages[None] = OPTIONS.replace("local-only", self.group) + (
            '<select id="MediumType"><option value="Warmwasser">Warmwasser</option>'
            '<option selected value="Heizung">Heizung</option></select>'
        )
        rows = await self.fetch(self.session, True)
        self.assertEqual(len(rows), 3)

    async def test_rejects_oversized_decompressed_html(self):
        await self.login()

        async def oversized(request):
            page = web.Response(
                text=self.pages["01.01.2025"] + " " * 2**21, content_type="text/html"
            )
            page.enable_compression()
            return page

        self.failure = oversized
        with self.assertRaises(FormatError):
            await self.fetch(self.session, True)

    async def test_timeout_keeps_session_open(self):
        await self.login()

        async def slow(request):
            await asyncio.sleep(0.25)
            return web.Response(text=self.pages["01.01.2025"], content_type="text/html")

        self.failure = slow
        with patch("app.monthly_client.TOTAL_SECONDS", 0.1):
            with self.assertRaises(ClientError) as caught:
                await self.fetch(self.session, True)
        self.assertNotIn("local-only", str(caught.exception))
        self.assertFalse(self.session.closed)

    async def test_rejects_non_html_or_invalid_encoding(self):
        await self.login()
        for kind, suffix in (("application/json", b""), ("text/html", b"\xff")):
            with self.subTest(kind=kind):

                async def fail(request, kind=kind, suffix=suffix):
                    return web.Response(
                        body=self.pages["01.01.2025"].encode() + suffix,
                        content_type=kind,
                    )

                self.failure = fail
                with self.assertRaises(FormatError):
                    await self.fetch(self.session, True)

    async def test_transport_error_hides_private_query(self):
        failure = ClientError(self.url + "?nutzergruppennummer=local-only")
        with patch.object(self.session, "get", side_effect=failure):
            with self.assertRaises(ClientError) as caught:
                await self.fetch(self.session, True)
        self.assertNotIn("local-only", str(caught.exception))
        self.assertTrue(caught.exception.__suppress_context__)
