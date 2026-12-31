"""Use the authenticated monthly HTML response, then the rendered chart if needed."""

import asyncio
import html
import json
import os
import re
from datetime import datetime
from decimal import Decimal
from html.parser import HTMLParser
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

from playwright.async_api import Error as BrowserError
from playwright.async_api import TimeoutError as BrowserTimeout
from playwright.async_api import async_playwright

from .diagnostics import log

PORTAL_ZONE = ZoneInfo("Europe/Berlin")
HOST = "online.brunata-koeln.de"
BASE = "https://" + HOST
LOGIN = BASE + "/legacy/login?returnUrl=/dashboard"
COMPARE = BASE + "/legacy/Uvi/Nutzer/MonthCompare?mediumType=Heizung"
MONTHS = [
    "jan",
    "feb",
    "mär",
    "apr",
    "mai",
    "jun",
    "jul",
    "aug",
    "sep",
    "okt",
    "nov",
    "dez",
]
FORECAST = re.compile(
    r"[*∗]|prognos|geschätzt|schätzung|hochrechnung|forecast|voraussichtlich",
    re.IGNORECASE,
)


class AuthError(Exception):
    pass


class FormatError(Exception):
    messages = {
        "repair": "Verlauf unvollständig. Bisherige Daten bleiben gespeichert. Bitte den Verlauf erneut importieren.",
        "http_status": "Monatsseite hat eine unerwartete HTTP-Antwort geliefert.",
        "http_series": "Datenreihen in der HTTP-Antwort nicht eindeutig.",
        "http_point": "Datum oder Prognosekennzeichen nicht eindeutig.",
        "period": "Abrechnungszeitraum nicht eindeutig erkannt.",
        "year": "Diagramm und ausgewähltes Kalenderjahr stimmen nicht überein.",
        "month": "Monatsachse konnte nicht zugeordnet werden.",
        "chart": "Keine auswertbare Heizungsreihe gefunden.",
        "missing": "Monatsseite geladen, aber weder Highcharts noch SVG verfügbar.",
        "overview": "Kein Link zum Heizungsvergleich in der Verbrauchsübersicht.",
        "empty": "Die ausgewählte Datenreihe enthält keine Monatswerte.",
        "unit": "Die Einheit der ausgewählten Reihe ist nicht eindeutig kWh.",
        "svg": "Die Monatsbeschriftungen im Diagramm sind nicht eindeutig.",
        "actual": "Kein abgeschlossener Monat mit Ist-Wert verfügbar.",
        "conflict": "Widersprüchliche Werte für denselben Monat.",
    }

    def __init__(self, reason=None):
        self.reason = reason if reason in self.messages else "format"
        super().__init__(
            self.messages.get(
                reason, "Monatswerte nicht eindeutig. Diagramm und Einheit prüfen."
            )
        )


class Readings(dict):
    def __init__(self, rows, source):
        super().__init__(rows)
        self.source = source


def number(v):
    if v is None or v in ("", "-", "–", "—"):
        return None
    if isinstance(v, str):
        v = re.sub(r"[\s*∗]|kWh", "", v, flags=re.IGNORECASE)
        if not re.fullmatch(r"(?:\d{1,3}(?:\.\d{3})+|\d+)(?:,\d+)?", v):
            raise FormatError
        v = v.replace(".", "").replace(",", ".")
    if type(v) not in (int, float, str):
        raise FormatError
    d = Decimal(str(v))
    if not d.is_finite() or not 0 <= d <= 10000000:
        raise FormatError
    return d


def merge(rows, key, value):
    if value is not None:
        if key in rows and rows[key] != value:
            raise FormatError("conflict")
        rows[key] = value


PERIOD = re.compile(r"01\.01\.(20\d\d)\s*[-–]\s*31\.12\.\1")
CURRENT = "ausgewählter abrechnungszeitraum"
PRIOR = "vorheriger abrechnungszeitraum"


def period(label):
    match = PERIOD.fullmatch(label.strip())
    if match:
        return int(match[1])
    if re.fullmatch(r"20\d\d", label.strip()):
        return int(label)


