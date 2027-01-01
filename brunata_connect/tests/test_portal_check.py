"""An isolated replica exercises the one-shot resident check. Never contact BRUNATA."""

import asyncio
import contextlib
import io
import shutil
import ssl
import subprocess
import tempfile
import unittest
from datetime import UTC, datetime
from pathlib import Path
from unittest.mock import Mock, patch

from aiohttp import ClientConnectorCertificateError, ClientSession, TCPConnector, web
from aiohttp.test_utils import TestServer

from app import account, monthly_client
from app.monthly import FormatError
from app.monthly_http import AuthError
from app.server import Connect
from experiments import portal_check as check

LOGIN = "/legacy/login"
SUBMIT = "/legacy/Account/Login"
REFRESH = "/legacy/account/refreshSession"
RESIDENT = "/legacy/spa/currentUser"
TENANCY = "/legacy/Nutzer/Nutzeinheiten"
OVERVIEW = "/legacy/Uvi/Nutzer/Index"
DETAIL = "/legacy/Uvi/Nutzer/MonthCompare"
START = """
<div id="authentication" faildAttempts="0"></div>
<input type="hidden" name="__RequestVerificationToken" value="dummy-form">
"""
LINK = f'<a href="{DETAIL}?mediumType=Heizung">Heizung</a>'
PICK = """
<select id="StartHp">
<option value="01.01.2026">2026</option>
<option value="01.01.2025">2025</option></select>
<select id="Nutzergruppe"><option value="test-group">Heizung kWh</option></select>
"""


def page(text):
    return web.Response(text=text, content_type="text/html")


def sign_in_page(text, secure=False):
    response = page(text)
    response.set_cookie("public", "dummy-initial", httponly=True, secure=secure)
    return response


def readings(year):
    stamp = {"2025": 1735686000000, "2026": 1767222000000}[year]
    return page(f"""
    <script type="text/plain" id="chart-data-demo">
    {{title:{{text:"Monatsvergleich Heizung"}},subtitle:{{text:"01.01.{year} - 31.12.{year}"}},
      "mediumType":"Heizung","series":[
       {{"name":"Ausgewählter Abrechnungszeitraum","valueType":"kWh","data":[
        {{"x":{stamp},"y":0,"isHochrechnung":false}},
        {{"x":{stamp + 2678400000},"y":12.5,"isHochrechnung":true}}]}}]}}
    </script>""")


