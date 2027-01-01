"""One fresh, bounded session for the regular Cologne resident login."""

import asyncio
import json
from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager
from html.parser import HTMLParser
from urllib.parse import parse_qs, urljoin, urlsplit

from aiohttp import (
    ClientConnectorCertificateError,
    ClientError,
    ClientSession,
    ClientTimeout,
    CookieJar,
)
from yarl import URL

from . import __version__
from .monthly import FormatError
from .monthly_client import MAX_PAGE_BYTES
from .monthly_http import TRANSIENT_SERVER_ERRORS, AuthError

ORIGIN = "https://online.brunata-koeln.de"
LOGIN = "/legacy/login"
SUBMIT = "/legacy/Account/Login"
OVERVIEW = "/legacy/Uvi/Nutzer/Index"
TENANCY = "/legacy/Nutzer/Nutzeinheiten"
MONTHS = "/legacy/Uvi/Nutzer/MonthCompare"
REFRESH = "/legacy/account/refreshSession"
RESIDENT = "/legacy/spa/currentUser"
# Only navigation within the resident flow, never resubmit a form on redirect.
LANDINGS = frozenset(
    path.casefold()
    for path in (
        "/Dashboard",
        "/Nutzer/Nutzeinheiten",
        "/Uvi/Nutzer/Index",
        TENANCY,
        OVERVIEW,
    )
)


class Cancelled(AuthError):
    """No login submitted."""


class Interactive(AuthError):
    """An interactive step must be completed in the official portal."""


class _Page(HTMLParser):
    def __init__(self, source):
        super().__init__()
        self.widgets = []
        self.fields = []
        self.password = False
        self.challenge = False
        self.heating = False
        self.choice = False
        self.feed(source)
        self.close()

    def handle_starttag(self, tag, attrs):
        info = dict(attrs)
        if info.get("id") == "authentication":
            self.widgets.append(info)
        if tag == "input":
            if info.get("name") == "__RequestVerificationToken":
                self.fields.append(info.get("value"))
            if (info.get("type") or "").lower() == "password":
                self.password = True
            if (info.get("name") or "").lower() == "captchainputtext":
                self.challenge = True
        if tag == "select" or (
            tag == "input" and (info.get("type") or "").lower() == "radio"
        ):
            field = f"{info.get('name', '')} {info.get('id', '')}".casefold()
            if any(
                key in field
                for key in (
                    "wohnung",
                    "nutzeinheit",
                    "nutzungseinheit",
                    "tenancy",
                    "liegenschaft",
                )
            ):
                self.choice = True
        if tag == "a" and info.get("href"):
            url = urlsplit(urljoin(ORIGIN, info["href"]))
            origin = urlsplit(ORIGIN)
            if (url.scheme, url.netloc, url.path) != (
                origin.scheme,
                origin.netloc,
                MONTHS,
            ):
                return
            query = parse_qs(url.query, keep_blank_values=True)
            if "Heizung" in query.get("mediumType", ()):
                # Extra context must not be discarded by the fixed monthly request.
                if query != {"mediumType": ["Heizung"]} or url.fragment:
                    self.choice = True
                else:
                    self.heating = True

    def form(self):
        if self.challenge or any(w.get("faildattempts") != "0" for w in self.widgets):
            raise Interactive()
        if len(self.widgets) != 1 or len(self.fields) != 1 or not self.fields[0]:
            raise FormatError()
        return self.fields[0], self.widgets[0].get("captchatoken") or ""

    def require_protected_page(self):
        if self.password or self.widgets or self.challenge:
            raise AuthError()
        if self.choice or not self.heating:
            raise FormatError("overview")


def _landing(current, location):
    if not location or any(c in location for c in ("\\", "\r", "\n")):
        raise FormatError("http_status")
    dest = urlsplit(urljoin(ORIGIN + current, location))
    origin = urlsplit(ORIGIN)
    if (
        (dest.scheme, dest.netloc) != (origin.scheme, origin.netloc)
        or dest.query
        or dest.fragment
        or dest.path.casefold() not in LANDINGS
    ):
        raise FormatError("http_status")
    return dest.path


