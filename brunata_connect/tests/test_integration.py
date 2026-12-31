import asyncio
import os
import socket
import unittest
from unittest.mock import patch

from aiohttp.test_utils import AioHTTPTestCase
from amqtt.broker import Broker as LocalBroker
from playwright.async_api import async_playwright

from app import broker, portal
from app.server import create


class Browser(AioHTTPTestCase):
    async def get_application(self):
        return create(":memory:", "127.0.0.1", False)

    async def test_ui(self):
        async with async_playwright() as pw:
            b = await pw.chromium.launch(executable_path=os.getenv("CHROMIUM"))
            page = await b.new_page()
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            await page.goto(str(self.client.make_url("/")))
            await page.wait_for_selector("#enabled:checked")
            await page.fill("#email", "demo@example.org")
            await page.fill("#password", "fake")
            await page.click("#save")
            await page.wait_for_selector("#history:visible")
            await page.click("#settingsNav")
            await page.wait_for_selector("#delete:visible")
            await page.uncheck("#enabled")
            await page.click("#schedule button")
            await page.get_by_text("Zeitplan gespeichert.").wait_for()
            with patch(
                "app.portal.fetch",
                return_value={("2025-01", False): 123, ("2025-02", False): 0},
            ):
                await page.click("#overviewNav")
                await page.click("#history")
                await page.locator("#total", has_text="123 kWh").wait_for(timeout=6000)
                self.assertEqual(await page.inner_text("#month"), "0 kWh")
            for w, mode in [(360, "dark"), (1200, "light")]:
                await page.set_viewport_size({"width": w, "height": 850})
                await page.emulate_media(color_scheme=mode)
                self.assertTrue(
                    await page.evaluate("document.body.scrollWidth<=innerWidth")
                )
                if os.getenv("BR_PREVIEW"):
                    await page.screenshot(
                        path=f"/private/tmp/br-{w}.png", full_page=True
                    )
            self.assertEqual(await page.locator("#bars button").count(), 12)
            self.assertFalse(errors)
            page = await b.new_page()
            await page.set_content("""<select onchange="window.Highcharts.charts[0].series[0].points[0].y=1">
                <option>2025</option><option>2024</option></select>
                <div id="chart">kWh</div><script>
                window.Highcharts={charts:[{renderTo:document.getElementById('chart'),
                series:[{visible:true,name:'Heizung', options:{},points:[
                {category:'Januar', y:4,options:{}},{category:'Februar',y:5,options:{custom:{label:'*'}}}]}]}]}
                </script>""")
            rows = await portal.read_chart(page.main_frame, True)
            self.assertEqual(rows[("2024-01", False)], 1)
            self.assertEqual(rows[("2025-02", True)], 5)
            if source := os.environ.get("HIGHCHARTS_JS"):
                page = await b.new_page()
                await page.set_content('<div id="chart"></div>')
                await page.add_script_tag(path=source)
                await page.evaluate("""() => {
                  Highcharts.chart('chart',{chart:{type:'column'},title:{text:'Heizung'},
                    yAxis:{title:{text:'kWh'}},xAxis:{categories:['Jan','Feb','März','Apr']},
                    tooltip:{formatter(){return this.y+' kWh'+(this.x==='Apr'?'*':'')}},
                    series:[{name:'2026',data:[0,null,7.5,9]}]})
                }""")
                chart = await portal.read_chart(page.main_frame, False)
                self.assertEqual(
                    chart,
                    {
                        ("2026-01", False): 0,
                        ("2026-03", False): 7.5,
                        ("2026-04", True): 9,
                    },
                )
            await b.close()


class Wire(unittest.IsolatedAsyncioTestCase):
    async def test_retained(self):
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        local = LocalBroker(
            {
                "listeners": {"default": {"type": "tcp", "bind": f"127.0.0.1:{port}"}},
                "plugins": {
                    "amqtt.plugins.authentication.AnonymousAuthPlugin": {
                        "allow_anonymous": True
                    }
                },
            }
        )
        await local.start()
        self.addAsyncCleanup(local.shutdown)
        cfg = {
            "host": "127.0.0.1",
            "port": port,
            "username": "demo",
            "password": "test",
        }
        client = broker.Broker()
        self.addAsyncCleanup(asyncio.to_thread, client.close)
        await asyncio.to_thread(client.connect, cfg)
        payload = {"last_month_period": "2026-01", "last_month": 5}
        await asyncio.to_thread(client.publish, payload)
        second = broker.Broker()
        self.addAsyncCleanup(asyncio.to_thread, second.close)
        await asyncio.to_thread(second.connect, cfg)
        self.assertEqual(second.latest, "2026-01")
        self.assertEqual(
            second.seen, {k for k, _ in broker.discovery()} | {broker.STATE}
        )
        with self.assertRaises(ValueError):
            second.publish({"last_month_period": "2025-12"})
