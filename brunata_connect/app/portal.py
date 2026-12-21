"""Read only rendered portal content. No private API or stored browser profile."""

import asyncio
import html
import os
import re
from decimal import Decimal
from urllib.parse import urlsplit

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
    pass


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
            raise FormatError
        rows[key] = value


def parse(snapshot, selected=None):
    rows = {}
    for series in snapshot:
        name = series["name"]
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
                    raise FormatError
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
            forecast = bool(FORECAST.search(details))
            merge(rows, (m, forecast), number(raw))
    if not rows:
        raise FormatError
    return rows


CHARTS = """() => (window.Highcharts?.charts || []).filter(c=>c && c.renderTo.offsetWidth)
.flatMap(c=>c.series.filter(s=>s.visible && !s.options.isInternal).map(s=>({
 name:s.name, title:c.title?.textStr, unit:[s.yAxis?.axisTitle?.textStr,s.tooltipOptions?.valueSuffix,c.title?.textStr,
 c.renderTo.textContent].join(' '),
 points:s.points.map(p=>{
 let tooltip = '';
 if (p.y != null && c.tooltip?.options?.enabled !== false && c.tooltip?.refresh) {
   c.tooltip.refresh([p]);
   tooltip = c.tooltip.label?.element?.textContent || c.tooltip.label?.text?.textStr || '';
 }
 return {
 label:String(p.category ?? p.name),
 value:p.y, extra:[tooltip,p.name,p.options.description,p.dataLabel?.element?.textContent,
 s.xAxis?.ticks[p.x]?.label?.element?.textContent,p.graphic?.element?.getAttribute('aria-label'),
 JSON.stringify(p.options.custom),p.options.isForecast?'Prognose':''].join(' ')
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
    switches = frame.get_by_label(re.compile("kumul|witterung", re.IGNORECASE))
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
        years = [(v, int(t), s) for v, t, s in options if re.fullmatch(r"20\d\d", t)]
        if years:
            choices.append((select, years))
    if not choices:
        if history:
            raise FormatError
        return parse(await frame.evaluate(CHARTS))
    if len(choices) != 1:
        raise FormatError
    select, years = choices[0]
    rows = {}
    for v, y, active in sorted(years, key=lambda x: x[2], reverse=True):
        if not active:
            if not history and y < max(t[1] for t in years) - 1:
                continue
            before = await frame.evaluate(CHARTS)
            await select.select_option(v, force=True)
            await settle(frame)
            if (
                await select.input_value() != v
                or await frame.evaluate(CHARTS) == before
            ):
                raise FormatError
        batch = parse(await frame.evaluate(CHARTS), y)
        if not any(m.startswith(str(y)) for m, _ in batch):
            raise FormatError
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
                return await read_chart(frame, mode == "history")
        await asyncio.sleep(0.25)
    raise FormatError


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