async def _request(client, path, *, form=None):
    if form is not None and path != SUBMIT:
        raise FormatError("http_status")
    for _ in range(5):
        headers = {}
        if form is not None:
            headers = {
                "Origin": ORIGIN,
                "Referer": ORIGIN + LOGIN,
                "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
            }
        elif path in (RESIDENT, REFRESH):
            headers = {"X-Requested-With": "XMLHttpRequest"}
        async with client.request(
            "POST" if form is not None else "GET",
            ORIGIN + path,
            data=form,
            headers=headers,
            allow_redirects=False,
        ) as response:
            # Only the public preflight is safe to repeat before login is confirmed.
            if path == LOGIN and response.status in TRANSIENT_SERVER_ERRORS:
                raise ClientError()
            if response.status in (401, 403):
                raise AuthError()
            if response.status in (301, 302, 303, 307, 308):
                if path in (LOGIN, RESIDENT, REFRESH) or (
                    form is not None and response.status in (307, 308)
                ):
                    raise FormatError("http_status")
                path = _landing(path, response.headers.get("Location"))
                form = None
                continue
            if response.status != 200:
                raise FormatError("http_status")
            if (
                path in (LOGIN, TENANCY, OVERVIEW)
                and response.content_type != "text/html"
            ):
                raise FormatError("http_status")
            body = bytearray()
            async for chunk in response.content.iter_chunked(65536):
                if len(body) + len(chunk) > MAX_PAGE_BYTES:
                    raise FormatError("http_status")
                body.extend(chunk)
            return body.decode("utf-8-sig")
    raise FormatError("http_status")


def _unique_fields(pairs):
    fields = dict(pairs)
    if len(fields) != len(pairs):
        raise AuthError()
    return fields


def _check_status(status):
    if not isinstance(status, dict):
        raise AuthError()
    if status.get("ShowTermsOfServicePage", False) is not False:
        raise Interactive()
    if "Fails" in status:
        if type(status["Fails"]) is int and status["Fails"] >= 2:
            raise Interactive()
        raise AuthError()
    if status.get("OK", True) is not True:
        raise AuthError()


async def _start(client, form):
    source = await _request(client, SUBMIT, form=form)
    try:
        outcome = json.loads(source, object_pairs_hook=_unique_fields)
    except ValueError:
        outcome = None
    if isinstance(outcome, dict):
        _check_status(outcome)
    landing = _Page(source)
    if landing.widgets or landing.password or landing.challenge:
        raise AuthError()

    for path in (REFRESH, RESIDENT):
        text = await _request(client, path)
        profile = json.loads(text, object_pairs_hook=_unique_fields)
        _check_status(profile)
        if path == RESIDENT and profile.get("Role") != "Tenant":
            raise AuthError()

    # Display preference for the portal's embedded view, scoped to this session.
    client.cookie_jar.update_cookies({".contentOnly": "true"}, response_url=URL(ORIGIN))
    for path in (TENANCY, OVERVIEW):
        _Page(await _request(client, path)).require_protected_page()


def _credentials(provider):
    try:
        username, password = provider()
        if all(isinstance(item, str) and item for item in (username, password)):
            return username, password
    except Exception:
        # Never retain an input error (or its potentially private message).
        pass
    raise Cancelled()


async def _preflight(client):
    try:
        form = _Page(await _request(client, LOGIN)).form()
        if not client.cookie_jar.filter_cookies(URL(ORIGIN + SUBMIT)):
            raise FormatError()
        return form
    except ClientConnectorCertificateError:
        raise
    except (ClientError, TimeoutError):
        failure = ClientError()
    except (ValueError, RecursionError, AssertionError):
        failure = FormatError()
    raise failure


@asynccontextmanager
async def resident_session(
    credentials: Callable[[], tuple[str, str]] | None = None,
) -> AsyncIterator[ClientSession | None]:
    """Yield a verified session, or None after public preflight without credentials."""
    async with ClientSession(
        cookie_jar=CookieJar(quote_cookie=False),
        trust_env=False,
        timeout=ClientTimeout(total=15),
        headers={"User-Agent": f"BRUNATA-Connect/{__version__}"},
    ) as client:
        csrf, state = await _preflight(client)
        if credentials is None:
            yield None
            return

        username, password = _credentials(credentials)
        deadline = asyncio.get_running_loop().time() + 90
        try:
            async with asyncio.timeout_at(deadline):
                await _start(
                    client,
                    {
                        "Username": username,
                        "Password": password,
                        "CaptchaInputText": "",
                        "CaptchaDeText": state,
                        "returnUrl": "/Dashboard",
                        "__RequestVerificationToken": csrf,
                    },
                )
        except FormatError as error:
            if error.reason == "overview":
                raise
        except (ClientError, TimeoutError, ValueError, RecursionError, AssertionError):
            pass
        else:
            del username, password, credentials, csrf, state
            async with asyncio.timeout_at(deadline):
                yield client
            return
        # The submission may have reached the server. Discard the original error,
        # including any private response bytes, and prevent automatic login retries.
        raise AuthError()
