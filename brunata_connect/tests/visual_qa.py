"""Capture the real Ingress UI locally. No portal, account or HA needed."""

import argparse
import asyncio
import base64
import json
import math
import os
import struct
import sys
from contextlib import ExitStack, asynccontextmanager
from datetime import UTC, datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from aiohttp.test_utils import TestServer
from playwright.async_api import async_playwright, expect

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.model import DEFAULT  # noqa: E402
from app.server import Connect, create  # noqa: E402

SIZES = {
    320: 640,
    360: 800,
    390: 844,
    430: 932,
    768: 1024,
    1024: 768,
    1440: 900,
    1920: 1080,
}
NOW = datetime(2026, 12, 17, 7, 0, tzinfo=UTC)
CURRENT = [681.4, 548.2, 397.1, 172.5, 65, 21.2, 0, 0, 51.7, 210.4, 406.7]
PRIOR = [795.5, 618.2, 424.9, 190.5, 84.8, 13.3, 0, 0, 44.9, 224.1, 497.5, 676.2]


BILLING_CASES = [
    ("payment-gap", 320, "dark"),
    ("payment-zero", 360, "light"),
    ("payment-due", 390, "dark"),
    ("payment-even", 430, "light"),
    ("price-gap", 390, "light"),
    ("payment-gap", 1024, "light"),
    ("price-gap", 1440, "dark"),
]


async def assert_billing(root, case):
    """Apply the same business expectations in Ingress and the shipped card."""
    paid = root.locator("#paidAmount")
    balance = root.locator("#balance")
    gaps = root.locator("#billingGaps")
    if case == "dashboard":
        await expect(paid).to_have_text("Gezahlt 445,50 €")
        await expect(balance).to_have_text("Guthaben ca. 3,85 €")
    elif case == "payment-due":
        await expect(paid).to_have_text("Gezahlt 385,00 €")
        await expect(balance).to_have_text("Nachzahlung ca. 56,65 €")
    elif case == "payment-zero":
        await expect(paid).to_have_text("Gezahlt 0,00 €")
        await expect(balance).to_have_text("Nachzahlung ca. 441,65 €")
    elif case == "payment-gap":
        await expect(paid).to_be_empty()
        await expect(balance).to_be_empty()
        await expect(gaps).to_contain_text("Abschläg")
    elif case == "price-gap":
        await expect(paid).to_have_text("Gezahlt 445,50 €")
        await expect(balance).to_be_empty()
        await expect(gaps).to_contain_text("Tarif fehlt")
    elif case == "payment-even":
        await expect(balance).to_have_text("Ausgeglichen")


