const assert = require('node:assert/strict')
const test = require('node:test')
const { readFileSync } = require('node:fs')
const { join } = require('node:path')
const { setImmediate: settle } = require('node:timers/promises')
const { JSDOM } = require('jsdom')

const tag = 'brunata-connect-card'
const source = readFileSync(join(__dirname, '../custom_components/brunata_connect/www/', tag + '.js'), 'utf8')
const sensor = 'sensor.umbenannt'
const sample = {
  entity_id: sensor, target: '2026-02', sync_state: 'ok',
  data: {
    last_month_period: '2026-02', last_month: 0, year_to_date: 125,
    change_percent: 25, forecast_year: 650, sync_at: '2026-03-16T08:00:00+01:00',
    monthly_kwh: { '2023-02': 44, '2025-01': 95, '2025-02': 5, '2026-01': 125, '2026-02': 0 }
  },
  forecast_kwh: { '2026-03': 20 },
  cost_month_eur: '4.25', cost_ytd_eur: '24.13'
}

async function mount(t, result = sample) {
  const { window } = new JSDOM('', { runScripts: 'outside-only' })
  t.after(() => window.close())
  window.eval(source)
  const card = window.document.createElement(tag)
  const calls = []
  const hass = {
    user: { id: 'alice' }, connection: {}, connected: true, themes: { darkMode: false },
    states: { [sensor]: { state: '0' } },
    callWS: async message => {
      calls.push(message.type)
      return result
    }
  }
  card.setConfig({})
  card.hass = hass
  window.document.body.append(card)
  await settle()
  const get = id => card.shadowRoot.getElementById(id)
  const text = id => get(id).textContent.replaceAll('\u00a0', ' ')
  const update = async next => {
    result = next
    card.hass = { ...hass, states: { [sensor]: { state: '0' } } }
    await settle()
  }
  return { window, card, hass, calls, get, text, update }
}

function assertCleared({ get, text }) {
  assert.equal(get('report').hidden, true)
  assert.equal(get('chart').childElementCount, 0)
  for (const id of ['period', 'year', 'month', 'total', 'monthCost', 'totalCost',
    'forecast', 'change', 'missing', 'paidAmount', 'balance', 'billingGaps']) {
    assert.equal(text(id), '', id)
  }
}

test('shipped module registers once and provides visual editor options', async t => {
  const { window, card, get, text } = await mount(t)
  window.eval(source)
  assert.equal(window.customCards.filter(item => item.type === tag).length, 1)
  assert.equal(window.renderConsumptionChart, undefined)
  const form = card.constructor.getConfigForm()
  assert.deepEqual(Array.from(form.schema, field => field.name), ['title', 'show_chart', 'show_costs', 'chart_view', 'show_forecast', 'show_tips'])
  assert.equal(form.computeLabel(form.schema[2]), 'Kosten und Abschläge anzeigen')
  assert.deepEqual({ ...card.constructor.getStubConfig() }, {
    show_chart: true, show_costs: true, chart_view: 'months', show_forecast: true, show_tips: false
  })
  assert.deepEqual(Array.from(form.schema[3].selector.select.options, item => item.label), ['Monate', 'Summe', 'Wetter'])
  assert.deepEqual(form.schema.slice(3).map(form.computeLabel).join('|'),
    'Startansicht im Vergleich|Prognosen anzeigen|Einsparhinweis anzeigen')
  card.setConfig({ title: '<em>Heizung</em>', show_chart: false, show_costs: false })
  assert.equal(text('title'), '<em>Heizung</em>')
  assert.equal(get('title').childElementCount, 0)
  assert.equal(get('chart').hidden, true)
  assert.equal(text('monthCost') + text('totalCost'), '')
})

test('semantic period labels distinguish zero, monthly and yearly cost, forecast and sync', async t => {
  const { card, get, text } = await mount(t)
  const groups = card.shadowRoot.querySelectorAll('dl > div')
  assert.equal(groups.length, 2)
  for (const group of groups) {
    assert.deepEqual(Array.from(group.children, n => n.localName), ['dt', 'dd'])
  }
  assert.equal(text('period'), 'Februar 2026')
  assert.equal(text('month'), '0 kWh')
  assert.equal(text('monthCost'), 'ca. 4,25 €')
  assert.match(text('year'), /^Jan\.–Feb\.? 2026$/)
  assert.equal(text('total'), '125 kWh')
  assert.equal(text('totalCost'), 'ca. 24,13 €')
  assert.match(text('change'), /^\+25 % gegenüber .* 2025$/)
  assert.equal(text('forecast'), 'Jahresprognose 2026 · 650 kWh')
  assert.match(text('sync'), /^Abruf /)
  assert.equal(get('notice').getAttribute('role'), 'status')
})

