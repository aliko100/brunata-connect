"""Read the heating comparison through a caller-supplied HTTP transport."""

from collections.abc import Awaitable, Callable

from aiohttp import ClientError

from .diagnostics import log
from .monthly import FormatError, MonthlyPage, absolute_kwh, decode_chart, period

TRANSIENT_SERVER_ERRORS = (500, 502, 503, 504)

# The transport owns its destination, session, redirect policy and response lifetime.
GetPage = Callable[[dict[str, str], bool], Awaitable[tuple[int, str]]]


class AuthError(Exception):
    pass


def selected_years(available, history, years):
    offered = set(available)
    if history:
        return offered
    recent = set(sorted(offered, reverse=True)[:2])
    return recent | offered.intersection(years)


async def read_months(fetch_page: GetPage, history, *, years=()):
    """Request the selection, then one unadjusted, non-cumulative page per year."""

    async def get(params, ajax=False):
        status, body = await fetch_page(params, ajax)
        log.info("HTTP %s Status=%d", "Monatsdaten" if ajax else "Auswahlseite", status)
        if status in (401, 403):
            raise AuthError
        if status in TRANSIENT_SERVER_ERRORS:
            raise ClientError()
        if status != 200:
            raise FormatError("http_status")
        doc = MonthlyPage()
        doc.feed(body)
        doc.close()
        log.info(
            "HTTP Datenblöcke=%d Zeiträume=%d Gruppen=%d",
            len(doc.charts),
            len(doc.options.get("StartHp", [])),
            len(doc.options.get("Nutzergruppe", [])),
        )
        return doc

    first = await get({"mediumType": "Heizung"})
    choices = first.options.get("StartHp", [])
    if not choices:
        raise FormatError("period")
    media = [entry for entry in first.options.get("MediumType", []) if entry[2]]
    if len(media) > 1 or any(
        value.casefold() != "heizung" and "heizung" not in label.casefold()
        for value, label, _ in media
    ):
        raise FormatError("chart")
    groups = first.options.get("Nutzergruppe", [])
    if len(groups) != 1 or not groups[0][0].strip() or not absolute_kwh(groups[0][1]):
        raise FormatError("unit")
    offered = [(period(t), v) for v, t, _ in choices]
    if any(not y or v != f"01.01.{y}" for y, v in offered):
        raise FormatError("period")
    rows = {}
    selected = selected_years((y for y, _ in offered), history, years)
    for y in sorted(selected, reverse=True):
        log.info("HTTP Monatsabruf Jahr=%d", y)
        doc = await get(
            dict(
                startHp=f"01.01.{y}",
                mediumType="Heizung",
                nutzergruppennummer=groups[0][0],
                chartType="Column",
                witterungsbereinigt="false",
                relative="false",
                cumulated="false",
            ),
            True,
        )
        rows.update(decode_chart(doc, y))
    return rows