def fixture(case, clock):
    service = Connect(":memory:")
    if case in {"setup", "text-setup"}:
        return service
    db = service.db
    if case == "partial":
        db.put(device_token="fixture", settings=dict(DEFAULT, enabled=False))
        return service
    db.put(
        login={"email": "demo@example.org", "password": "fixture-only"},
        since=clock.timestamp(),
    )
    if case in {"import", "interrupted", "login-error"}:
        db.put(setup_pending=True, blocked=case == "login-error")
        service.busy = case == "import"
        return service
    if case == "empty":
        return service
    rows = {(f"2025-{m:02}", False): v for m, v in enumerate(PRIOR, 1)}
    if case == "full":
        rows.update({(f"2024-{m:02}", False): v * 1.15 for m, v in enumerate(PRIOR, 1)})
    else:
        rows.update({(f"2026-{m:02}", False): v for m, v in enumerate(CURRENT, 1)})
        rows["2026-12", True] = 590
    if case == "comparison":
        rows.update({("2022-01", False): 800, ("2022-02", False): 500, ("2022-07", False): 0})
    if case == "one-year":
        rows = {k: v for k, v in rows.items() if k[0].startswith("2026")}
    if case == "missing":
        del rows["2026-04", False], rows["2026-11", False]
    if case == "forced-prior":
        del rows["2025-03", False], rows["2025-07", False], rows["2026-04", False]
        rows["2025-03", True] = 424.9
        rows["2025-07", True] = 0
    if case.startswith("long"):
        rows.update({(f"2026-{m:02}", False): 9999999.999 for m in range(1, 12)})
    if case == "zero-prior":
        rows.update({(f"2025-{m:02}", False): 0 for m in range(1, 13)})
    if case == "zero":
        rows["2026-11", False] = 0
    db.save(rows, clock.replace(day=16).isoformat(), "history")
    if case != "no-tariff":
        db.put(tariff={"price_ct": "12.7", "base_eur": "6.90"})
    if case in {"dashboard", "settings", "payment-entry", "text-settings", "text-enlarged",
                "text", "compact", "comparison", "forced", "price-gap"} or case.startswith("payment-"):
        changes = {
            "2026-03": {"price_ct": "13.79", "base_eur": "6.90"},
            "2026-09": {"price_ct": "16.92", "base_eur": "8.90"},
        }
        value = {"payment-due": "35", "payment-zero": "0"}.get(case, "40.50")
        # A December payment must not affect the January–November balance.
        payments = {f"2026-{i:02}": value for i in range(1, 13)}
        if case == "payment-gap":
            del payments["2026-02"], payments["2026-10"]
        elif case == "price-gap":
            db.put(tariff=None)
        elif case == "payment-even":
            payments["2026-01"] = "36.65"
        db.put(tariff_changes=changes, payments=payments)
    if case == "long-tariff":
        db.put(tariff={"price_ct": "999999.9999", "base_eur": "999999.99"})
    if "sensors" in case and case != "sensors-connected":
        db.put(setup_pending=True)
    if case == "changes":
        db.save({("2026-03", False): 357, ("2026-11", False): 0}, clock.isoformat(), "manual")
    if case == "auth":
        service.message = "Anmeldung fehlgeschlagen. Zugangsdaten im Portal prüfen."
        db.put(blocked=True, sync_error=service.message)
    if case == "sync-error":
        service.message = "Technischer Abruffehler. Portal und Netzwerk prüfen."
        db.put(sync_error=service.message)
    if case == "busy":
        service.message, service.busy = "Portal wird gelesen …", True
    if case == "zone":
        # Valid in the server tzdata, missing from some browser Intl builds.
        db.put(settings=dict(DEFAULT, zone="Factory"))
        db.error(clock.isoformat(), "Früherer Abruf fehlgeschlagen.")
    if case == "repair":
        db.put(calendar_version=0)
        service.message = "Monatskorrektur ausstehend. Bitte Verlauf importieren."
    return service


@asynccontextmanager
async def local_app(case):
    # Use the real store, status payload, HTTP routes, CSP, markup and scripts.
    clock = NOW.replace(month=1) if case == "full" else NOW
    service = fixture(case, clock)
    with (
        ExitStack() as overrides,
        patch("app.server.now", return_value=clock),
        patch("app.server.Connect", return_value=service),
        patch("app.portal.fetch", side_effect=RuntimeError("Offline test")),
    ):
        if "sensors-" in case:
            status = case.split("sensors-")[1].split("-")[0]
            overrides.enter_context(patch.object(Connect, "device_state", return_value=status))
        async with TestServer(create(":memory:", "127.0.0.1", False)) as server:
            yield str(server.make_url("/")), service.db