test('missing target month keeps last measured period and no invented total', async t => {
  const { text } = await mount(t, {
    ...sample, target: '2026-03', cost_ytd_eur: null,
    data: { ...sample.data, year_to_date: null, change_percent: null, forecast_year: null }
  })
  assert.equal(text('period'), 'Februar 2026')
  assert.equal(text('month'), '0 kWh')
  assert.equal(text('missing'), 'Für März 2026 fehlt der Messwert.')
  assert.equal(text('total'), 'Monatswerte fehlen')
  assert.equal(text('totalCost') + text('change') + text('forecast'), '')
})

test('unrelated HA updates keep year, keyboard focus and forecast without a new request', async t => {
  const { window, card, hass, calls, get } = await mount(t)
  const base = get('comparisonyear')
  base.value = '2023'
  base.dispatchEvent(new window.Event('change'))
  const buttons = get('bars').querySelectorAll('button')
  buttons[1].focus()
  buttons[1].dispatchEvent(new window.KeyboardEvent('keydown', { key: 'ArrowRight', bubbles: true }))
  for (let i = 0; i < 100; i++) {
    card.hass = { ...hass, states: { ...hass.states }, themes: { darkMode: true } }
  }
  assert.equal(card.dataset.scheme, 'dark')
  assert.deepEqual(calls, ['brunata_connect/dashboard'])
  assert.equal(get('comparisonyear').value, '2023')
  assert.ok(card.shadowRoot.activeElement === buttons[2])
  assert.match(get('chart').querySelector('[role=tooltip]').textContent, /März2026 · 20 kWh \(Prognose\)/)
})

test('empty repair clears private values and chart, a later update restores both', async t => {
  const c = await mount(t, { ...sample, billing: { paid_eur: '20', balance_eur: '4.13' } })
  assert.match(c.text('paidAmount'), /20,00/)
  await c.update({ ...sample, data: { monthly_kwh: {} }, sync_state: 'repair' })
  assertCleared(c)
  assert.match(c.text('notice'), /Importiere/)
  await c.update(sample)
  assert.equal(c.get('bars').querySelectorAll('button').length, 12)
  assert.equal(c.text('totalCost'), 'ca. 24,13 €')
})

test('removing a hovered card detaches the document Escape handler', async t => {
  const c = await mount(t)
  const tip = c.get('chart').querySelector('[role=tooltip]')
  c.get('bars').dispatchEvent(new c.window.PointerEvent('pointerenter', { pointerType: 'mouse' }))
  c.card.remove()
  c.window.document.body.dispatchEvent(new c.window.KeyboardEvent('keydown', { key: 'Escape' }))
  assert.equal(tip.hidden, false)
  assertCleared(c)
})

test('sensor disappearance clears values immediately even if the server still returns data', async t => {
  const c = await mount(t)
  c.card.hass = { ...c.hass, states: {} }
  assertCleared(c)
  await settle()
  assert.match(c.text('notice'), /Leserecht/)
  assertCleared(c)
  assert.equal(c.get('retry').hidden, false)
})

test('disconnect clears sensitive data and reconnect reloads the card', async t => {
  const c = await mount(t)
  c.card.hass = { ...c.hass, connected: false }
  assertCleared(c)
  assert.equal(c.text('sync'), '')
  assert.match(c.text('notice'), /Keine Verbindung/)
  c.card.hass = c.hass
  await settle()
  assert.equal(c.text('month'), '0 kWh')
  assert.equal(c.calls.length, 2)
})

test('a late successful response cannot replace a different user’s authorization error', async t => {
  const c = await mount(t)
  const pending = Promise.withResolvers()
  c.card.hass = { ...c.hass, connection: {}, callWS: () => pending.promise }
  assertCleared(c)
  c.card.hass = { ...c.hass, user: { id: 'bob' }, callWS: async () => { throw { code: 'unauthorized' } } }
  await settle()
  assert.match(c.text('notice'), /Leserecht/)
  pending.resolve(sample)
  await settle()
  assertCleared(c)
  assert.match(c.text('notice'), /Leserecht/)
})

