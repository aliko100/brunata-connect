"""Exercise the shipped card at small and wide sizes without a live installation."""

import argparse
import asyncio
import os
from pathlib import Path
from unittest.mock import patch

from playwright.async_api import async_playwright, expect
from test_card_ui import FIXTURE, MODULE, TYPE
from visual_qa import (
    AXE,
    BILLING_CASES,
    MEASURE,
    NOW,
    SIZES,
    assert_billing,
    fixture,
    report_results,
    screenshot,
    zoom_checks,
)


def sample(case):
    service = fixture(case, NOW)
    try:
        with patch("app.server.now", return_value=NOW):
            payload = service.payload() or {}
            report = service.dashboard(payload)
        payload["monthly_kwh"] = report.pop("monthly_kwh")
        return {"entity_id": "sensor.umbenannt", "data": payload, **report}
    finally:
        service.db.conn.close()


CARD_MEASURE = MEASURE.replace(
    "document.querySelectorAll", "card.shadowRoot.querySelectorAll"
).replace("createTreeWalker(document.body", "createTreeWalker(card.shadowRoot")

HTML = """<!doctype html><html lang="de"><head>
<title>BRUNATA Connect</title>
<style>
  body {margin:8px; background:#f6f7fa}
  @media (prefers-color-scheme:dark) {body {background:#0e161c}}
</style></head><body></body></html>"""


async def capture(page, case, name, args, zoom=100):
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.set_default_timeout(6000)
    await page.route(
        "**/*", lambda route: route.fulfill(content_type="text/html", body=HTML)
    )
    await page.goto("http://127.0.0.1/")
    await page.add_script_tag(path=MODULE, type="module")
    await page.wait_for_function("() => !!customElements.get('brunata-connect-card')")
    await page.evaluate(FIXTURE, sample(case))
    card = page.locator(TYPE)
    await page.evaluate(
        "card.hass = {...hass, themes:{darkMode:matchMedia('(prefers-color-scheme:dark)').matches}}"
    )
    await assert_billing(card, case)
    if case == "labels":
        await page.evaluate(
            "card.setConfig({title:'Heizenergieverbrauch der Dachgeschosswohnung im Hinterhaus'})"
        )
    elif case == "compact":
        await page.evaluate("card.setConfig({show_chart:false,show_costs:false})")
        await expect(card.locator("#chart")).to_be_hidden()
        assert "€" not in await card.locator("ha-card").inner_text()
    elif case == "denied":
        await page.evaluate(
            "card.hass={...hass,states:{},callWS:async()=>{throw {code:'unauthorized'}}}"
        )
        await expect(card.locator("#notice")).to_contain_text("Leserecht")
    elif case == "offline":
        await page.evaluate("card.hass={...hass,connected:false}")
        await expect(card.locator("#notice")).to_contain_text("Verbindung")
    elif case == "loading":
        await page.evaluate(
            "card.hass={...hass,user:{id:'next'},callWS:()=>new Promise(()=>{})}"
        )
        await expect(card.locator("#notice")).to_contain_text("geladen")
    elif case == "comparison":
        await card.locator("#comparisonyear").select_option("2022")
    elif case == "text":
        await page.add_style_tag(content="html {font-size:200%}")
    elif case == "table":
        await card.locator("summary").click()
    elif case == "keyboard":
        await card.locator("#bars button").first.focus()
        await page.keyboard.press("ArrowRight")
        await expect(card.get_by_role("tooltip")).to_contain_text("Februar")
    elif case == "touch":
        await card.locator("#bars button").nth(11).tap()
        await expect(card.get_by_role("tooltip")).to_contain_text("Prognose")
        await page.wait_for_timeout(250)
    elif case == "theme":
        await page.add_style_tag(
            content="body {--ha-card-background:#202020;--primary-text-color:white;--ha-font-family-body:Arial}"
        )
        await expect(card.locator("ha-card")).to_have_css(
            "background-color", "rgb(32, 32, 32)"
        )
    elif case.startswith("forced"):
        await page.emulate_media(
            forced_colors="active", color_scheme=name.split("-")[-1]
        )
        await card.locator("#chartyear").focus()
    await page.evaluate("document.fonts.ready")
    path = args.output / f"{name}.png"
    if case.startswith("forced"):
        await page.set_viewport_size(
            {
                "width": 390,
                "height": await page.evaluate("document.documentElement.scrollHeight"),
            }
        )
        await page.screenshot(path=path)
        await page.emulate_media(
            forced_colors="active", color_scheme=name.split("-")[-1]
        )
    else:
        await screenshot(page, path, zoom)
    if case == "touch":
        await expect(card.get_by_role("tooltip")).to_contain_text("Dezember")
    result = await page.evaluate(CARD_MEASURE)
    if args.axe:
        await page.evaluate(args.axe)
        result["axe"] = await page.evaluate(AXE)
    result["errors"] = errors
    await page.close()
    return result


async def run(args):
    args.output.mkdir(parents=True, exist_ok=True)
    results = {}
    binary = os.getenv("CHROMIUM") if args.engine == "chromium" else None
    async with async_playwright() as pw:
        browser = await getattr(pw, args.engine).launch(executable_path=binary)
        cases = [("dashboard", w, mode) for w in SIZES for mode in ("light", "dark")]
        cases += [
            ("long-tariff", 320, "dark"),
            ("long", 390, "light"),
            ("labels", 320, "light"),
            ("full", 1440, "light"),
            ("zero", 390, "dark"),
            ("zero-prior", 430, "light"),
            ("missing", 320, "dark"),
            ("comparison", 390, "light"),
            ("one-year", 360, "dark"),
            ("setup", 320, "light"),
            ("auth", 390, "dark"),
            ("busy", 430, "light"),
            ("empty", 360, "dark"),
            ("login-error", 390, "light"),
            ("sync-error", 320, "light"),
            ("offline", 390, "light"),
            ("loading", 390, "light"),
            ("denied", 320, "dark"),
            ("compact", 360, "light"),
            ("no-tariff", 390, "dark"),
            ("text", 320, "light"),
            ("text", 390, "dark"),
            ("table", 320, "dark"),
            ("touch", 320, "light"),
            ("keyboard", 1024, "light"),
            ("theme", 768, "dark"),
        ]
        cases += BILLING_CASES
        if args.engine == "chromium":
            cases += [("forced-prior", 390, mode) for mode in ("light", "dark")]
        for case, width, mode in cases:
            name = f"{case}-{width}-{mode}"
            page = await browser.new_page(
                viewport={"width": width, "height": SIZES[width]},
                has_touch=width <= 768,
                locale="de-DE",
                color_scheme=mode,
                reduced_motion="reduce" if width == 320 else "no-preference",
            )
            results[name] = await capture(page, case, name, args)
            print(name, flush=True)
        await browser.close()
        await zoom_checks(pw, binary, args, results, capture)
    report_results(args, results)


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
