'use strict'
const test = require('node:test')
const assert = require('node:assert/strict')
const { dashboard } = require('./dashboard-helpers.cjs')

const station = {station_name:'Test-Ort', station_id:'00123', status:'pending', updated_at:null, monthly_degree_days:{}}
const recorded = {...station, status:'ok', updated_at:'2026-04-04T10:00:00Z'}

test('Station lookup is explicit and local filtering does not preselect or send a search', async t => {
  const { el, edit, take, document } = dashboard(t)
  await take().reply({weather:null})
  assert.ok(el('chooseStation'))
  el('chooseStation').click()
  assert.equal(document.activeElement, el('loadStations'))
  assert.match(el('weatherPrivacy').textContent, /Region/)
  el('loadStations').click()
  await take({}, 'weather/stations').reply({stations:[{id:'00123',name:'Test-Ort'},{id:'02345',name:'Andere'}]})
  edit('stationFilter','Test')
  assert.equal(el('station').options.length, 2)
  assert.equal(el('station').value, '')
  edit('station','00123')
  el('saveStation').click()
  await take({action:'weather',station_id:'00123'}).reply({weather:station})
  assert.match(el('stationStatus').textContent, /Test-Ort/)
  el('disableWeather').click()
  await take({action:'weather',station_id:null}).reply({weather:null})
  assert.doesNotMatch(el('stationStatus').textContent, /Test-Ort/)
})

test('Weather follows chart years and updates despite unchanged meter data', async t => {
  const { el, edit, take, text, poll } = dashboard(t)
  const weather = {...recorded, status:'partial', monthly_degree_days:{'2025-01':400,'2026-01':600}}
  await take().reply({weather})
  assert.ok(el('weatherTotal'))
  assert.match(text('weatherTotal'), /8,333 kWh/)
  assert.match(text('weatherMonths'), /Januar/)
  assert.match(text('weatherMissing'), /Februar/)
  assert.match(text('weatherTrend'), /weniger/)
  el('weatherDetails').open = true
  edit('chartyear','2025')
  assert.match(text('weatherTotal'), /15 kWh/)
  assert.match(text('weatherTrend'), /mehr/)
  poll()
  await take().reply({weather:{...weather,monthly_degree_days:{'2025-01':99,'2026-01':600}}})
  assert.equal(text('weatherTotal'), '')
  assert.match(text('weatherMild'), /Januar/)
  assert.ok(el('weatherDetails').open)
  assert.equal(text('month'), '0 kWh')
})

test('A station service outage keeps the previous station and exposes a retry', async t => {
  const { el, take } = dashboard(t)
  await take().reply({weather:{...station,status:'unavailable'}})
  assert.ok(el('loadStations'))
  el('loadStations').click()
  await take({}, 'weather/stations').reply('',503)
  assert.match(el('weatherForm').textContent,/erneut/)
  assert.ok(!el('loadStations').disabled)
  el('refreshWeather').click()
  await take({action:'weather_refresh'}).reply({weather:station})
  assert.match(el('stationStatus').textContent,/00123/)
})

test('Station choice stays fixed during save and focus returns to a visible action', async t => {
  const { el, edit, take, document } = dashboard(t)
  await take().reply({weather:null})
  el('chooseStation').click()
  el('loadStations').click()
  await take({}, 'weather/stations').reply({stations:[{id:'00123',name:'Test-Ort'}]})
  edit('station','00123')
  el('saveStation').click()
  const pending = take({action:'weather',station_id:'00123'})
  const locked = el('station').disabled && el('stationFilter').disabled
  await pending.reply({weather:station})
  assert.ok(locked)
  assert.equal(document.activeElement, el('loadStations'))
})

test('Weather details mark a zero basis and clear old results after disabling', async t => {
  const ui = dashboard(t)
  const { el, text, take, poll } = ui
  const weather = {...recorded, monthly_degree_days:{'2025-01':400,'2026-01':600}}
  await take().reply({weather, data:{...ui.state.data, monthly_kwh:{'2025-01':0,'2026-01':600}}})
  assert.match(text('weatherTrend'), /0 kWh/)
  assert.match(text('weatherTrend'), /400 kWh/)
  assert.match(text('weatherSource'), /DWD/)
  poll()
  await take().reply({weather:null})
  assert.equal(text('weatherTotal'),'')
  assert.equal(text('weatherRows'),'')
})

test('A delayed station response never redirects password input to the local filter', async t => {
  const { el, take, document } = dashboard(t)
  await take().reply({weather:null})
  el('chooseStation').click()
  el('loadStations').click()
  const pending = take({}, 'weather/stations')
  const access = el('portal').closest('details')
  if (access) access.open = true
  el('password').focus()
  await pending.reply({stations:[{id:'00123', name:'Test-Ort'}]})
  assert.equal(document.activeElement, el('password'))
  assert.equal(el('stationPicker').hidden, false)
})