test('retry recovers after temporary failure and suppresses duplicate pending requests', async t => {
  const c = await mount(t)
  const pending = Promise.withResolvers()
  let calls = 0
  c.card.hass = { ...c.hass, connection: {}, callWS: async () => {
    if (++calls === 1) throw { code: 'unavailable' }
    return pending.promise
  } }
  await settle()
  assertCleared(c)
  assert.match(c.text('notice'), /nicht erreichbar/)
  c.get('retry').click()
  assert.equal(c.get('retry').disabled, true)
  c.get('retry').click()
  pending.resolve(sample)
  await settle()
  assert.equal(calls, 2)
  assert.equal(c.get('retry').hidden, true)
  assert.equal(c.text('total'), '125 kWh')
})

test('setup, login, busy and sync errors distinguish missing and cached readings', async t => {
  const c = await mount(t, { ...sample, data: {}, sync_state: 'setup' })
  assertCleared(c)
  assert.match(c.text('notice'), /einrichten/)
  for (const [sync_state, message, error] of [
    ['login', /Anmeldung fehlgeschlagen/, true],
    ['busy', /synchronisiert/, false],
    ['error', /Abruf fehlgeschlagen/, true],
    ['ok', /^$/, false]
  ]) {
    await c.update({ ...sample, sync_state })
    assert.match(c.text('notice'), message)
    assert.equal(c.get('notice').hasAttribute('data-error'), error)
    assert.equal(c.text('period'), 'Februar 2026')
  }
})

test('billing distinguishes debt, credit, zero balance and gaps, respects cost visibility', async t => {
  const c = await mount(t)
  assert.equal(c.get('billingSummary').hidden, true)
  for (const [paid_eur, balance_eur, expected] of [
    ['20.00', '4.13', 'Nachzahlung ca. 4,13 €'],
    ['25.00', '-0.87', 'Guthaben ca. 0,87 €'],
    ['24.13', '0.00', 'Ausgeglichen']
  ]) {
    await c.update({ ...sample, billing: { paid_eur, balance_eur } })
    assert.equal(c.get('billingSummary').hidden, false)
    assert.match(c.text('billingPeriod'), /Jan\.–Feb\.? 2026/)
    assert.equal(c.text('paidAmount'), 'Gezahlt ' + paid_eur.replace('.', ',') + ' €')
    assert.equal(c.text('balance'), expected)
  }
  await c.update({ ...sample, billing: {
    paid_eur: null, balance_eur: null, payment_gaps: 1, price_gaps: 2, reading_gaps: 1
  } })
  assert.equal(c.text('paidAmount') + c.text('balance'), '')
  assert.equal(c.text('billingGaps'), '1 Abschlag fehlt · Tarif fehlt für 2 Monate · 1 Messwert fehlt')
  c.card.setConfig({ show_costs: false })
  assert.equal(c.get('billingSummary').hidden, true)
  assert.equal(c.text('billingGaps') + c.text('monthCost') + c.text('totalCost'), '')
  assert.equal(c.text('total'), '125 kWh')
})

const weather = {
  source: 'DWD CDC', method: 'VDI 3807 20/15', updated_at: '2026-03-16T08:00:00Z', status: 'partial',
  monthly_degree_days: { '2025-01': 100, '2026-01': 200, '2025-02': 99, '2026-02': 120 }
}

function choose(c, id, value) {
  const field = c.get(id)
  field.value = value
  field.dispatchEvent(new c.window.Event('change', { bubbles: true }))
}

for (const {data, label, trend} of require('./dashboard-helpers.cjs').comparisons) {
  test('Card header, chart and sum agree for ' + label, async t => {
    const c = await mount(t, {...sample, data})
    assert.equal(c.text('change'), label + ' gegenüber Januar 2025')
    assert.equal(c.get('chart').querySelector('.chart-totals strong').textContent, label)
    choose(c, 'view', 'comparison')
    assert.ok(c.text('analysis').includes(trend ?? 'genauso viel'), c.text('analysis'))
  })
}

