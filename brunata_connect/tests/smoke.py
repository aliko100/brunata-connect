"""Run inside the built image as the app user, without network access."""

import asyncio
import os

from aiohttp.test_utils import TestServer
from playwright.async_api import async_playwright

from app.server import create


async def main():
    async with TestServer(create(":memory:", "127.0.0.1", False)) as server:
        async with async_playwright() as pw:
            browser = await pw.chromium.launch(executable_path=os.environ["CHROMIUM"])
            page = await browser.new_page()
            await page.goto(str(server.make_url("/")))
            await page.wait_for_selector("#enabled:checked", timeout=10000)
            print(await page.title(), browser.version)
            await browser.close()


asyncio.run(main())
