'use strict'
const test = require('node:test')
const assert = require('node:assert/strict')
const { dashboard, twoMonths } = require('./dashboard-helpers.cjs')

test('tiny readings stay on the linear scale with distinct signs for measured and forecast kWh', async t => {
  const { take, el, poll, document } = dashboard(t)
  const data = { ...twoMonths, monthly_kwh: { ...twoMonths.monthly_kwh, '2026-03': 0 } }
  await take().reply({ data, forecast_kwh: { '2026-04': 0.02, '2026-05': 0 } })
  const marked = selector => el('bars').querySelectorAll('.small-value' + selector)
  assert.equal(document.querySelector('.chart-axis .tick').textContent, '60')
  assert.equal(marked('.actual').length, 2)
  assert.equal(marked('.prior').length, 1)
  assert.equal(marked('.forecast').length, 1)
  assert.equal(marked('').length, 3)
  assert.equal(el('bars').querySelectorAll('.zero').length, 2)
  assert.ok(Math.abs(parseFloat(marked('.actual')[0].style.height) - 0.016667) < 0.00001)
  assert.match(document.querySelector('.chart-legend').textContent, /Kleiner Messwert/)
  assert.match(document.querySelector('.chart-legend').textContent, /Kleine Prognose/)
  poll()
  await take().reply({ data: { ...twoMonths, monthly_kwh: { '2026-01': 44.72, '2026-02': 0.6 } }, forecast_kwh: {} })
  assert.equal(marked('').length, 0)
  assert.doesNotMatch(document.querySelector('.chart-legend').textContent, /Klein/)
})

test('fixed selection remains available to assistive technology through hover and a status refresh', async t => {
  const { take, el, poll, window, document } = dashboard(t)
  await take().reply({ data: twoMonths })
  const [jan, feb] = el('bars').querySelectorAll('button')
  const current = () => [...el('bars').querySelectorAll('[aria-current=true]')]
  assert.match(el('bars').getAttribute('aria-label') || '', /Pfeiltasten/)
  feb.focus()
  feb.dispatchEvent(new window.KeyboardEvent('keydown', { key: 'ArrowLeft' }))
  feb.dispatchEvent(new window.PointerEvent('pointerenter', { pointerType: 'mouse' }))
  poll()
  await take().reply({ forecast_kwh: { '2026-06': 0.004 } })
  assert.equal(document.activeElement, jan)
  assert.deepEqual(current(), [jan])
  assert.equal(jan.tabIndex, 0)
  assert.match(document.querySelector('[role=tooltip]').textContent, /Februar/)
  feb.dispatchEvent(new window.PointerEvent('pointerleave', { pointerType: 'mouse' }))
  assert.match(document.querySelector('[role=tooltip]').textContent, /Januar/)
  document.querySelector('[aria-label="Nächster Monat"]').click()
  assert.deepEqual(current(), [feb])
})

test('blocked access requires a fresh password even when the status changes during editing', async t => {
  const { take, el, poll, edit, document, text } = dashboard(t)
  await take().reply()
  el('settingsNav').click()
  el('portal').closest('details').open = true
  el('password').focus()
  poll()
  await take().reply({ blocked: true })
  assert.ok(el('password').required)
  assert.equal(document.activeElement, el('password'))
  assert.equal(el('password').getAttribute('aria-describedby'), 'pwHint')
  assert.equal(el('pwHint').hidden, false)
  assert.match(text('pwHint'), /Passwort erneut.*speicher/)
  assert.ok(el('manual').hidden && el('history').hidden)
  el('test').click()
  el('save').click()
  edit('password', 'synthetic')
  poll()
  await take().reply({ blocked: false })
  assert.equal(el('password').value, 'synthetic')
  assert.equal(el('password').required, false)
  assert.match(text('pwHint'), /Leer lassen/)
  assert.ok(!el('manual').hidden && !el('history').hidden)
})

test('interrupted login names the interruption, and saving retires the instruction across polls', async t => {
  const { take, poll, el, edit, text } = dashboard(t)
  const sync_error = 'Anmeldung unterbrochen. Bitte Zugang prüfen und erneut speichern.'
  await take().reply({ blocked: true, sync_error })
  assert.match(text('message'), /Anmeldung unterbrochen/)
  assert.doesNotMatch(text('message'), /fehlgeschlagen/)
  el('fixLogin').click()
  edit('password', 'synthetic')
  el('save').click()
  await take({ action: 'save', email: 'demo@example.invalid', password: 'synthetic' }).reply({
    blocked: false, sync_error, message: 'Zugangsdaten gespeichert.'
  })
  assert.match(text('portal'), /Zugangsdaten gespeichert/)
  assert.doesNotMatch(text('message'), /erneut speichern/)
  poll()
  await take().reply()
  assert.match(text('message'), /Letzter Abruf.*Anmeldung unterbrochen/)
  assert.doesNotMatch(text('message'), /erneut speichern|gesperrt/)
})

test('login history never requests another save on reopening, and technical errors keep retry details', async t => {
  const { take, poll, text } = dashboard(t)
  await take().reply({ sync_error: 'Anmeldung unterbrochen. Bitte Zugang prüfen und erneut speichern.' })
  assert.match(text('message'), /Letzter Abruf.*Anmeldung unterbrochen/)
  assert.doesNotMatch(text('message'), /erneut speichern/)
  poll()
  await take().reply({ sync_error: 'Portal nicht erreichbar. Wiederholung geplant.' })
  assert.match(text('message'), /Portal nicht erreichbar. Wiederholung geplant./)
})

for (const mode of ['focus', 'tap', 'next', 'automatic']) {
  test('new January respects the active August selection in the app · ' + mode, async t => {
    const { take, poll, el, document } = dashboard(t)
    const monthly_kwh = { ...twoMonths.monthly_kwh, '2026-08': 42, '2026-12': 15 }
    await take().reply({ data: { ...twoMonths, monthly_kwh } })
    const buttons = el('bars').querySelectorAll('button')
    if (mode === 'focus') buttons[7].focus()
    if (mode === 'tap') buttons[7].click()
    if (mode === 'next') {
      buttons[6].click()
      document.querySelector('[aria-label="Nächster Monat"]').click()
    }
    poll()
    await take().reply({ data: { ...twoMonths, year: 2027, monthly_kwh: { ...monthly_kwh, '2027-01': 50 } } })
    const automatic = mode === 'automatic'
    const selected = automatic ? buttons[0] : buttons[7]
    if (mode === 'focus') assert.equal(document.activeElement, selected)
    assert.equal(selected.tabIndex, 0)
    assert.equal(el('bars').querySelector('[aria-current=true]'), selected)
    assert.equal(el('chartyear').value, automatic ? '2027' : '2026')
    assert.match(document.querySelector('[role=tooltip]').textContent,
      automatic ? /Januar2027 · 50 kWh/ : /August2026 · 42 kWh/)
  })
}