# Boxes can overlap even when scrollWidth is equal to innerWidth. Check the
# visible text fragments as well, excluding intentionally off-screen text.
MEASURE = r"""() => {
  const clipped = [], small = [], overlap = [], splitNumbers = [], words = [];
  const canvas = document.createElement('canvas').getContext('2d');
  const visible = e => e.getBoundingClientRect().width > 1 &&
    e.getBoundingClientRect().height > 1 && e.checkVisibility({visibilityProperty:true});
  for (const e of document.querySelectorAll('button, a, input, select, summary, label, h1, h2, h3, dt, dd, th, td, p')) {
    if (!visible(e) || e.type === 'checkbox') continue;
    const r = e.getBoundingClientRect(), key = e.id || e.textContent.trim().slice(0, 26);
    if (r.x < -1 || r.right > innerWidth + 1 ||
        (e.clientWidth > 1 && e.scrollWidth > e.clientWidth + 2 && !e.matches('input,select')))
      clipped.push(key);
    if (e.matches('select')) {
      const style = getComputedStyle(e);
      canvas.font = style.fontWeight + ' ' + style.fontSize + ' ' + style.fontFamily;
      const space = e.clientWidth - parseFloat(style.paddingLeft) - parseFloat(style.paddingRight) - 16;
      if (canvas.measureText(e.selectedOptions[0].text).width > space + 2) clipped.push(key);
    }
    const min = e.closest('#bars') ? 24 : 44;
    if (e.matches('button,a,select,summary,input') && (r.height < min - .5 || r.width < min - .5))
      small.push([key, Math.round(r.width), Math.round(r.height)]);
  }
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  const range = document.createRange();
  for (let node; (node = walker.nextNode());) {
    const e = node.parentElement, text = node.textContent.trim();
    if (!text || !visible(e) || e.closest('svg,option,script,[hidden],[aria-hidden=true]')) continue;
    for (const match of node.textContent.matchAll(/\d+(?:[.,]\d+)*/g)) {
      range.setStart(node, match.index);
      range.setEnd(node, match.index + match[0].length);
      const lines = [...range.getClientRects()].map(r => r.top);
      if (Math.max(...lines) - Math.min(...lines) > 2) splitNumbers.push(match[0]);
    }
    range.selectNodeContents(node);
    for (const r of range.getClientRects()) {
      if (r.width < 2 || r.height < 2) continue;
      if (r.left < -1 || r.right > innerWidth + 1) clipped.push(text.slice(0,26));
      for (const [other, box] of words) {
        if (Math.min(r.right, box.right) - Math.max(r.left, box.left) > 2 &&
            Math.min(r.bottom, box.bottom) - Math.max(r.top, box.top) > 3)
          overlap.push([other, text.slice(0,26)]);
      }
      words.push([text.slice(0,26), r]);
    }
  }
  return {width: innerWidth, height: document.documentElement.scrollHeight,
          overflow: document.documentElement.scrollWidth - innerWidth,
          clipped, overlap, small, splitNumbers};
}"""

AXE = """async () => {
    const tags = ['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa'];
    const results = await axe.run(document, {runOnly:{type:'tag',values:tags}});
    return results.violations.map(v => ({id:v.id, nodes:v.nodes.map(n => n.target)}));
}"""


async def screenshot(page, path, zoom):
    if zoom == 100:
        await page.screenshot(path=path, full_page=True, animations="disabled")
        return
    # Playwright's full_page clip uses CSS pixels. Chrome's capture uses
    # physical coordinates and would crop a zoomed page on the right and below.
    client = await page.context.new_cdp_session(page)
    try:
        metrics = await client.send("Page.getLayoutMetrics")
        bounds = metrics["contentSize"]
        assert abs(metrics["cssVisualViewport"]["zoom"] * 100 - zoom) < 0.1
        # CDP captures live transitions, including the active navigation underline.
        await page.locator("body").evaluate("""async body => {
            const transitions = body.getAnimations({subtree: true})
                .filter(a => a instanceof CSSTransition && Number.isFinite(a.effect.getComputedTiming().endTime))
            await Promise.all(transitions.map(a => a.finished))
        }""")
        image = await client.send(
            "Page.captureScreenshot",
            {
                "format": "png",
                "fromSurface": True,
                "captureBeyondViewport": True,
                "clip": {**bounds, "scale": 1},
            },
        )
        data = base64.b64decode(image["data"])
        width, height = struct.unpack(">II", data[16:24])
        assert width == 1280 and height == bounds["height"], (width, height, bounds)
        path.write_bytes(data)
    finally:
        await client.detach()