class PortalCheck(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.events = []
        self.changed = {}
        self.account = Mock(return_value=("fake-user", "dummy-password"))
        self.portal = web.Application()
        self.portal.router.add_route("*", "/{tail:.*}", self.respond)
        server = await self.enterAsyncContext(TestServer(self.portal, host="127.0.0.1"))
        self.origin = f"http://localhost:{server.port}"
        self.assertEqual(account.ORIGIN, "https://online.brunata-koeln.de")
        self.enterContext(patch.object(account, "ORIGIN", self.origin))
        self.enterContext(
            patch.object(monthly_client, "MONTH_COMPARE", self.origin + DETAIL)
        )

    async def respond(self, request):
        path = request.path
        self.events.append((request.method, path))
        if path in self.changed:
            return self.changed[path]()
        if path == LOGIN:
            return sign_in_page(START, request.secure)
        if path == SUBMIT:
            self.assertEqual(request.method, "POST")
            self.assertEqual(request.headers["Origin"], self.origin)
            self.assertEqual(request.headers["Referer"], self.origin + LOGIN)
            self.assertEqual(request.cookies.get("public"), "dummy-initial")
            form = await request.post()
            self.assertEqual(form["Username"], "fake-user")
            self.assertEqual(form["Password"], "dummy-password")
            self.assertEqual(form["__RequestVerificationToken"], "dummy-form")
            response = web.Response(status=302, headers={"Location": "/Dashboard"})
            response.set_cookie(
                "access", "dummy-session", httponly=True, secure=request.secure
            )
            return response
        if request.cookies.get("access") != "dummy-session":
            return web.Response(status=403)
        if path == "/Dashboard":
            return page("<main>Demo</main>")
        if path in (REFRESH, RESIDENT):
            self.assertEqual(request.headers.get("X-Requested-With"), "XMLHttpRequest")
            if path == REFRESH:
                return web.json_response({"OK": True})
            return web.json_response(
                {"Role": "Tenant", "ShowTermsOfServicePage": False}
            )
        if path in (TENANCY, OVERVIEW):
            self.assertEqual(request.cookies.get(".contentOnly"), "true")
            return page(LINK)
        if path == DETAIL:
            query = request.query
            self.assertEqual(query.get("mediumType"), "Heizung")
            return readings(query["startHp"][-4:]) if "startHp" in query else page(PICK)
        return web.Response(status=404)

    async def test_resident_context_is_fresh_and_closed_even_on_consumer_failure(self):
        async with account.resident_session(self.account) as first:
            self.assertFalse(first.closed)
            self.assertEqual(self.events[-1], ("GET", OVERVIEW))
        self.assertTrue(first.closed)
        with self.assertRaisesRegex(ValueError, "consumer"):
            async with account.resident_session(self.account) as second:
                self.assertIsNot(first, second)
                raise ValueError("consumer")
        self.assertTrue(second.closed)
        self.assertEqual(self.events.count(("POST", SUBMIT)), 2)
        self.assertNotIn(("GET", DETAIL), self.events)

    async def test_provider_failure_never_exposes_secrets(self):
        def broken():
            raise ValueError("dummy-password")

        with self.assertRaises(check.Cancelled) as caught:
            await check.probe(broken)
        self.assertNotIn("dummy-password", str(caught.exception))
        self.assertIsNone(caught.exception.__context__)
        self.assertEqual(self.events, [("GET", LOGIN)])

    async def test_malformed_preflight_never_exposes_response(self):
        self.changed[LOGIN] = lambda: web.Response(
            body=b"private-form\xff", content_type="text/html"
        )
        with self.assertRaises(FormatError) as caught:
            await check.probe(self.account)
        self.assertIsNone(caught.exception.__context__)
        self.assertEqual(self.events, [("GET", LOGIN)])

    async def test_preflight_has_no_signin(self):
        self.assertIsNone(await check.probe())
        self.assertEqual(self.events, [("GET", LOGIN)])

    @unittest.skipUnless(shutil.which("openssl"), "Local TLS fixture needs OpenSSL")
    async def test_tls_rejects_untrusted_server_then_reads_secure_cookies(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            config = path / "local.cnf"
            config.write_text(
                "[req]\ndistinguished_name=dn\nx509_extensions=ext\nprompt=no\n"
                "[dn]\nCN=localhost\n[ext]\nsubjectAltName=DNS:localhost\n"
                "basicConstraints=critical,CA:TRUE\nkeyUsage=critical,keyCertSign,digitalSignature,keyEncipherment\n"
                "subjectKeyIdentifier=hash\n"
            )
            key, cert = path / "key.pem", path / "local.crt"
            subprocess.run(
                [
                    "openssl",
                    "req",
                    "-new",
                    "-x509",
                    "-nodes",
                    "-days",
                    "1",
                    "-newkey",
                    "rsa:2048",
                    "-keyout",
                    str(key),
                    "-out",
                    str(cert),
                    "-config",
                    str(config),
                ],
                check=True,
                capture_output=True,
            )
            tls = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
            tls.load_cert_chain(cert, key)
            context = ssl.create_default_context(cafile=str(cert))

        app = web.Application()
        app.router.add_route("*", "/{tail:.*}", self.respond)
        server = TestServer(app, host="127.0.0.1")
        self.addAsyncCleanup(server.close)
        await server.start_server(ssl=tls)
        self.origin = f"https://localhost:{server.port}"
        self.enterContext(patch.object(account, "ORIGIN", self.origin))
        self.enterContext(
            patch.object(monthly_client, "MONTH_COMPARE", self.origin + DETAIL)
        )
        # A dropped client during this deliberate TLS failure is expected by the server.
        loop = asyncio.get_running_loop()
        previous = loop.get_exception_handler()

        def expected_disconnect(loop, context):
            if context.get(
                "message"
            ) == "Error on transport creation for incoming connection" and isinstance(
                context.get("exception"), ConnectionResetError
            ):
                return
            if previous:
                previous(loop, context)
            else:
                loop.default_exception_handler(context)

        self.addCleanup(loop.set_exception_handler, previous)
        loop.set_exception_handler(expected_disconnect)
        with self.assertRaises(ClientConnectorCertificateError):
            await check.probe(self.account)
        self.account.assert_not_called()
        self.assertEqual(self.events, [])

        def trusted_local_session(**kwargs):
            return ClientSession(connector=TCPConnector(ssl=context), **kwargs)

        with patch.object(account, "ClientSession", trusted_local_session):
            self.assertEqual(
                await check.probe(self.account),
                {"years": 2, "actual": 2, "forecast": 2},
            )
        self.assertEqual(self.events.count(("POST", SUBMIT)), 1)
        self.assertEqual(self.events.count(("GET", DETAIL)), 3)

    async def test_protected_annual_data_one_login_no_browser(self):
        totals = await check.probe(self.account)
        self.assertEqual(totals, {"years": 2, "actual": 2, "forecast": 2})
        self.assertEqual(
            self.events,
            [
                ("GET", LOGIN),
                ("POST", SUBMIT),
                ("GET", "/Dashboard"),
                ("GET", REFRESH),
                ("GET", RESIDENT),
                ("GET", TENANCY),
                ("GET", OVERVIEW),
                ("GET", DETAIL),
                ("GET", DETAIL),
                ("GET", DETAIL),
            ],
        )
        self.account.assert_called_once_with()

    async def test_production_restart_and_partial_history_use_one_session_per_run(self):
        # Drive the actual production path through auth, yearly requests and SQLite.
        path = Path(self.enterContext(tempfile.TemporaryDirectory())) / "connect.sqlite"
        self.enterContext(
            patch("app.server.now", return_value=datetime(2026, 3, 10, tzinfo=UTC))
        )
        login = {"email": "fake-user", "password": "dummy-password"}
        first = Connect(path)
        first.db.put(login=login, tariff={"price_ct": "12.5", "base_eur": "4.25"})
        with patch.object(first.discovery, "start"):
            first.start("history", login)
            await first.job
        initial = first.status()
        self.assertEqual(self.events.count(("POST", SUBMIT)), 1)
        self.assertEqual(self.events.count(("GET", DETAIL)), 3)
        self.assertEqual(initial["data"]["monthly_kwh"], {"2025-01": 0, "2026-01": 0})
        self.assertEqual(initial["forecast_kwh"], {"2025-02": 12.5, "2026-02": 12.5})
        self.assertEqual(initial["cost_month_eur"], "4.25")
        self.assertFalse(first.db.get("login_pending"))
        first.db.conn.close()

        restarted = Connect(path)
        self.addCleanup(restarted.db.conn.close)
        self.assertEqual(restarted.status()["data"], initial["data"])
        original = readings

        def partial(year):
            if year == "2025":
                return page("<html>Ungültige Jahresansicht</html>")
            return page(original(year).text.replace('"y":0', '"y":812'))

        with patch(__name__ + ".readings", side_effect=partial):
            restarted.start("auto", restarted.db.get("login"), "due")
            await restarted.job
        self.assertEqual(self.events.count(("POST", SUBMIT)), 2)
        self.assertEqual(self.events.count(("GET", DETAIL)), 6)
        status = restarted.status()
        self.assertTrue(status["sync_error"])
        self.assertEqual(status["data"], initial["data"])
        self.assertEqual(status["forecast_kwh"], initial["forecast_kwh"])
        self.assertEqual(status["cost_month_eur"], "4.25")
        self.assertIsNone(restarted.db.get("retry"))
        self.assertFalse(restarted.db.get("login_pending"))
        self.assertFalse(restarted.db.get("blocked"))

    async def test_missing_ambiguous_or_challenged_forms_never_prompt(self):
        for html in (
            "",
            START * 2,
            START.replace("dummy-form", ""),
            START.replace('="0"', '="2"'),
            START.replace('="0"', '="invalid"'),
            START.replace('="0"', '="1"'),
            START.replace("authentication", "other"),
        ):
            self.events.clear()
            self.changed[LOGIN] = lambda body=html: sign_in_page(body)
            with self.subTest(case=html), self.assertRaises((AuthError, FormatError)):
                await check.probe(self.account)
            self.account.assert_not_called()
            self.assertEqual(self.events, [("GET", LOGIN)])

    async def test_preflight_needs_session_and_html(self):
        wrong_type = sign_in_page(START)
        wrong_type.content_type = "text/plain"
        for reply in (lambda: page(START), lambda: wrong_type):
            self.changed[LOGIN] = reply
            with self.assertRaises(FormatError):
                await check.probe(self.account)
            self.account.assert_not_called()

    async def test_wrong_password_and_challenge_never_repeat(self):
        for reply in (
            lambda: web.Response(status=401),
            lambda: page(START),
            lambda: web.json_response({"Fails": 1, "Message": "private message"}),
            lambda: web.json_response({"Fails": 2, "Message": "captcha"}),
        ):
            self.events.clear()
            self.changed[SUBMIT] = reply
            with self.assertRaises(AuthError) as caught:
                await check.probe(self.account)
            self.assertEqual(self.events, [("GET", LOGIN), ("POST", SUBMIT)])
            self.assertNotIn("private message", str(caught.exception))

    async def test_no_post_replay_foreign_origin_or_unexpected_actions(self):
        for status, location in (
            (307, "/Dashboard"),
            (308, "/Dashboard"),
            (302, "https://other.invalid"),
            (302, "//other.invalid/Dashboard"),
            (302, "/unexpected"),
            (302, "/legacy/login"),
            (302, "/Dashboard?password=hidden"),
            (302, "/Dashboard#hidden"),
        ):
            self.events.clear()
            self.changed[SUBMIT] = lambda s=status, loc=location: web.Response(
                status=s, headers={"Location": loc}
            )
            with (
                self.subTest(status=status, target=location),
                self.assertRaises(AuthError),
            ):
                await check.probe(self.account)
            self.assertEqual(self.events, [("GET", LOGIN), ("POST", SUBMIT)])

    async def test_uncertain_login_stops_as_auth_failure(self):
        for path, factory in (
            (SUBMIT, lambda: web.Response(status=503)),
            (SUBMIT, lambda: page(START)),
            (SUBMIT, lambda: web.json_response({"ShowTermsOfServicePage": True})),
            (SUBMIT, lambda: web.Response(body=b"private\xff")),
            (
                SUBMIT,
                lambda: web.Response(status=302, headers={"Location": "//[private"}),
            ),
            ("/Dashboard", lambda: web.Response(status=429)),
            (REFRESH, lambda: web.json_response({"OK": False})),
            (REFRESH, lambda: web.json_response({"ShowTermsOfServicePage": 0})),
            (RESIDENT, lambda: web.Response(text='{"Role":"Admin","Role":"Tenant"}')),
            (
                RESIDENT,
                lambda: web.json_response(
                    {"Role": "Tenant", "ShowTermsOfServicePage": None}
                ),
            ),
            (RESIDENT, lambda: web.json_response({"Fails": 1})),
            (RESIDENT, lambda: web.Response(status=302, headers={"Location": LOGIN})),
            (OVERVIEW, lambda: web.Response(status=302, headers={"Location": LOGIN})),
        ):
            self.events.clear()
            self.changed = {path: factory}
            with self.subTest(path=path):
                with self.assertRaises(AuthError) as caught:
                    await check.probe(self.account)
                self.assertNotIn("private", str(caught.exception))
                self.assertIsNone(caught.exception.__context__)
                self.assertEqual(self.events.count(("POST", SUBMIT)), 1)
                self.assertEqual(self.events[-1][1], path)

    async def test_challenge_precedes_form_validation(self):
        for html in (
            '<input name="CaptchaInputText">',
            '<div id="authentication" faildAttempts="1"></div>',
        ):
            self.events.clear()
            self.changed[LOGIN] = lambda body=html: sign_in_page(body)
            with self.subTest(html=html), self.assertRaises(check.Interactive):
                await check.probe(self.account)
            self.account.assert_not_called()
            self.assertEqual(self.events, [("GET", LOGIN)])

    async def test_role_terms_and_protected_access_are_verified(self):
        for path, factory in (
            (RESIDENT, lambda: web.json_response({"Role": "Admin"})),
            (
                RESIDENT,
                lambda: web.json_response(
                    {"Role": "Tenant", "ShowTermsOfServicePage": True}
                ),
            ),
            (REFRESH, lambda: page("<div>error</div>")),
            (TENANCY, lambda: page("<p>Select an apartment</p>")),
            (OVERVIEW, lambda: page(START + LINK)),
            (OVERVIEW, lambda: page(LINK.replace("Heizung", "Kaltwasser"))),
            (
                OVERVIEW,
                lambda: page(LINK.replace(DETAIL, "https://other.invalid" + DETAIL)),
            ),
            (
                OVERVIEW,
                lambda: page(
                    LINK.replace("Heizung", "Heizung&amp;mediumType=Kaltwasser")
                ),
            ),
        ):
            self.changed = {path: factory}
            self.events.clear()
            with self.subTest(stage=path), self.assertRaises((AuthError, FormatError)):
                await check.probe(self.account)
            self.assertEqual(self.events[-1], ("GET", path))
            self.assertNotIn(("GET", DETAIL), self.events)

    async def test_no_guessing_between_multiple_apartments(self):
        one = LINK.replace('Heizung">', 'Heizung&amp;wohnung=1">')
        for extra in (
            one + one.replace("wohnung=1", "wohnung=2"),
            LINK + one,
            LINK
            + '<select id="Nutzeinheiten"><option>A</option><option>B</option></select>',
            LINK + '<input type="radio" name="wohnung">',
        ):
            for path in (TENANCY, OVERVIEW):
                self.changed = {path: lambda body=extra: page(body)}
                self.events.clear()
                with (
                    self.subTest(path=path, extra=extra),
                    self.assertRaises(FormatError),
                ):
                    await check.probe(self.account)
                self.assertEqual(self.events[-1], ("GET", path))

    async def test_identical_navigation_links_are_one_destination(self):
        self.changed[OVERVIEW] = lambda: page(LINK + LINK)
        self.assertEqual((await check.probe(self.account))["years"], 2)

    async def test_login_and_data_are_reported_separately(self):
        self.changed[DETAIL] = lambda: page("<div>no chart</div>")
        output = io.StringIO()
        with (
            patch.object(check, "prompt", self.account),
            contextlib.redirect_stdout(output),
        ):
            self.assertNotEqual(await check.run(True), 0)
        message = output.getvalue()
        self.assertIn("Zugang zur Verbrauchsübersicht bestätigt", message)
        self.assertNotIn("Heizdaten ohne Browser bestätigt", message)
        self.assertNotIn("dummy", message)

    async def test_missing_monthly_access_is_not_counted_as_success(self):
        self.changed[DETAIL] = lambda: page(START + PICK)
        with self.assertRaises(AuthError):
            await check.probe(self.account)
        self.assertEqual(self.events.count(("POST", SUBMIT)), 1)

    async def test_non_interactive_input_never_reads_or_sends_password(self):
        with (
            patch("sys.stdin.isatty", return_value=False),
            patch("getpass.getpass") as prompt,
        ):
            with self.assertRaises(check.Cancelled):
                await check.probe(check.prompt)
            prompt.assert_not_called()
        self.assertNotIn(("POST", SUBMIT), self.events)

    async def test_cli_errors_do_not_print_portal_or_input(self):
        with patch.object(
            check,
            "probe",
            side_effect=ValueError("private message dummy-password dummy-form"),
        ):
            output = io.StringIO()
            with contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
                self.assertNotEqual(await check.run(True), 0)
            for value in (
                "private message",
                "dummy-password",
                "dummy-form",
                "Traceback",
            ):
                self.assertNotIn(value, output.getvalue())

    async def scheduled_http_failure(self, stage, status):
        self.events.clear()
        failure = web.Response(status=status, text="private-error")
        if stage == "last year":
            responses = iter((page(PICK), readings("2026"), failure))
            self.changed = {DETAIL: lambda: next(responses)}
        else:
            self.changed = {stage: lambda: failure}

        service = Connect(":memory:")
        self.addCleanup(service.db.conn.close)
        service.db.put(login={"email": "fake-user", "password": "dummy-password"})
        service.db.save({("2025-11", False): 4}, "previous", "history")
        now = datetime(2026, 1, 16, 5, tzinfo=UTC)
        request = ClientSession._request

        async def local_only(session, method, url, **kwargs):
            self.assertTrue(str(url).startswith(self.origin + "/"))
            return await request(session, method, url, **kwargs)

        with (
            patch.object(ClientSession, "_request", local_only),
            patch("app.server.now", return_value=now),
            self.assertLogs("brunata", "INFO") as logs,
        ):
            service.check_schedule(None)
            await service.job
            state = service.status()
        self.assertNotIn("private-error", str((logs.output, state)))
        self.assertEqual(self.events.count(("POST", SUBMIT)), 0 if stage == LOGIN else 1)
        self.assertEqual(self.events[-1][1], DETAIL if stage == "last year" else stage)
        if stage == "last year":
            self.assertEqual(self.events.count(("GET", DETAIL)), 3)
        self.assertEqual(service.db.months(False), {"2025-11": 4})
        self.assertEqual(service.db.months(True), {})
        self.assertEqual(state["last"], "previous")
        self.assertFalse(service.db.get("login_pending"))
        return state

    async def test_server_errors_retry_before_login_and_after_confirmation(self):
        for stage in (LOGIN, DETAIL, "last year"):
            for status in (500, 502, 503, 504):
                with self.subTest(stage=stage, status=status):
                    state = await self.scheduled_http_failure(stage, status)
                    self.assertEqual(state["next"], "2026-01-16T06:15:00+01:00")
                    self.assertEqual(state["next_reason"], "retry")
                    self.assertFalse(state["blocked"])

    async def test_uncertain_submission_and_client_errors_do_not_retry(self):
        for stage in (SUBMIT, REFRESH, RESIDENT, OVERVIEW, LOGIN, DETAIL):
            for status in ((401, 403, 429) if stage in (LOGIN, DETAIL) else (503,)):
                with self.subTest(stage=stage, status=status):
                    state = await self.scheduled_http_failure(stage, status)
                    self.assertNotEqual(state["next_reason"], "retry")
                    self.assertEqual(state["blocked"], status != 429)
