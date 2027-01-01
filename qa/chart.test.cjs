const assert = require('node:assert/strict')
const test = require('node:test')
const { readFileSync } = require('node:fs')
const { join } = require('node:path')
const { JSDOM } = require('jsdom')

const source = readFileSync(join(__dirname, '../brunata_connect/app/static/chart.js'), 'utf8')
const actual = {
  '2022-01': 50, '2022-02': 40, '2022-04': 100, '2022-05': 10,
  '2025-01': 1, '2026-01': 100, '2026-02': 0, '2026-03': 700, '2026-05': 20
}

function chart(t, readings = actual, forecast = {}) {
  const { window } = new JSDOM('<input><main></main>', { runScripts: 'outside-only' })
  t.after(() => window.close())
  window.eval(readFileSync(join(__dirname, '../brunata_connect/app/static/analysis.js'), 'utf8'))
  window.eval(source)
  const host = window.document.querySelector('main').attachShadow({ mode: 'open' })
  const container = window.document.createElement('section')
  host.append(container)
  const find = selector => container.querySelector(selector)
  const all = selector => Array.from(container.querySelectorAll(selector))
  const render = (monthly_kwh, forecast_kwh = {}) =>
    window.renderConsumptionChart(container, { data: { monthly_kwh }, forecast_kwh, target: '2026-05' })
  const select = (selector, value) => {
    const field = find(selector)
    field.value = value
    assert.equal(field.value, value)
    field.dispatchEvent(new window.Event('change', { bubbles: true }))
  }
  const pointer = (node, type, pointerType = 'mouse') =>
    node.dispatchEvent(new window.PointerEvent(type, { pointerType }))
  const key = (node, key) =>
    node.dispatchEvent(new window.KeyboardEvent('keydown', { key, bubbles: true, cancelable: true }))
  render(readings, forecast)
  return {
    find, all, render, select, key, pointer, host, document: window.document,
    years: () => [find('#chartyear').value, find('#comparisonyear').value],
    report: () => find('.chart-comparison').textContent,
    tip: () => find('[role=tooltip]'),
    months: () => all('#bars button')
  }
}

test('selectors use the two most recent measured years, even across gaps', t => {
  const c = chart(t, { '2026-02': 0, '2022-02': 20 }, { '2027-01': 10 })
  assert.deepEqual(c.years(), ['2026', '2022'])
  assert.deepEqual(c.all('#chartyear option').map(o => o.value), ['2026', '2022'])
  assert.match(c.report(), /-100 % gegenüber 2022/)
  assert.equal(c.find('.chart-comparison').getAttribute('aria-live'), 'polite')
})

test('only overlapping actual readings contribute to totals, including zero', t => {
  const c = chart(t, actual, { '2022-03': 999, '2026-04': 800 })
  c.select('#comparisonyear', '2022')
  assert.match(c.report(), /3 von 12 Monaten · Jan–Feb, Mai/)
  assert.deepEqual(c.all('.chart-totals .key').map(n => n.textContent),
    ['2026 · 120 kWh', '2022 · 100 kWh'])
  assert.match(c.report(), /\+20 % gegenüber 2022/)
  c.months()[2].click()
  assert.match(c.tip().textContent, /2022 · 999 kWh \(Prognose\)/)
})

test('zero denominator and disjoint years have no percentage', t => {
  const c = chart(t, { '2026-04': 42, '2022-04': 0 })
  assert.match(c.report(), /0 kWh im Vergleichsjahr/)
  assert.doesNotMatch(c.report(), /%/)
  c.render({ '2026-04': 42, '2022-01': 1 })
  assert.equal(c.report(), 'Keine gemeinsamen Monate mit Messwerten.')
})

test('one measured year has no phantom comparison', t => {
  const c = chart(t, { '2026-04': 0 }, { '2026-05': 17 })
  assert.equal(c.find('.chart-years').hidden, true)
  assert.deepEqual(c.all('thead th').map(n => n.textContent), ['Monat', '2026'])
  assert.equal(c.all('#bars .prior').length, 0)
  assert.doesNotMatch(c.months()[0].getAttribute('aria-label'), /2025/)
  assert.match(c.tip().textContent, /^April2026 · 0 kWh$/)
})

test('forecast alone does not create a chart, new data enables swapping from base', t => {
  const c = chart(t, {}, { '2025-01': 300 })
  assert.match(c.host.textContent, /Noch keine Messwerte/)
  c.render(actual)
  c.select('#comparisonyear', '2026')
  assert.deepEqual(c.years(), ['2025', '2026'])
  assert.match(c.report(), /-99 % gegenüber 2026/)
  assert.match(c.tip().textContent, /2025 · 1 kWh/)
})

test('manual year swap, focus and mouse preview survive refreshed readings', t => {
  const c = chart(t)
  c.select('#comparisonyear', '2022')
  c.select('#chartyear', '2022')
  const [jan, feb] = c.months()
  jan.focus()
  c.pointer(feb, 'pointerenter')
  c.render({ ...actual, '2027-01': 1, '2022-02': 80 })
  assert.deepEqual(c.years(), ['2022', '2026'])
  assert.ok(c.host.activeElement === jan)
  assert.match(c.tip().textContent, /Februar2022 · 80 kWh/)
  c.pointer(feb, 'pointerleave')
  assert.match(c.tip().textContent, /Januar2022 · 50 kWh/)
})