async def next_poll(page):
    async with page.expect_response("**/api") as response:
        await page.clock.fast_forward(31000)
    await (await response.value).finished()
    await page.clock.run_for(100)


async def capture(page, case, name, args, zoom=100):
    errors = []
    page.on("pageerror", lambda exc: errors.append(str(exc)))
    page.set_default_timeout(5000)
    async with local_app(case) as (url, db):
        gate = asyncio.Event()
        if case.startswith("text-"):
            client = await page.context.new_cdp_session(page)
            await client.send("Page.setFontSizes", {"fontSizes": {"standard": 32}})
        if case in {"focus", "shared-tariff", "shared-error"}:
            await page.clock.install()
        if case == "offline":
            await page.route(
                "**/api", lambda route: route.abort("internetdisconnected")
            )
        if case == "loading":

            async def delay(route):
                await gate.wait()
                await route.continue_()

            await page.route("**/api", delay)
        await page.goto(url, wait_until="domcontentloaded")
        if case == "offline":
            await expect(page.locator("#retry")).to_be_visible()
        elif case == "loading":
            await expect(page.locator("#message")).to_contain_text("geladen")
            await expect(page.locator("#settingsNav")).to_be_disabled()
        elif case == "sensors-connected":
            await expect(page.locator("#month")).to_have_text("406,7 kWh")
            await expect(page.locator("#finishSetup")).to_be_hidden()
            await page.locator("#openDevice").click()
            await expect(page.locator("#integrations")).to_be_focused()
            await expect(page.locator("#cardHint")).to_contain_text("Nach Karte")
        elif "sensors" in case:
            await expect(page.locator("#finishSetup")).to_be_visible()
            await expect(page.locator("#integrations")).to_be_hidden()
            await expect(page.locator("#discover")).to_be_visible(
                visible=case in {"sensors-idle", "sensors-error"}
            )
            if case.endswith("-help"):
                await page.locator("#deviceHelp summary").click()
                await expect(page.locator("#integrations")).to_be_visible()
                await expect(page.locator("#installLinks a").first).to_be_visible()
        elif case in {"import", "interrupted"}:
            await expect(page.locator("#importStatus")).to_be_visible()
            await expect(page.locator("#retryImport")).to_be_visible(visible=case == "interrupted")
        elif case in {"setup", "partial", "login-error", "text-setup"}:
            if case == "text-setup":
                # The login becomes interactive only after the first API response.
                await expect(page.locator("#email")).to_be_visible()
                await page.keyboard.press("Tab")
                await expect(page.locator("#email")).to_be_focused()
            await expect(page.locator("#email")).to_be_in_viewport()
            if case == "partial":
                await expect(page.locator("#reset")).to_be_visible()
                await expect(page.locator("#discover")).to_be_hidden()
                await expect(page.locator("#enabled")).not_to_be_checked()
            else:
                await expect(page.locator("#reset")).to_be_hidden()
        elif case in {"empty", "repair"}:
            await expect(page.locator("#history")).to_be_visible()
        else:
            await expect(page.locator("#bars button")).to_have_count(12)
        await assert_billing(page, case)
        if case == "payment-entry":
            await page.click("#openPayments")
            await expect(page.locator("#paymentHeading")).to_be_focused()
            await expect(page.locator("#payment07")).to_have_value("40,50")
            await page.fill("#payment07", "0")
        elif case in {"settings", "invalid", "text-settings", "schedule-error"}:
            await page.get_by_text("Einstellungen", exact=True).first.click()
            await expect(page.locator("#tariff")).to_be_visible()
            if case == "invalid":
                await page.fill("#price_ct", "-1")
                await page.click("#tariff [type=submit]")
                await expect(page.locator("#tariff .error")).to_contain_text(
                    "Arbeitspreis"
                )
                await expect(page.locator("#price_ct")).to_be_focused()
            elif case == "schedule-error":
                await page.fill("#regular", "21")
                await page.fill("#check", "12")
                await page.click("#schedule button")
                await expect(page.locator("#check")).to_have_attribute(
                    "aria-invalid", "true"
                )
        elif case in {"shared-tariff", "shared-error"}:
            # A second device updated the shared prices while this form
            # was being edited. The report follows the server, not the draft.
            await page.click("#setPrice")
            await page.fill("#price_ct", "13,")
            db.put(tariff={"price_ct": "15", "base_eur": "3"})
            await next_poll(page)
            await expect(page.locator("#price_ct")).to_be_focused()
            await page.click("#tariff [type=submit]")
            await expect(page.locator("#priceError")).to_contain_text("Arbeitspreis")
            if case == "shared-tariff":
                await page.fill("#price_ct", "13,5")
                await expect(page.locator("#priceError")).to_be_empty()
                await next_poll(page)
            expected_price = "13," if case == "shared-error" else "13,5"
            await expect(page.locator("#price_ct")).to_be_focused()
            await expect(page.locator("#price_ct")).to_have_value(expected_price)
            await expect(page.locator("#base_eur")).to_have_value("6,90")
            await expect(page.locator("#cost")).to_have_text("416,13 €")
            await expect(page.locator("#tariff [role=status]")).to_contain_text(
                "geändert"
            )
        elif case == "zone":
            await expect(page.locator("#retry")).to_be_hidden()
            await expect(page.locator("#zone")).to_have_value("Factory")
            await expect(page.locator("#last")).to_contain_text("07:00")
            await expect(page.locator("#next")).to_contain_text("06:00")
            supported = await page.evaluate("""() => {
                try { new Intl.DateTimeFormat('de-DE', {timeZone:'Factory'}); return true }
                catch { return false }
            }""")
            if not supported:
                for selector in ("#last", "#next", "#errors"):
                    await expect(page.locator(selector)).to_contain_text("UTC")
        elif case == "comparison":
            await page.select_option("#comparisonyear", "2022")
            await expect(page.locator(".chart-comparison")).to_contain_text("Jan–Feb, Jul")
            # Keep each contiguous period legible when the coverage line wraps.
            assert await page.locator(".chart-comparison").evaluate("""report => {
                const walker = document.createTreeWalker(report, NodeFilter.SHOW_TEXT)
                for (let node; (node = walker.nextNode());) {
                    const start = node.textContent.indexOf('Jan–Feb')
                    if (start < 0) continue
                    const range = document.createRange()
                    range.setStart(node, start)
                    range.setEnd(node, start + 7)
                    return range.getClientRects().length === 1
                }
                return false
            }"""), "Zeitraum über mehrere Zeilen verteilt"
            await expect(page.locator("#total")).to_have_text("2.554,2 kWh")
            await page.locator("#chart summary").click()
            await expect(page.locator("#chart thead th").last).to_have_text("2022")
        elif case == "one-year":
            await expect(page.locator("#comparisonyear")).to_be_hidden()
            await expect(page.locator("#bars .prior")).to_have_count(0)
        elif case == "historic":
            await page.select_option("#chartyear", "2025")
            await expect(page.locator("#forecast")).to_be_hidden()
        elif case == "price-focus":
            await page.locator("#manual").focus()
            await page.keyboard.press("Tab")
            await expect(page.locator("#setPrice")).to_be_focused()
        elif case.startswith("forced"):
            await page.emulate_media(forced_colors="active")
            await page.wait_for_function(
                "() => matchMedia('(forced-colors: active)').matches"
            )
            if case == "forced-prior":
                await expect(page.locator(".column.prior.forecast")).to_have_count(2)
                await expect(page.locator(".column.prior.forecast.zero")).to_have_count(
                    1
                )
                await page.locator("#bars button").nth(2).tap()
                await expect(page.get_by_role("tooltip")).to_contain_text("Prognose")
        elif case == "focus":
            # A status poll must not shift content or move keyboard focus.
            await page.locator("#comparisonyear").focus()
            # macOS WebKit skips buttons during standard Tab navigation.
            include_buttons = sys.platform == "darwin" and args.engine == "webkit"
            await page.keyboard.press("Alt+Tab" if include_buttons else "Tab")
            await expect(page.locator("#bars button:focus")).to_have_count(1)
            await page.keyboard.press("Home")
            await expect(page.locator("#bars button").first).to_be_focused()
            await page.keyboard.press("ArrowRight")
            button = page.locator("#bars button").nth(1)
            await expect(button).to_be_focused()
            await expect(page.get_by_role("tooltip")).to_contain_text("Februar")
            boxes = page.locator("#month, #change, #cost, #chart, #history")
            rects = "els => els.map(el => el.getBoundingClientRect().toJSON())"
            before = await boxes.evaluate_all(rects)
            await next_poll(page)
            await expect(button).to_be_focused()
            await expect(page.get_by_role("tooltip")).to_contain_text("Februar")
            assert before == await boxes.evaluate_all(rects), "Unexpected layout shift"
        elif case.endswith("tooltip"):
            buttons = page.locator("#bars button")
            target = buttons.first if case == "long-tooltip" else buttons.last
            # Use the configured input. Playwright WebKit can deliver touches
            # while reporting maxTouchPoints=0. Hover would end on scroll.
            if page.viewport_size["width"] <= 768:
                await target.tap()
            else:
                await target.hover()
            await expect(page.get_by_role("tooltip")).to_contain_text(
                "9.999.999,999" if case == "long-tooltip" else "Prognose"
            )
        elif case.endswith("table"):
            await page.locator("#chart summary").click()
            await expect(page.locator("#chart tbody tr")).to_have_count(12)
        elif case == "full":
            await expect(page.locator("#period")).to_have_text("Dezember 2025")
            await expect(page.locator("#missing")).to_be_empty()
            await expect(page.locator("#forecast")).to_be_empty()
        elif case == "zero-prior":
            await expect(page.locator("#change")).to_have_text("–")
        elif case == "labels":
            await page.locator("#manual").evaluate(
                "e => e.textContent = 'Verbrauchsdaten erneut synchronisieren'"
            )
        elif case == "dashboard":
            await expect(page.locator("#month")).to_have_text("406,7 kWh")
            await expect(page.locator("#total")).to_have_text("2.554,2 kWh")
            await expect(page.locator("#cost")).to_have_text("441,65 €")
        await page.evaluate("document.fonts.ready")
        await page.evaluate("window.scrollTo(0,0)")
        # Allow Chromium's transient tap feedback to clear before capturing.
        if case.endswith(("tooltip", "table")) or case == "forced-prior":
            await page.wait_for_timeout(250)
        path = args.output / f"{name}.png"
        if case.startswith("forced"):
            # Capturing a larger region can reset forced-colors emulation.
            await page.set_viewport_size(
                {
                    "width": 390,
                    "height": await page.evaluate(
                        "document.documentElement.scrollHeight"
                    ),
                }
            )
            await page.emulate_media(forced_colors="active")
            await page.evaluate(
                "new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))"
            )
            await page.screenshot(path=path)
        else:
            await screenshot(page, path, zoom)
        if case.endswith("tooltip"):
            expected_month = "Januar" if case == "long-tooltip" else "Dezember"
            captured = await page.locator("[role=tooltip] strong").inner_text()
            assert captured == expected_month, (name, captured, expected_month)
        result = await page.evaluate(MEASURE)
        if case.startswith("text-"):
            await expect(page.locator("html")).to_have_css("font-size", "32px")
        if case == "price-focus":
            result["focusOverlap"] = await page.locator("#setPrice").evaluate("""button => {
                const cost = document.querySelector('#cost').getBoundingClientRect()
                const style = getComputedStyle(button)
                const top = button.getBoundingClientRect().top
                return top - parseFloat(style.outlineOffset) - parseFloat(style.outlineWidth) < cost.bottom
            }""")
        if case.startswith("forced"):
            actual = db.months(False)
            forecasts = db.months(True)
            expected = {
                f"{month} {'actual' if month in actual else 'forecast'}"
                for month, value in (forecasts | actual).items()
                if value > 0 and int(month[:4]) in (NOW.year, NOW.year - 1)
            }
            visible = await page.evaluate(
                """year => {
                const ground = getComputedStyle(document.querySelector('#chart')).backgroundColor
                const buttons = [...document.querySelectorAll('#bars button')]
                return [...document.querySelectorAll('#bars .column:not(.zero,.missing,.open)')].filter(e => {
                    const box = e.getBoundingClientRect()
                    if (box.height <= 1 || !box.width ||
                        !e.checkVisibility({opacityProperty:true, visibilityProperty:true})) return false
                    const s = getComputedStyle(e)
                    const blank = s.backgroundColor === ground ||
                        (s.backgroundColor.startsWith('rgba(') && s.backgroundColor.endsWith(', 0)'))
                    return !blank || s.backgroundImage !== 'none' || s.boxShadow !== 'none' ||
                        s.borderLeftStyle !== 'none' || s.outlineStyle !== 'none'
                }).map(e => {
                    const y = e.matches('.prior') ? year - 1 : year
                    const month = buttons.indexOf(e.closest('button')) + 1
                    return y + '-' + String(month).padStart(2, '0') + ' ' +
                        (e.matches('.forecast') ? 'forecast' : 'actual')
                })
            }""",
                NOW.year,
            )
            result["hiddenSeries"] = sorted(expected - set(visible))
            result["unexpectedSeries"] = sorted(set(visible) - expected)
        if args.axe:
            await page.evaluate(args.axe)
            result["axe"] = await page.evaluate(AXE)
        result["errors"] = errors
        if case == "loading":
            gate.set()
            await expect(page.locator("#month")).to_have_text("406,7 kWh")
        await page.close()
        return result