test('Card keeps the decimal year comparison consistent with the two-month chart and sum', async t => {
  const c = await mount(t, {...sample, data:require('./dashboard-helpers.cjs').twoMonths})
  assert.match(c.text('change'), /^\+1\.896,88 % gegenüber/)
  assert.equal(c.get('chart').querySelector('.chart-totals strong').textContent, '+1.896,88 %')
  choose(c, 'view', 'comparison')
  assert.match(c.text('analysis'), /1\.896,88 % mehr/)
})

test('changing views preserves years and selected month, excludes forecasts, and handles a zero basis', async t => {
  const c = await mount(t)
  c.card.setConfig({ chart_view: 'unknown', show_forecast: false })
  assert.equal(c.get('view').value, 'months')
  assert.equal(c.text('forecast'), '')
  assert.doesNotMatch(c.text('chart'), /Prognose|20 kWh/)
  const button = c.get('bars').querySelectorAll('button')[4]
  button.click()
  choose(c, 'view', 'comparison')
  assert.match(c.text('analysis'), /125 kWh.*100 kWh.*25 % mehr/)
  choose(c, 'comparisonyear', '2023')
  assert.match(c.text('analysis'), /Feb.*0 kWh.*44 kWh.*100 % weniger/)
  choose(c, 'view', 'months')
  assert.equal(c.get('comparisonyear').value, '2023')
  assert.equal(button.classList.contains('selected'), true)
  choose(c, 'view', 'comparison')
  choose(c, 'chartyear', '2023')
  assert.match(c.text('analysis'), /0 kWh.*Prozent/)
  assert.doesNotMatch(c.text('analysis'), /Infinity|NaN|%/)
  c.card.setConfig({ show_chart: false })
  assert.equal(c.get('chart').hidden, true)
})

test('weather compares the same eligible months and keeps controls, measurement and costs stable', async t => {
  const c = await mount(t, { ...sample, weather })
  c.card.setConfig({ chart_view: 'weather' })
  assert.equal(c.get('view').value, 'weather')
  assert.match(c.text('analysis'), /Jan.*125 kWh.*62,5 kWh.*95 kWh.*34,21 % weniger/)
  assert.match(c.text('method'), /DWD CDC.*VDI 3807.*100/s)
  assert.match(c.text('method'), /16.03.2026/)
  assert.equal(c.text('totalCost'), 'ca. 24,13 €')
  assert.equal(c.text('month'), '0 kWh')
  const details = c.get('method')
  details.open = true
  c.get('view').focus()
  await c.update({ ...sample, weather })
  assert.ok(details.open && details.isConnected)
  assert.equal(c.card.shadowRoot.activeElement, c.get('view'))
  c.card.hass = { ...c.hass, states: {} }
  assertCleared(c)
  assert.equal(c.get('analysis'), null)
})

test('weather statuses never substitute unadjusted readings or imply a missing month is zero', async t => {
  const c = await mount(t)
  c.card.setConfig({ chart_view: 'weather' })
  assert.match(c.text('analysis'), /aktivieren/)
  for (const [status, message] of [
    ['pending', /abgerufen/], ['unavailable', /nicht verfügbar/], ['ok', /keine gemeinsamen Monate/i]
  ]) {
    await c.update({ ...sample, weather: { ...weather, status, monthly_degree_days: {} } })
    assert.match(c.text('analysis'), message)
    assert.doesNotMatch(c.text('analysis'), /kWh|%/)
  }
  await c.update({ ...sample, data: { ...sample.data, monthly_kwh: { '2026-01': 125 } } })
  assert.match(c.text('analysis'), /zwei Jahre/)
  choose(c, 'view', 'months')
  assert.equal(c.get('bars').querySelectorAll('button').length, 12)
})

test('tips are opt-in, follow selected years and distinguish unadjusted evidence', async t => {
  const c = await mount(t)
  assert.equal(c.text('tip'), '')
  c.card.setConfig({ show_tips: true })
  assert.match(c.text('tip'), /Januar 2026.*ohne Wetterbereinigung.*2025/)
  choose(c, 'comparisonyear', '2023')
  assert.equal(c.text('tip'), '')
  choose(c, 'comparisonyear', '2025')
  c.card.setConfig({})
  assert.equal(c.text('tip'), '')
})

