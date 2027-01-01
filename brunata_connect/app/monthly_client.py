"""Fetch monthly heating data with an existing authenticated HTTP session."""

import asyncio
from decimal import Decimal
from html.parser import HTMLParser

from aiohttp import ClientError, ClientSession, ClientTimeout
from yarl import URL

from .monthly import FormatError
from .monthly_http import AuthError, read_months

MONTH_COMPARE = "https://online.brunata-koeln.de/legacy/Uvi/Nutzer/MonthCompare"
MAX_PAGE_BYTES = 2 * 1024 * 1024
TOTAL_SECONDS = 60


class _LoginCheck(HTMLParser):
    def handle_starttag(self, tag, attrs):
        attr = dict(attrs)
        # The unrendered Cologne sign-in page only contains a widget placeholder.
        if attr.get("id") == "authentication" or (
            tag == "input"
            and (
                (attr.get("type") or "").lower() == "password"
                or (attr.get("name") or "").casefold() == "captchainputtext"
            )
        ):
            raise AuthError


async def fetch_months(
    session: ClientSession, history: bool, *, years=()
) -> dict[tuple[str, bool], Decimal]:
    """Return all selected years together. Session lifetime belongs to the caller."""

    async def get(params, ajax):
        headers = (
            {
                "X-Requested-With": "XMLHttpRequest",
                "Referer": MONTH_COMPARE + "?mediumType=Heizung",
            }
            if ajax
            else {}
        )
        async with session.get(
            MONTH_COMPARE,
            params=params,
            headers=headers,
            allow_redirects=False,
            raise_for_status=False,
            timeout=ClientTimeout(total=15),
        ) as response:
            if response.status in (301, 302, 303, 307, 308):
                # Inspect the destination without following or logging it.
                target = response.url.join(URL(response.headers.get("Location", "")))
                if (
                    target.origin() == response.url.origin()
                    and target.raw_path.casefold() == "/legacy/login"
                ):
                    raise AuthError
            if response.status != 200:
                return response.status, ""
            if response.content_type != "text/html":
                raise FormatError("http_status")
            # Bound actual bytes, including compressed and chunked responses.
            body = bytearray()
            async for chunk in response.content.iter_chunked(65536):
                if len(body) + len(chunk) > MAX_PAGE_BYTES:
                    raise FormatError("http_status")
                body.extend(chunk)
            text = body.decode("utf-8-sig")
            check = _LoginCheck()
            check.feed(text)
            check.close()
            return response.status, text

    try:
        async with asyncio.timeout(TOTAL_SECONDS):
            return await read_months(get, history, years=years)
    except (TimeoutError, ClientError):
        # aiohttp errors may include the full URL with private group parameters.
        raise ClientError("Monatsdaten konnten nicht abgerufen werden.") from None
    except (ValueError, RecursionError):
        raise FormatError() from None