class MonthlyPage(HTMLParser):
    """Read only the portal's period options, selected group and chart placeholders."""

    def __init__(self):
        super().__init__()
        self.options = {}
        self.charts = []
        self.select = self.option = self.chart = None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "select":
            self.select = a.get("id")
        elif tag == "option" and self.select in (
            "StartHp",
            "Nutzergruppe",
            "MediumType",
        ):
            self.option = [a.get("value", ""), "", "selected" in a]
            self.options.setdefault(self.select, []).append(self.option)
        elif tag == "script" and a.get("type") == "text/plain" and "data-chart-id" in a:
            self.chart = ""

    def handle_data(self, data):
        if self.option is not None:
            self.option[1] += data
        if self.chart is not None:
            self.chart += data

    def handle_endtag(self, tag):
        if tag == "select":
            self.select = None
        if tag in ("option", "select"):
            self.option = None
        if tag == "script" and self.chart is not None:
            self.charts.append(self.chart)
            self.chart = None


def decode_chart(page, year):
    # Options may include JS formatter references. Decode only literal JSON arrays.
    charts = [c for c in page.charts if "Monatsvergleich Heizung" in c and "kWh" in c]
    if len(charts) != 1:
        raise FormatError("chart")
    if PERIOD.findall(charts[0]) != [str(year)]:
        raise FormatError("year")
    start = re.search(r'(?:"series"|\bseries)\s*:\s*\[', charts[0])
    if not start:
        raise FormatError("http_series")
    series, _ = json.JSONDecoder().raw_decode(charts[0][start.end() - 1 :])
    current = [s for s in series if s["name"].strip().casefold() == CURRENT]
    if len(current) != 1:
        raise FormatError("http_series")
    rows = {}
    for point in current[0]["data"]:
        if point is None or point["y"] is None:
            continue
        stamp = point["x"]
        flag = point["isHochrechnung"]
        if (
            type(flag) is not bool
            or type(stamp) not in (int, float)
            or not 1e11 < stamp < 5e12
        ):
            raise FormatError("http_point")
        # Local midnight on the first is still the previous day in UTC.
        month = datetime.fromtimestamp(stamp / 1000, PORTAL_ZONE).month
        merge(rows, (f"{year}-{month:02}", flag), number(point["y"]))
    if not rows:
        raise FormatError
    return rows


def _selected_years(available, history, years):
    offered = set(available)
    if history:
        return offered
    recent = set(sorted(offered, reverse=True)[:2])
    return recent | offered.intersection(years)


async def http_months(request, history, *, years=()):
    async def get(params, ajax=False):
        response = await request.get(
            COMPARE.split("?")[0],
            params=params,
            headers={"X-Requested-With": "XMLHttpRequest", "Referer": COMPARE}
            if ajax
            else {},
            timeout=15000,
            max_redirects=0,
        )
        try:
            log.info(
                "HTTP %s Status=%d",
                "Monatsdaten" if ajax else "Auswahlseite",
                response.status,
            )
            if response.status in (401, 403):
                raise AuthError
            if response.status != 200:
                raise FormatError("http_status")
            doc = MonthlyPage()
            doc.feed(await response.text())
            doc.close()
            log.info(
                "HTTP Datenblöcke=%d Zeiträume=%d Gruppen=%d",
                len(doc.charts),
                len(doc.options.get("StartHp", [])),
                len(doc.options.get("Nutzergruppe", [])),
            )
            return doc
        finally:
            await response.dispose()

    first = await get({"mediumType": "Heizung"})
    choices = first.options.get("StartHp", [])
    if not choices:
        raise FormatError("period")
    groups = first.options.get("Nutzergruppe", [])
    if len(groups) != 1 or "kWh" not in groups[0][1]:
        raise FormatError("unit")
    offered = [(period(t), v) for v, t, _ in choices]
    if any(not y or v != f"01.01.{y}" for y, v in offered):
        raise FormatError("period")
    rows = {}
    selected = _selected_years((y for y, _ in offered), history, years)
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


