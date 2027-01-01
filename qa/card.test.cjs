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
  assert.deepEqual(Array.from(form.schema, field => field.name), ['title', 'show_chart', 'show_costs'])
  assert.equal(form.computeLabel(form.schema[2]), 'Kosten und Abschläge anzeigen')
  assert.deepEqual({ ...card.constructor.getStubConfig() }, { show_chart: true, show_costs: true })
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
