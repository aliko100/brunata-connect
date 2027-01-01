"""Start the shipped app on loopback with an empty database and no background jobs."""

import asyncio
from datetime import datetime, timedelta
from html.parser import HTMLParser
from zoneinfo import ZoneInfo

from aiohttp.test_utils import TestClient, TestServer

from app.server import create


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.assets = []
        self.ids = set()

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        if "id" in attributes:
            self.ids.add(attributes["id"])
        if tag == "link":
            self.assets.append(attributes["href"])
        if "src" in attributes:
            self.assets.append(attributes["src"])


async def read(client, path, *types):
    async with client.get(path, allow_redirects=False) as response:
        assert response.status == 200, (path, response.status)
        assert response.content_type in types, (path, response.content_type)
        headers = response.headers
        assert headers["Cache-Control"] == "no-store"
        assert headers["X-Content-Type-Options"] == "nosniff"
        assert headers["Referrer-Policy"] == "no-referrer"
        policy = headers["Content-Security-Policy"]
        directives = {item.strip() for item in policy.split(";")}
        assert {
            "default-src 'self'",
            "base-uri 'none'",
            "form-action 'none'",
            "object-src 'none'",
        } == directives
        if response.content_type == "application/json":
            return await response.json()
        return await response.text()


async def check_page(client, prefix):
    html = await read(client, prefix, "text/html")
    assert "<title>BRUNATA Connect</title>" in html
    page = Page()
    page.feed(html)
    page.close()
    assert {"email", "password", "save"} <= page.ids
    assert page.ids.isdisjoint({"output", "pair", "code"})
    # Reject absolute paths, external resources and missing chart dependencies
    # before requesting anything. The chart script must run before app.js.
    assert page.assets == [
        "style.css", "chart.css", "chart.js", "extras.js", "analysis.js", "weather.js", "app.js"
    ], page.assets
    javascript = ("text/javascript", "application/javascript")
    for asset in page.assets:
        types = ("text/css",) if asset.endswith(".css") else javascript
        body = await read(client, prefix + asset, *types)
        assert body.strip(), asset


async def main():
    if not __debug__:
        raise RuntimeError("Run the smoke test with assertions enabled.")
    app = create(":memory:", "127.0.0.1", background=False)
    async with TestClient(TestServer(app, host="127.0.0.1")) as client:
        assert await read(client, "/health", "text/plain") == "ok"
        await check_page(client, "/")
        status = await read(client, "/api", "application/json")
        assert status["setup"] == "login" and not status["email"]
        assert status["data"] is None and status["last"] is None
        assert not status["busy"] and not status["device_connected"]
        assert status["csrf"] and "password" not in status and "device_token" not in status
        assert status["settings"]["zone"] == "Europe/Berlin"
        zone = ZoneInfo(status["settings"]["zone"])
        assert datetime(2026, 1, 1, tzinfo=zone).utcoffset() == timedelta(hours=1)
        assert datetime(2026, 7, 1, tzinfo=zone).utcoffset() == timedelta(hours=2)
    print("BRUNATA Connect start, assets, status and time zone OK")


if __name__ == "__main__":
    asyncio.run(main())