def _forecast(name, point):
    details = html.unescape(
        f"{name} {point['label']} {point['value']} {point.get('extra', '')}"
    )
    return point.get("estimated") is True or bool(FORECAST.search(details))


def parse(snapshot, selected=None):
    rows = {}
    for series in snapshot:
        name = series["name"].strip()
        # Read each period from its own selected series. A comparison can be partial.
        if name.casefold().startswith(PRIOR):
            continue
        if name.casefold().startswith(CURRENT):
            if not selected or PERIOD.findall(series.get("subtitle") or "") != [
                str(selected)
            ]:
                raise FormatError("year")
        if re.search(
            r"kumuliert|witterungsbereinigt", series.get("title") or "", re.IGNORECASE
        ):
            raise FormatError
        if re.search(
            r"witterung|kumuliert|durchschnitt|vergleichshaushalt|liegenschaft|warmwasser|bereinigt|zielwert",
            name,
            re.IGNORECASE,
        ):
            continue
        if not re.search("kWh", series["unit"], re.IGNORECASE):
            continue
        for p in series["points"]:
            label = str(p["label"]).strip()
            short = label.lower()[:3].replace("mrz", "mär")
            if short not in MONTHS:
                if p["value"] is not None:
                    raise FormatError("month")
                continue
            years = set(re.findall(r"\b(?:19|20)\d{2}\b", name + " " + label))
            if len(years) > 1:
                raise FormatError
            year = int(next(iter(years))) if years else selected
            if not year or ("vorjahr" in name.lower() and not years):
                raise FormatError
            m = f"{year}-{MONTHS.index(short) + 1:02}"
            merge(rows, (m, _forecast(name, p)), number(p["value"]))
    if not rows:
        raise FormatError("empty" if snapshot else "chart")
    return rows


CHARTS = """() => (window.Highcharts?.charts || []).filter(c=>c && c.renderTo.offsetWidth)
.flatMap(c=>c.series.filter(s=>s.visible && !s.options.isInternal).map(s=>({
 name:s.name, subtitle:c.subtitle?.textStr || "", title:c.title?.textStr, unit:[s.yAxis?.axisTitle?.textStr,s.tooltipOptions?.valueSuffix,c.title?.textStr,
 c.renderTo.textContent].join(' '),
 points:s.points.map(p=>{
 let tooltip = '';
 if (!c.tooltip?.shared && !c.tooltip?.options?.shared && p.y != null && c.tooltip?.options?.enabled !== false && c.tooltip?.refresh) {
   c.tooltip.refresh([p]);
   tooltip = c.tooltip.label?.element?.textContent || c.tooltip.label?.text?.textStr || '';
 }
 return {
 label:s.xAxis?.options?.type==='datetime' || (Number.isFinite(p.x) && Math.abs(p.x)>1e10)
   ? ['Jan','Feb','Mrz','Apr','Mai','Jun','Jul','Aug','Sep','Okt','Nov','Dez'][Number(new Intl.DateTimeFormat('en-US',{timeZone:'Europe/Berlin',month:'numeric'}).format(p.x))-1] : String(p.category ?? p.name),
 estimated:p.isHochrechnung === true || p.options?.isHochrechnung === true,
 value:p.y, extra:[tooltip,p.name,p.options?.description,p.dataLabel?.element?.textContent,
 s.xAxis?.ticks?.[p.x]?.label?.element?.textContent,p.graphic?.element?.getAttribute('aria-label'),
 Object.values(p.options?.custom || {}).join(' '),p.options?.isForecast?'Prognose':''].join(' ')
 }})
})))"""