test('linear scale includes prior actuals and ignores superseded forecasts', t => {
  const c = chart(t, { '2026-01': 50, '2025-01': 200 }, { '2026-01': 999 })
  assert.deepEqual(c.all('.chart-axis .tick').map(n => n.textContent), ['200', '150', '100', '50', '0'])
  assert.deepEqual(c.all('#bars button:first-of-type .column').map(n => n.style.height), ['25%', '100%'])
  assert.equal(c.find('.forecast'), null)
})

test('table and accessible month names distinguish zero, missing, open and forecast', t => {
  const c = chart(t, { '2026-01': 0, '2025-01': 0 }, { '2026-02': 0, '2025-02': 25 })
  assert.equal(c.months().length, 12)
  assert.equal(c.find('table').getAttribute('aria-label'), 'Heizverbrauch in kWh')
  c.find('summary').click()
  assert.equal(c.find('details').open, true)
  assert.deepEqual(c.all('thead th').map(n => n.textContent), ['Monat', '2026', '2025'])
  const rows = c.all('tbody tr')
  assert.equal(rows.length, 12)
  for (const [i, row] of rows.entries()) {
    const [month, current, previous] = Array.from(row.cells, cell => cell.textContent)
    const name = c.months()[i].getAttribute('aria-label')
    assert.ok(name.startsWith(month.slice(0, 3)))
    assert.ok(name.endsWith(month + ' 2026, ' + current + ', 2025, ' + previous))
  }
  assert.equal(rows[0].textContent, 'Januar0 kWh0 kWh')
  assert.equal(rows[1].textContent, 'Februar0 kWh (Prognose)25 kWh (Prognose)')
  assert.equal(rows[2].textContent, 'MärzFehltFehlt')
  assert.equal(rows[5].textContent, 'JuniOffenFehlt')
  assert.equal(c.all('#bars .forecast.zero').length, 1)
  assert.equal(c.all('#bars .actual.zero').length, 2)
})

test('small fractional consumption retains nonzero precision', t => {
  const c = chart(t, { '2026-01': 0.00042 })
  assert.match(c.tip().textContent, /0,00042 kWh/)
  assert.equal(c.find('tbody td').textContent, '0,00042 kWh')
})

test('month keyboard navigation wraps and keeps exactly one tab stop', t => {
  const c = chart(t)
  const months = c.months()
  months[4].focus()
  for (const [key, index] of [['Home', 0], ['ArrowLeft', 11], ['ArrowRight', 0], ['End', 11]]) {
    assert.equal(c.key(c.host.activeElement, key), false)
    assert.ok(c.host.activeElement === months[index])
    assert.deepEqual(months.map(m => m.tabIndex), months.map((_, i) => i === index ? 0 : -1))
  }
  assert.equal(c.key(months[11], 'Tab'), true)
  c.key(months[11], 'Escape')
  assert.equal(c.tip().hidden, true)
  assert.equal(c.find('.chart-hint').hidden, false)
  assert.equal(c.all('#bars .selected').length, 0)
  c.key(months[11], 'End')
  assert.equal(c.tip().hidden, false)
})

test('Escape outside a chart only dismisses hover when focus is on body', t => {
  const c = chart(t)
  c.pointer(c.find('#bars'), 'pointerenter')
  c.pointer(c.months()[2], 'pointerenter')
  c.key(c.document.querySelector('input'), 'Escape')
  assert.equal(c.tip().hidden, false)
  c.key(c.document.body, 'Escape')
  assert.equal(c.tip().hidden, true)
  c.pointer(c.find('#bars'), 'pointerleave')
  c.months()[3].click()
  c.key(c.document.body, 'Escape')
  assert.equal(c.tip().hidden, false)
})

test('touch pointer entry does not preview, click selects and navigation survives polling', t => {
  const c = chart(t)
  const jan = c.months()[0]
  c.pointer(jan, 'pointerenter', 'touch')
  assert.match(c.tip().textContent, /^Mai/)
  jan.click()
  assert.match(c.tip().textContent, /^Januar/)
  c.find('[aria-label="Vorheriger Monat"]').click()
  assert.match(c.tip().textContent, /^Dezember/)
  c.render({ ...actual, '2026-12': 60, '2026-01': 10 })
  c.find('[aria-label="Nächster Monat"]').click()
  assert.match(c.tip().textContent, /^Januar2026 · 10 kWh/)
  c.render({ ...actual, '2026-01': 11 })
  assert.match(c.tip().textContent, /^Januar2026 · 11 kWh/)
})

test('zero forecasts use a separate legend ring and never imply measured zero or a striped bar', t => {
  const c = chart(t, { '2026-01': 40 }, { '2026-02': 0 })
  const keys = selector => c.all('.chart-legend .sample' + selector).map(sample => sample.parentNode.textContent)
  assert.deepEqual(keys('.zero.forecast'), ['0 kWh (Prognose)'])
  assert.deepEqual(keys('.zero:not(.forecast)'), [])
  assert.deepEqual(keys('.forecast:not(.zero)'), [])
  c.render({ '2026-01': 40, '2026-02': 0 }, { '2026-02': 0 })
  assert.deepEqual(keys('.zero'), ['0 kWh'])
  assert.deepEqual(keys('.forecast'), [])
})
