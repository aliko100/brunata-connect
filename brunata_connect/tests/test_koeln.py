import os
import unittest
from unittest.mock import AsyncMock

from playwright.async_api import async_playwright

from app import portal

OPTIONS = """
<select id="StartHp">
<option selected value="01.01.2026">01.01.2026 - 31.12.2026</option>
<option value="01.01.2025">01.01.2025 - 31.12.2025</option>
<option value="01.01.2024">01.01.2024 - 31.12.2024</option>
</select>
<select id="Nutzergruppe"><option value="dummy">Verschiedene Zähler - kWh</option></select>
"""


def fragment(year):
    return """<script type="text/plain" data-chart-id="demo">
    {title:{text:'Monatsvergleich Heizung'},subtitle:{text:'01.01.YEAR - 31.12.YEAR'},
    yAxis:{title:{text:'Verbrauch in kWh'}},tooltip:{formatter: uvi.TooltipFormatter},
    "series":[{"name":"Vorheriger Abrechnungszeitraum","data":[]},
    {"name":"Ausgewählter Abrechnungszeitraum","data":[
    {"x":1767225600000,"y":0,"isHochrechnung":false},
    {"x":1796083200000,"y":7.5,"isHochrechnung":true}]}]}
    </script>""".replace("YEAR", str(year))


class Monthly(unittest.IsolatedAsyncioTestCase):
    async def test_http(self):
        def response(body):
            result = AsyncMock()
            result.status = 200
            result.text.return_value = body
            return result

        request = AsyncMock()
        request.get.side_effect = [response(OPTIONS)] + [
            response(fragment(y)) for y in (2026, 2025, 2024)
        ]
        rows = await portal.http_months(request, True)
        self.assertEqual(len(rows), 6)
        self.assertEqual(rows["2025-01", False], 0)
        self.assertEqual(rows["2026-12", True], 7.5)
        self.assertNotIn(("2026-12", False), rows)
        for call in request.get.await_args_list[1:]:
            self.assertEqual(call.kwargs["params"]["cumulated"], "false")
            self.assertEqual(call.kwargs["params"]["relative"], "false")
            self.assertEqual(call.kwargs["params"]["witterungsbereinigt"], "false")
            self.assertEqual(call.kwargs["max_redirects"], 0)

    def test_strict_period(self):
        self.assertIsNone(portal.period("01.07.2024 - 30.06.2025"))
        doc = portal.MonthlyPage()
        doc.feed(fragment(2026))
        with self.assertRaises(portal.FormatError):
            portal.decode_chart(doc, 2025)

    async def test_rendered_koeln(self):
        async with async_playwright() as pw:
            b = await pw.chromium.launch(executable_path=os.getenv("CHROMIUM"))
            page = await b.new_page()
            await page.set_content(
                OPTIONS
                + """<div id="chart">Verbrauch in kWh</div>
            <script>
            const draw=()=>{
                const year=+document.querySelector('#StartHp').value.slice(-4);
                const series=(name,pts)=>({visible:true,options:{},name,points:pts,
                    xAxis:{options:{type:'datetime'}}});
                const point=(m,y,flag=false)=>({x:Date.UTC(year,m,1),y,options:{isHochrechnung:flag}});
                window.Highcharts={dateFormat:(f,x)=>new Date(x).getUTCMonth()+1,charts:[{
                    renderTo:document.querySelector('#chart'), subtitle:{textStr:'Ausgewählter Abrechnungszeitraum: 01.01.'+year+' - 31.12.'+year},
                    series:[series('Vorheriger Abrechnungszeitraum',[point(2,999)]),
                    series('Ausgewählter Abrechnungszeitraum',year===2024?[point(11,10)]:[point(2,0),point(11,5,year===2026)])]
                }]};
            };
            draw();document.querySelector('#StartHp').onchange=()=>setTimeout(draw,650);
            </script>"""
            )
            rows = await portal.read_chart(page.main_frame, True)
            self.assertEqual(
                rows,
                {
                    ("2024-12", False): 10,
                    ("2025-03", False): 0,
                    ("2025-12", False): 5,
                    ("2026-03", False): 0,
                    ("2026-12", True): 5,
                },
            )
            if source := os.environ.get("HIGHCHARTS_JS"):
                page = await b.new_page()
                await page.set_content(OPTIONS + '<div id="real"></div>')
                await page.add_script_tag(path=source)
                await page.evaluate("""() => {
                  const draw=()=>{
                    const y=Number(document.querySelector('#StartHp').value.slice(-4));
                    Highcharts.chart('real',{title:{text:'Monatsvergleich Heizung'},
                      subtitle:{text:'Ausgewählter Abrechnungszeitraum: 01.01.'+y+' - 31.12.'+y},
                      yAxis:{title:{text:'Verbrauch in kWh'}},xAxis:{type:'datetime'},
                      tooltip:{shared:true},series:[
                       {name:'Vorheriger Abrechnungszeitraum',data:[{x:Date.UTC(y,2,1),y:88}]},
                       {name:'Ausgewählter Abrechnungszeitraum',data:[
                        {x:Date.UTC(y,2,1),y:0,isHochrechnung:false},
                        {x:Date.UTC(y,11,1),y:12,isHochrechnung:y===2026}]}]})
                  }; draw();document.querySelector('#StartHp').onchange=draw
                }""")
                chart = await portal.read_chart(page.main_frame, True)
                self.assertEqual(chart["2026-03", False], 0)
                self.assertEqual(chart["2026-12", True], 12)
                self.assertEqual(chart["2025-12", False], 12)
            await b.close()