# The portal also renders an SVG when the global Highcharts object is absent.
# Read only the selected series, in point order (labels can be shifted visually).
SVG = """() => [...document.querySelectorAll('svg.highcharts-root')].filter(svg=>
    svg.querySelector('.highcharts-title')?.textContent.trim()==='Monatsvergleich Heizung'
).map(svg=>{
    const legends = [...svg.querySelectorAll('.highcharts-legend-item')].filter(e=>
        e.textContent.trim()==='Ausgewählter Abrechnungszeitraum');
    const id = legends.length===1 && [...legends[0].classList].find(c=>/^highcharts-series-[0-9]+$/.test(c));
    const text = sel => [...svg.querySelectorAll(sel)].map(e=>e.textContent.trim());
    return {period:text('.highcharts-subtitle').join(' '),
        unit:text('.highcharts-axis-title').join(' '),
        months:text('.highcharts-xaxis-labels text'),
        values:id ? text('.highcharts-data-labels.'+id+' text') : []};
})"""


def parse_svg(charts, year, snapshot=()):
    if len(charts) != 1:
        raise FormatError("svg")
    chart = charts[0]
    labels, values = chart["months"], chart["values"]
    log.info(
        "SVG Jahr=%d Monatsnamen=%d Beschriftungen=%d", year, len(labels), len(values)
    )
    if PERIOD.findall(chart["period"]) != [str(year)]:
        raise FormatError("year")
    if not re.fullmatch(r"Verbrauch\s+in\s+kWh", chart["unit"].strip(), re.I):
        raise FormatError("unit")
    if not labels or len(labels) != len(values):
        raise FormatError("svg")
    # The SVG axis owns the month. Point timestamps can be shifted, but
    # Highcharts may be the only source of a forecast marker.
    points = []
    if snapshot:
        current = [
            s for s in snapshot if s["name"].strip().casefold().startswith(CURRENT)
        ]
        if len(current) != 1:
            raise FormatError("svg")
        series = current[0]
        if PERIOD.findall(series.get("subtitle") or "") != [str(year)]:
            raise FormatError("year")
        points = [
            (number(p["value"]), _forecast(series["name"], p))
            for p in series["points"] if p["value"] is not None
        ]
        if len(points) != len(values):
            raise FormatError("svg")
    rows = {}
    last = 0
    for index, (label, raw) in enumerate(zip(labels, values, strict=True)):
        short = label.lower()[:3].replace("mrz", "mär")
        if short not in MONTHS or MONTHS.index(short) + 1 <= last:
            raise FormatError("month")
        last = MONTHS.index(short) + 1
        parts = {part.strip() for part in raw.split("\u200b") if part.strip()}
        if len(parts) != 1:
            raise FormatError("svg")
        value = parts.pop()
        amount = number(value)
        forecast = bool(FORECAST.search(value))
        if points:
            point_value, estimated = points[index]
            if point_value != amount:
                raise FormatError("svg")
            forecast = forecast or estimated
        merge(rows, (f"{year}-{last:02}", forecast), amount)
    if not rows:
        raise FormatError("empty")
    return rows


READY = """() => !!window.Highcharts?.charts?.some(c=>c?.series?.length)
    || !!document.querySelector('svg.highcharts-root .highcharts-data-labels text')"""


async def selected_rows(frame, year, koeln):
    # The portal's own labelled month axis takes precedence over converted dates.
    if koeln:
        charts = await frame.evaluate(SVG)
        if (
            len(charts) == 1
            and charts[0]["values"]
            and len(charts[0]["values"]) == len(charts[0]["months"])
        ):
            rows = parse_svg(charts, year, await frame.evaluate(CHARTS))
            log.info("Kalendermonate aus der beschrifteten Portalachse übernommen.")
            return rows
    try:
        snapshot = await frame.evaluate(CHARTS)
    except BrowserError:
        if not koeln:
            raise
        log.warning("Highcharts-Zugriff fehlgeschlagen. Prüfe SVG.")
        return parse_svg(await frame.evaluate(SVG), year)
    log.info(
        "Diagramm Jahr=%d Reihen=%d Punkte=%d kWh=%s",
        year,
        len(snapshot),
        sum(len(s["points"]) for s in snapshot),
        any("kwh" in s["unit"].lower() for s in snapshot),
    )
    try:
        return parse(snapshot, year)
    except FormatError as error:
        if not koeln or error.reason not in ("chart", "month", "empty", "unit"):
            raise
        log.warning("Diagrammdaten nicht lesbar (%s). Prüfe SVG.", error.reason)
        return parse_svg(await frame.evaluate(SVG), year, snapshot)