async def run(args):
    args.output.mkdir(parents=True, exist_ok=True)
    results = {}
    binary = os.getenv("CHROMIUM") if args.engine == "chromium" else None
    async with async_playwright() as pw:
        engine = getattr(pw, args.engine)
        browser = await engine.launch(executable_path=binary)
        print(engine.name, browser.version, flush=True)
        scenarios = [
            ("dashboard", w, mode) for w in SIZES for mode in ("light", "dark")
        ]
        scenarios += [
            (case, w, mode) for case in ("setup", "sensors-ready")
            for w in SIZES for mode in ("light", "dark")
        ]
        scenarios += [
            ("import", 390, "light"),
            ("interrupted", 320, "dark"),
            ("login-error", 360, "light"),
            ("sensors-connecting", 390, "light"),
            ("sensors-idle", 320, "dark"),
            ("sensors-ready-help", 320, "light"),
            ("sensors-error", 360, "light"),
            ("sensors-connected", 430, "dark"),
            ("changes", 390, "light"),
            ("partial", 320, "dark"),
            ("partial", 1024, "light"),
            ("empty", 390, "light"),
            ("full", 1440, "light"),
            ("missing", 360, "dark"),
            ("missing", 1024, "light"),
            ("long", 320, "light"),
            ("long", 721, "dark"),
            ("long", 1440, "light"),
            ("long-tariff", 320, "dark"),
            ("long-tariff", 600, "light"),
            ("long-tariff", 768, "dark"),
            ("long-tariff", 1440, "light"),
            ("long-table", 320, "dark"),
            ("long-tooltip", 320, "light"),
            ("labels", 320, "dark"),
            ("zero", 390, "light"),
            ("zero-prior", 390, "dark"),
            ("auth", 360, "light"),
            ("busy", 430, "dark"),
            ("sync-error", 390, "dark"),
            ("offline", 390, "light"),
            ("loading", 390, "light"),
            ("repair", 390, "dark"),
            ("zone", 320, "light"),
            ("zone", 1440, "dark"),
            ("settings", 320, "dark"),
            ("settings", 1024, "light"),
            ("invalid", 320, "light"),
            ("schedule-error", 390, "dark"),
            ("shared-error", 320, "light"),
            ("shared-error", 1440, "dark"),
            ("shared-tariff", 320, "light"),
            ("shared-tariff", 1440, "dark"),
            ("comparison", 320, "dark"),
            ("comparison", 390, "light"),
            ("comparison", 1440, "light"),
            ("one-year", 390, "light"),
            ("historic", 390, "light"),
            ("historic", 1440, "dark"),
            ("focus", 390, "light"),
            ("focus", 1440, "dark"),
            ("no-tariff", 768, "light"),
            ("tooltip", 320, "light"),
            ("tooltip", 1440, "dark"),
            ("table", 360, "dark"),
            ("table", 1024, "light"),
        ]
        scenarios += BILLING_CASES
        scenarios += [("payment-entry", w, mode) for w in SIZES for mode in ("light", "dark")]
        if args.engine == "chromium":
            scenarios += [
                ("text-enlarged", 320, "light"),
                ("text-enlarged", 390, "dark"),
                ("text-enlarged", 430, "light"),
                ("text-settings", 320, "dark"),
                ("text-setup", 320, "light"),
                ("text-sensors-ready-help", 320, "dark"),
                ("price-focus", 390, "light"),
                ("price-focus", 1440, "dark"),
                ("forced", 390, "light"),
                ("forced", 390, "dark"),
                ("forced-prior", 390, "light"),
                ("forced-prior", 390, "dark"),
            ]
        for case, width, mode in scenarios:
            name = f"{case}-{width}-{mode}"
            page = await browser.new_page(
                viewport={"width": width, "height": SIZES.get(width, 900)},
                locale="de-DE",
                color_scheme=mode,
                has_touch=width <= 768,
                reduced_motion="reduce" if width == 320 else "no-preference",
            )
            results[name] = await capture(page, case, name, args)
            print(name, flush=True)
        await browser.close()

        await zoom_checks(pw, binary, args, results, capture)
    report_results(args, results)