test('The station trigger retains keyboard focus during lookup then moves to filtering', async t => {
  const { el, take, document } = dashboard(t)
  await take().reply({weather:null})
  el('chooseStation').click()
  el('loadStations').click()
  const pending = take({}, 'weather/stations')
  const focusable = !el('loadStations').disabled
  el('loadStations').click()
  await pending.reply({stations:[{id:'00123', name:'Test-Ort'}]})
  assert.ok(focusable)
  assert.equal(document.activeElement, el('stationFilter'))
})

test('The station privacy notice covers both home address and regional inference', async t => {
  const { el, take } = dashboard(t)
  await take().reply()
  const notice = el('weatherPrivacy').parentElement.textContent
  assert.match(notice, /Wohnadresse/)
  assert.match(notice, /Region/)
})

test('Weather names one-sided readings separately from mild and eligible months', async t => {
  const ui = dashboard(t)
  const { text, take } = ui
  const weather = {...recorded, monthly_degree_days:{
    '2025-01':400,'2026-01':600,'2025-02':300,'2026-02':99
  }}
  await take().reply({weather, data:{...ui.state.data,monthly_kwh:{
    ...ui.state.data.monthly_kwh,'2025-03':10
  }}})
  assert.match(text('weatherMonths'), /1 vergleichbarer Monat · Januar/)
  assert.match(text('weatherMild'), /Februar/)
  assert.match(text('weatherDetails'), /Messwert.*fehlt.*März/)
})

for (const {data, label, trend} of require('./dashboard-helpers.cjs').comparisons) {
  test('App header, chart and trend agree for ' + label, async t => {
    const { take, text, document } = dashboard(t)
    await take().reply({data})
    assert.equal(text('change'), label)
    assert.equal(document.querySelector('.chart-totals strong').textContent, label)
    assert.ok(text('measuredTrend').includes(trend ?? 'Gleicher Verbrauch'), text('measuredTrend'))
  })
}

test('App uses the exact two-month percentage only for the matching comparison period', async t => {
  const { take, text, document, edit } = dashboard(t)
  await take().reply({data:require('./dashboard-helpers.cjs').twoMonths})
  const summary = () => document.querySelector('.chart-totals strong').textContent
  assert.equal(text('change'), '+1.896,88 %')
  assert.equal(summary(), text('change'))
  assert.match(text('measuredTrend'), /1\.896,88 % mehr/)
  edit('chartyear', '2025')
  assert.equal(summary(), '-94,99 %')
  assert.match(text('measuredTrend'), /94,99 % weniger/)
})

test('Trend matches the two-decimal chart percentage without rounding tiny changes to zero', async t => {
  const ui = dashboard(t)
  const { text, poll, take } = ui
  await take().reply({data:{...ui.state.data,monthly_kwh:{'2025-01':100,'2026-01':89.541}}})
  assert.match(text('measuredTrend'), /10,46 % weniger/)
  poll()
  await take().reply({data:{...ui.state.data,monthly_kwh:{'2025-01':100,'2026-01':100.001}}})
  assert.match(text('measuredTrend'), /unter 0,01 % mehr/)
})

test('Zero comparison shows measured and weather-adjusted differences without percentages', async t => {
  const ui = dashboard(t)
  const { text, poll, take } = ui
  const weather = {...recorded, monthly_degree_days:{'2025-01':100,'2026-01':200}}
  const data = {...ui.state.data, monthly_kwh:{'2025-01':0,'2026-01':125}}
  await take().reply({weather, data})
  assert.match(text('measuredTrend'), /Differenz \+125 kWh/)
  assert.match(text('weatherTrend'), /Differenz \+62,5 kWh/)
  poll()
  await take().reply({data:{...data,monthly_kwh:{'2025-01':0,'2026-01':0}}})
  for (const id of ['measuredTrend','weatherTrend']) {
    assert.match(text(id), /Differenz 0 kWh/)
    assert.match(text(id), /Keine Prozentangabe/)
    assert.doesNotMatch(text(id), /%|\+0 kWh/)
  }
})

test('Station IDs lead long options, the selection also shows the full name outside the menu', async t => {
  const {el,edit,take,text} = dashboard(t)
  await take().reply({weather:null})
  el('chooseStation').click()
  el('loadStations').click()
  const name = 'Teststation am Landschaftsschutzgebiet'
  await take({}, 'weather/stations').reply({stations:[
    {id:'00123', name:name + ' Nord'}, {id:'00124', name:name + ' Süd'}
  ]})
  assert.match(el('station').options[1].textContent, /^00123/)
  assert.match(el('station').options[2].textContent, /^00124/)
  edit('station','00124')
  assert.ok(text('stationName').includes(name + ' Süd'))
  assert.match(text('stationName'), /00124/)
})