async def settle(frame):
    await frame.wait_for_function(READY, timeout=15000)
    await frame.wait_for_function(
        "() => !window.jQuery?.active && !document.querySelector('[aria-busy=true]')"
    )
    await frame.wait_for_timeout(500)


async def read_chart(frame, history, *, years=()):
    await settle(frame)
    switches = frame.locator(
        "#Cumulated_Value,#Witterungsbereinigt_Value,#Relative_Value"
    ).or_(frame.get_by_label(re.compile("kumul|witterung", re.IGNORECASE)))
    for control in await switches.all():
        if await control.is_checked():
            await control.uncheck()
            await settle(frame)
            if await control.is_checked():
                raise FormatError
    choices = []
    for select in await frame.locator("select").all():
        options = await select.locator("option").evaluate_all(
            "os=>os.map(o=>[o.value,o.text.trim(),o.selected])"
        )
        offered = [(v, period(t), s) for v, t, s in options if period(t)]
        if offered:
            choices.append((select, offered))
    if not choices:
        if history:
            raise FormatError("period")
        return parse(await frame.evaluate(CHARTS))
    if len(choices) != 1:
        raise FormatError("period")
    select, offered = choices[0]
    selected = _selected_years((y for _, y, _ in offered), history, years)
    koeln = await select.get_attribute("id") == "StartHp"
    log.info("Browser Zeiträume=%d Kölner Jahresauswahl=%s", len(offered), koeln)
    rows = {}
    for v, y, active in sorted(offered, key=lambda x: x[2], reverse=True):
        if y not in selected:
            continue
        if not active:
            log.info("Wechsel zu Jahr=%d", y)
            before = None if koeln else await frame.evaluate(CHARTS)
            await select.select_option(v, force=True)
            if koeln:
                await frame.wait_for_function(
                    """year => window.Highcharts?.charts?.some(c=>c?.renderTo.offsetWidth &&
                    c.subtitle?.textStr?.includes('01.01.' + year)) ||
                    [...document.querySelectorAll('svg.highcharts-root .highcharts-subtitle')].some(e=>e.textContent.includes('01.01.'+year))""",
                    arg=y,
                    timeout=20000,
                )
            await settle(frame)
            if await select.input_value() != v or (
                not koeln and await frame.evaluate(CHARTS) == before
            ):
                raise FormatError
        if await frame.locator(
            "#Cumulated_Value:checked,#Witterungsbereinigt_Value:checked,#Relative_Value:checked"
        ).count():
            raise FormatError("unit")
        batch = await selected_rows(frame, y, koeln)
        if not any(m.startswith(str(y)) for m, _ in batch):
            raise FormatError("year")
        for key, value in batch.items():
            merge(rows, key, value)
    if not rows:
        raise FormatError
    return rows


async def find_chart(page, timeout):
    deadline = asyncio.get_running_loop().time() + timeout
    while asyncio.get_running_loop().time() < deadline:
        for frame in page.frames:
            if frame.is_detached() or urlsplit(frame.url).netloc != HOST:
                continue
            if (
                "login" in urlsplit(frame.url).path.lower()
                or await frame.locator("input[type=password]").count()
            ):
                raise AuthError
            if await frame.evaluate(READY):
                return frame
        await asyncio.sleep(0.3)
    log.warning(
        "Monatsansicht nicht bereit. Frames=%d Jahresauswahl=%d Datenblöcke=%d SVG=%d",
        len(page.frames),
        await page.locator("select#StartHp").count(),
        await page.locator('script[type="text/plain"][data-chart-id]').count(),
        await page.locator("svg.highcharts-root").count(),
    )
    return None


