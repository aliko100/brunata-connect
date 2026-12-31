"""Run inside the built image as the app user, without network access."""

import asyncio
import os

from aiohttp.test_utils import TestServer
from playwright.async_api import async_playwright, expect

from app.server import create


async def main():
    async with TestServer(create(":memory:", "127.0.0.1", False)) as server:
        async with async_playwright() as pw:
            browser = await pw.chromium.launch(executable_path=os.environ["CHROMIUM"])
            page = await browser.new_page()
            await page.goto(str(server.make_url("/")))
            await page.wait_for_selector("#email:visible", timeout=10000)
            assert await page.is_visible("#email")
            assert not await page.is_visible("#bars")
            assert not await page.is_visible("#schedule")
            assert not await page.locator("#output, #pair, #code").count()
            await page.emulate_media(color_scheme="dark")
            await expect(page.locator("html")).to_have_css("color-scheme", "dark")
            assert await page.evaluate("typeof window.renderConsumptionChart") == "function"
            print(await page.title(), browser.version)
            await browser.close()


asyncio.run(main())
