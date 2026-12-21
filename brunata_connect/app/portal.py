"""Use the authenticated monthly HTML response, then the rendered chart if needed."""

import asyncio
import html
import json
import os
import re
from datetime import UTC, datetime
from decimal import Decimal
from html.parser import HTMLParser
from urllib.parse import urlsplit

from playwright.async_api import Error as BrowserError
from playwright.async_api import TimeoutError as BrowserTimeout
from playwright.async_api import async_playwright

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
        "period": "Abrechnungszeitraum nicht eindeutig erkannt.",
        "year": "Diagramm und ausgewähltes Kalenderjahr stimmen nicht überein.",
        "month": "Monatsachse konnte nicht zugeordnet werden.",
        "chart": "Kein Heizungsdiagramm in kWh gefunden.",
        "actual": "Kein abgeschlossener Monat mit Ist-Wert verfügbar.",
        "conflict": "Widersprüchliche Werte für denselben Monat.",
    }

    def __init__(self, reason=None):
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
    if len(charts) != 1 or PERIOD.findall(charts[0]) != [str(year)]:
        raise FormatError
    start = re.search(r'(?:"series"|\bseries)\s*:\s*\[', charts[0])
    if not start:
        raise FormatError
    series, _ = json.JSONDecoder().raw_decode(charts[0][start.end() - 1 :])
    current = [s for s in series if s["name"].strip().casefold() == CURRENT]
    if len(current) != 1:
        raise FormatError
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
            raise FormatError
        month = datetime.fromtimestamp(stamp / 1000, UTC).month
        merge(rows, (f"{year}-{month:02}", flag), number(point["y"]))
    if not rows:
        raise FormatError
    return rows


async def http_months(request, history):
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
            if response.status in (401, 403):
                raise AuthError
            if response.status != 200:
                raise FormatError
            doc = MonthlyPage()
            doc.feed(await response.text())
            doc.close()
            return doc
        finally:
            await response.dispose()

    first = await get({"mediumType": "Heizung"})
    choices = first.options["StartHp"]
    groups = first.options["Nutzergruppe"]
    if len(groups) != 1 or "kWh" not in groups[0][1]:
        raise FormatError
    years = [(period(t), v) for v, t, _ in choices]
    if not years or any(not y or v != f"01.01.{y}" for y, v in years):
        raise FormatError
    rows = {}
    for y, v in sorted(years, reverse=True)[: None if history else 2]:
        doc = await get(
            dict(
                startHp=v,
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
            raw = p["value"]
            details = html.unescape(f"{name} {label} {raw} {p.get('extra', '')}")
            forecast = p.get("estimated") is True or bool(FORECAST.search(details))
            merge(rows, (m, forecast), number(raw))
    if not rows:
        raise FormatError("chart")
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
   ? ['Jan','Feb','Mrz','Apr','Mai','Jun','Jul','Aug','Sep','Okt','Nov','Dez'][Number(Highcharts.dateFormat('%m',p.x))-1] : String(p.category ?? p.name),
 estimated:p.isHochrechnung === true || p.options.isHochrechnung === true,
 value:p.y, extra:[tooltip,p.name,p.options.description,p.dataLabel?.element?.textContent,
 s.xAxis?.ticks?.[p.x]?.label?.element?.textContent,p.graphic?.element?.getAttribute('aria-label'),
 Object.values(p.options.custom || {}).join(' '),p.options.isForecast?'Prognose':''].join(' ')
 }})
})))"""


async def settle(frame):
    await frame.wait_for_function(
        "() => window.Highcharts?.charts?.some(c=>c?.series?.length)", timeout=15000
    )
    await frame.wait_for_function(
        "() => !window.jQuery?.active && !document.querySelector('[aria-busy=true]')"
    )
    await frame.wait_for_timeout(500)


async def read_chart(frame, history):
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
        years = [(v, period(t), s) for v, t, s in options if period(t)]
        if years:
            choices.append((select, years))
    if not choices:
        if history:
            raise FormatError("period")
        return parse(await frame.evaluate(CHARTS))
    if len(choices) != 1:
        raise FormatError("period")
    select, years = choices[0]
    koeln = await select.get_attribute("id") == "StartHp"
    rows = {}
    for v, y, active in sorted(years, key=lambda x: x[2], reverse=True):
        if not active:
            if not history and y < max(t[1] for t in years) - 1:
                continue
            before = await frame.evaluate(CHARTS)
            await select.select_option(v, force=True)
            if koeln:
                await frame.wait_for_function(
                    """year => window.Highcharts?.charts?.some(c=>c?.renderTo.offsetWidth &&
                    c.subtitle?.textStr?.includes('01.01.' + year))""",
                    arg=y,
                    timeout=20000,
                )
            await settle(frame)
            if (
                await select.input_value() != v
                or await frame.evaluate(CHARTS) == before
            ):
                raise FormatError
        batch = parse(await frame.evaluate(CHARTS), y)
        if not any(m.startswith(str(y)) for m, _ in batch):
            raise FormatError("year")
        for key, value in batch.items():
            merge(rows, key, value)
    if not rows:
        raise FormatError
    return rows


async def extract(page, login, mode):
    async def restrict(route):
        url = urlsplit(route.request.url)
        if url.scheme == "https" and url.netloc == HOST:
            await route.continue_()
        else:
            await route.abort()

    await page.route("**/*", restrict)
    page.set_default_timeout(15000)
    await page.goto(LOGIN, wait_until="domcontentloaded")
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
    try:
        return Readings(await http_months(page.request, mode == "history"), "HTTP")
    except (FormatError, KeyError, TypeError, ValueError, AttributeError, BrowserError):
        # Non-JSON chart options or an unsupported layout require the rendered chart.
        pass
    response = await page.goto(COMPARE, wait_until="domcontentloaded")
    if response and response.status in (401, 403):
        raise AuthError
    for _ in range(60):
        for frame in page.frames:
            if (
                "login" in urlsplit(frame.url).path.lower()
                or await frame.locator("input[type=password]").count()
            ):
                raise AuthError
            if await frame.evaluate(
                "() => !!window.Highcharts?.charts?.some(c=>c?.series?.length)"
            ):
                return Readings(await read_chart(frame, mode == "history"), "Diagramm")
        await asyncio.sleep(0.25)
    raise FormatError("chart")


async def fetch(login, mode):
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
                locale="de-DE", service_workers="block", accept_downloads=False
            )
            return await extract(page, login, mode)
        finally:
            await browser.close()