async def browser_months(page, history, *, years=()):
    response = await page.goto(COMPARE, wait_until="domcontentloaded")
    log.info("Browser Monatsseite HTTP=%s", response.status if response else "-")
    if response and response.status in (401, 403):
        raise AuthError
    frame = await find_chart(page, 20)
    if frame is None:
        log.warning("Öffne den Monatsvergleich über die Verbrauchsübersicht.")
        response = await page.goto(
            BASE + "/legacy/Uvi/Nutzer/Index", wait_until="domcontentloaded"
        )
        log.info("Übersicht HTTP=%s", response.status if response else "-")
        if "login" in urlsplit(page.url).path.lower():
            raise AuthError
        link = page.locator('a[href*="MonthCompare?mediumType=Heizung"]')
        try:
            await link.first.wait_for(state="attached", timeout=10000)
        except BrowserTimeout as error:
            raise FormatError("overview") from error
        await page.goto(
            COMPARE,
            referer=BASE + "/legacy/Uvi/Nutzer/Index",
            wait_until="domcontentloaded",
        )
        frame = await find_chart(page, 25)
    if frame is None:
        raise FormatError("missing")
    log.info("Monatsansicht geladen. Eingebetteter Frame=%s", frame != page.main_frame)
    return Readings(await read_chart(frame, history, years=years), "Diagramm")


async def extract(page, login, mode, *, years=()):
    async def restrict(route):
        url = urlsplit(route.request.url)
        if url.scheme == "https" and url.netloc == HOST:
            await route.continue_()
        else:
            await route.abort()

    await page.route("**/*", restrict)
    page.set_default_timeout(15000)

    def resource(response):
        if response.status >= 400 and response.request.resource_type in (
            "document",
            "script",
            "xhr",
            "fetch",
        ):
            log.warning(
                "Ressource Typ=%s HTTP=%d",
                response.request.resource_type,
                response.status,
            )

    def failed(request):
        if request.resource_type in ("document", "script", "xhr", "fetch"):
            log.warning(
                "Anfrage fehlgeschlagen. Typ=%s Portalhost=%s",
                request.resource_type,
                urlsplit(request.url).netloc == HOST,
            )

    page.on("requestfailed", failed)
    page.on("response", resource)
    page.on("pageerror", lambda _: log.warning("JavaScript-Fehler im Portal."))
    response = await page.goto(LOGIN, wait_until="domcontentloaded")
    log.info("Anmeldeseite HTTP=%s", response.status if response else "-")
    if urlsplit(page.url).netloc != HOST or urlsplit(page.url).scheme != "https":
        raise AuthError
    await page.locator("#username").fill(login["email"])
    await page.locator("#password").fill(login["password"])
    await page.get_by_role("button", name="Jetzt anmelden").click()
    try:
        await page.wait_for_function("""() => !location.pathname.toLowerCase().includes("login")
                && !document.querySelector('input[type=password]')""")
    except BrowserTimeout as e:
        raise AuthError from e
    log.info("Anmeldeseite verlassen. Starte HTTP-Abruf.")
    try:
        rows = await http_months(page.request, mode == "history", years=years)
        return Readings(rows, "HTTP")
    except (
        FormatError,
        KeyError,
        TypeError,
        ValueError,
        AttributeError,
        BrowserError,
    ) as error:
        log.warning(
            "HTTP-Auswertung abgebrochen. Grund=%s. Wechsle zur Browseransicht.",
            error.reason if isinstance(error, FormatError) else type(error).__name__,
        )
    return await browser_months(page, mode == "history", years=years)


async def fetch(login, mode, *, years=()):
    env = {
        k: v for k, v in os.environ.items() if k in ("PATH", "HOME", "LANG", "TMPDIR")
    }
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(
            executable_path=os.getenv("CHROMIUM"),
            env=env,
            args=["--disable-dev-shm-usage"],
        )
        try:
            page = await browser.new_page(
                locale="de-DE",
                timezone_id=PORTAL_ZONE.key,
                service_workers="block",
                accept_downloads=False,
            )
            return await extract(page, login, mode, years=years)
        finally:
            await browser.close()