async def zoom_checks(pw, binary, args, results, capture_case):
    # Real Chrome page zoom. Check CSS pixels independently of the profile
    # preference, which a future Chromium version might no longer consume.
    zoom_levels = (125, 150, 200, 400) if args.engine == "chromium" else ()
    for zoom in zoom_levels:
        with TemporaryDirectory() as path:
            profile = Path(path) / "Default"
            profile.mkdir()
            level = math.log(zoom / 100) / math.log(1.2)
            prefs = {"partition": {"default_zoom_level": {"x": level}}}
            (profile / "Preferences").write_text(json.dumps(prefs))
            context = await pw.chromium.launch_persistent_context(
                path,
                no_viewport=True,
                executable_path=binary,
                channel=None if binary else "chromium",
                args=["--window-size=1280,950"],
                locale="de-DE",
            )
            name = f"zoom-{zoom}"
            results[name] = await capture_case(
                context.pages[0], "dashboard", name, args, zoom
            )
            assert abs(results[name]["width"] - 128000 / zoom) <= 1, results[name]
            await context.close()
            print(name, flush=True)


def report_results(args, results):
    report = args.output / "layout.json"
    report.write_text(json.dumps(results, indent=2, ensure_ascii=False))
    issues = {
        name: {k: v for k, v in result.items() if v and k not in {"width", "height"}}
        for name, result in results.items()
    }
    problems = {n: v for n, v in issues.items() if v}
    if problems:
        raise SystemExit(json.dumps(problems, ensure_ascii=False, indent=2))
    print(f"{len(results)} captures verified. Review PNGs and {report} manually.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--engine", choices=("chromium", "webkit"), default="chromium")
    parser.add_argument(
        "--axe", type=Path, help="Local copy of axe.min.js for additional checks"
    )
    options = parser.parse_args()
    if options.axe:
        options.axe = options.axe.read_text()
    asyncio.run(run(options))