test('weather details explain missing and mild months and identify provisional source', async t => {
  const c = await mount(t, { ...sample, weather: { ...weather, monthly_degree_days: {
    '2025-01': 100, '2026-01': 99
  } } })
  choose(c, 'view', 'weather')
  assert.match(c.text('method'), /CC BY 4.0.*vorläufig/)
  assert.match(c.text('method'), /Wetterdaten fehlen.*Feb/)
  assert.match(c.text('method'), /Zu mild.*Jan/)
})

test('weather refresh updates visible totals without resetting the chosen years or open method', async t => {
  const c = await mount(t, { ...sample, weather })
  choose(c, 'view', 'weather')
  const details = c.get('method')
  details.open = true
  const next = { ...weather, monthly_degree_days: { ...weather.monthly_degree_days, '2026-01': 100 } }
  await c.update({ ...sample, weather: next })
  assert.equal(c.get('view').value, 'weather')
  assert.equal(c.get('comparisonyear').value, '2025')
  assert.ok(details.open && details.isConnected)
  assert.match(c.text('analysis'), /125 kWh.*125 kWh.*95 kWh.*31,58 % mehr/)
  assert.match(c.get('analysis').textContent, /31,58\u00a0%/)
})

test('equal decimal sums use the German equality form for measured and weather comparisons', async t => {
  const c = await mount(t, { ...sample,
    data: { ...sample.data, monthly_kwh: { '2026-01': 1.1, '2026-02': 2.2, '2025-01': 3.3, '2025-02': 0 } },
    weather: { ...weather, monthly_degree_days: { '2026-01': 100, '2026-02': 100, '2025-01': 100, '2025-02': 100 } }
  })
  for (const view of ['comparison', 'weather']) {
    choose(c, 'view', view)
    assert.match(c.text('analysis'), /2026 genauso viel wie 2025 verbraucht/)
    assert.doesNotMatch(c.text('analysis'), /mehr|weniger|%/)
  }
})

test('pending weather uses dated pairs when possible and replaces them on completion', async t => {
  const pending = { ...weather, status: 'pending', monthly_degree_days: {} }
  const c = await mount(t, { ...sample, weather: pending })
  c.card.setConfig({ chart_view: 'weather', show_tips: true })
  assert.match(c.text('analysis'), /abgerufen/)
  assert.doesNotMatch(c.text('analysis'), /kWh|%/)
  assert.doesNotMatch(c.text('tip'), /wetterbereinigt/)
  await c.update({ ...sample, weather: { ...pending, monthly_degree_days: { '2025-01': 100, '2026-01': 100 } } })
  assert.match(c.text('analysis'), /aktualisiert.*Stand 16\.03\.2026.*125 kWh.*95 kWh.*31,58 % mehr/)
  assert.match(c.text('tip'), /wetterbereinigt/)
  await c.update({ ...sample, weather: { ...weather, status: 'ok' } })
  assert.doesNotMatch(c.text('analysis'), /aktualisiert/)
  assert.match(c.text('analysis'), /62,5 kWh.*34,21 % weniger/)
  assert.equal(c.text('tip'), '')
})

test('weather source and licence links omit the referrer and use fixed URLs', async t => {
  const c = await mount(t, { ...sample, weather })
  choose(c, 'view', 'weather')
  const links = Array.from(c.get('method').querySelectorAll('a'))
  assert.equal(links.length, 2)
  assert.equal(links[0].hostname, 'opendata.dwd.de')
  assert.equal(links[1].href, 'https://creativecommons.org/licenses/by/4.0/')
  for (const link of links) assert.ok(link.relList.contains('noreferrer'))
})

test('weather details distinguish missing measurements from missing weather and mild months', async t => {
  const c = await mount(t, {
    ...sample, target: '2026-03',
    data: { ...sample.data, monthly_kwh: { ...sample.data.monthly_kwh, '2025-03': 0, '2025-04': 20 } },
    weather: { ...weather, monthly_degree_days: { '2025-02': 99, '2026-02': 120 } }
  })
  choose(c, 'view', 'weather')
  assert.equal(c.text('weatherGaps'),
    'In einem der beiden Jahre fehlt der Messwert für Mär. Wetterdaten fehlen für Jan. Zu mild für den Vergleich · Feb')
})

test('zero reference shows signed kWh difference for measured and weather views, including two zeroes', async t => {
  const reading = value => ({ ...sample, weather, target: '2026-01',
    data: { ...sample.data, last_month_period: '2026-01', last_month: value, year_to_date: value,
      change_percent: null, monthly_kwh: { '2025-01': 0, '2026-01': value } } })
  const c = await mount(t, reading(125))
  for (const [view, amount] of [['comparison', '+125 kWh'], ['weather', '+62,5 kWh']]) {
    choose(c, 'view', view)
    assert.ok(c.text('analysis').includes('Differenz ' + amount), c.text('analysis'))
    assert.match(c.text('analysis'), /keine Prozentangabe/)
    assert.doesNotMatch(c.text('analysis'), /%|NaN|Infinity/)
  }
  await c.update(reading(0))
  for (const view of ['comparison', 'weather']) {
    choose(c, 'view', view)
    assert.match(c.text('analysis'), /Differenz 0 kWh.*keine Prozentangabe/)
    assert.doesNotMatch(c.text('analysis'), /%|mehr|weniger/)
  }
})

test('only a dated pending snapshot can keep a weather-adjusted tip after an outage', async t => {
  const days = { '2025-01': 100, '2026-01': 100 }
  const c = await mount(t, { ...sample, weather: {
    ...weather, monthly_degree_days: days, status: 'unavailable', updated_at: null
  } })
  c.card.setConfig({ chart_view: 'weather', show_tips: true })
  assert.match(c.text('analysis'), /nicht verfügbar/)
  assert.doesNotMatch(c.text('tip'), /wetterbereinigt/)
  await c.update({ ...sample, weather: { ...weather, monthly_degree_days: days, status: 'pending' } })
  assert.match(c.text('analysis'), /aktualisiert.*Stand 16\.03\.2026.*125 kWh.*95 kWh/)
  assert.match(c.text('tip'), /wetterbereinigt/)
})

test('card keeps the focused August and year when January arrives in a new year', async t => {
  const monthly_kwh = { ...sample.data.monthly_kwh, '2026-08': 42, '2026-12': 15 }
  const c = await mount(t, { ...sample, data: { ...sample.data, monthly_kwh } })
  const august = c.get('bars').querySelectorAll('button')[7]
  august.focus()
  await c.update({ ...sample, data: { ...sample.data, monthly_kwh: { ...monthly_kwh, '2027-01': 50 } } })
  assert.equal(c.card.shadowRoot.activeElement, august)
  assert.equal(august.tabIndex, 0)
  assert.equal(august.getAttribute('aria-current'), 'true')
  assert.equal(c.get('chartyear').value, '2026')
  assert.match(c.get('chart').querySelector('[role=tooltip]').textContent, /August2026 · 42 kWh/)
})

test('card legend distinguishes a prior zero forecast, measured zero and positive forecast', async t => {
  const c = await mount(t, { ...sample, forecast_kwh: { '2025-07': 0, '2026-03': 20 } })
  const keys = selector => Array.from(c.get('chart').querySelectorAll('.chart-legend .sample' + selector),
    sample => sample.parentNode.textContent)
  assert.deepEqual(keys('.forecast.zero'), ['0 kWh (Prognose)'])
  assert.deepEqual(keys('.zero:not(.forecast)'), ['0 kWh'])
  assert.deepEqual(keys('.forecast:not(.zero)'), ['Prognose'])
  c.card.setConfig({ show_forecast: false })
  assert.deepEqual(keys('.forecast'), [])
  assert.deepEqual(keys('.zero'), ['0 kWh'])
})

test('native form hides the start view only for explicit comparison opt-out and retains weather', async t => {
  const { card, get } = await mount(t)
  const { schema } = card.constructor.getConfigForm()
  const view = schema.find(field => field.name === 'chart_view')
  assert.deepEqual({ ...view.visible }, { field: 'show_chart', operator: 'not_eq', value: false })
  assert.equal(view.default, 'months')
  const config = { chart_view: 'weather' }
  card.setConfig(config)
  assert.equal(get('view').value, 'weather')
  card.setConfig({ ...config, show_chart: false })
  assert.equal(get('chart').hidden, true)
  card.setConfig({ ...config, show_chart: true })
  assert.equal(get('chart').hidden, false)
  assert.equal(get('view').value, 'weather')
})
