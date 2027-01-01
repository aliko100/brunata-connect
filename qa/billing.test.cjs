'use strict'

const { test } = require('node:test')
const assert = require('node:assert/strict')
const { dashboard } = require('./dashboard-helpers.cjs')

const rate = { price_ct: '10', base_eur: '1' }
const payment = (month, amount_eur, expected = null) => ({ action: 'payment', month, amount_eur, expected })

test('the billing summary names missing months and distinguishes debt, credit and zero', async t => {
  const ui = dashboard(t)
  const { take, poll, text } = ui
  const { billing } = ui.state
  await take().reply({ payments: { '2026-03': '80' } })
  assert.match(text('billingPeriod'), /Januar–Februar 2026/)
  assert.match(text('billingGaps'), /Tarif fehlt für Januar–Februar.*Abschläge fehlen für Januar–Februar/)
  assert.equal(text('paidAmount'), '')
  assert.equal(text('balance'), '')
  const paid = { ...billing, paid_eur: '20', missing_payments: [], missing_tariffs: [] }
  poll()
  await take().reply({ billing: { ...paid, missing_readings: ['2026-01'] } })
  assert.match(text('billingGaps'), /Messwerte fehlen für Januar/)
  assert.equal(text('balance'), '')
  for (const [balance_eur, label] of [
    ['2.50', 'Nachzahlung ca. 2,50 €'], ['-2.50', 'Guthaben ca. 2,50 €'], ['0', 'Ausgeglichen'],
  ]) {
    poll()
    await take().reply({ billing: { ...paid, balance_eur } })
    assert.equal(text('paidAmount'), 'Gezahlt 20,00 €')
    assert.equal(text('balance'), label)
    assert.equal(text('billingGaps'), '')
  }
})

test('a price submission supersedes an unfinished poll and a late reply cannot erase the save', async t => {
  const { take, el, edit, poll, text } = dashboard(t)
  await take().reply()
  el('setPrice').click()
  edit('price_ct', '10')
  edit('base_eur', '1')
  poll()
  const stale = take()
  el('tariff').querySelector('[type=submit]').click()
  assert.equal(stale.signal.aborted, true)
  await take({ action: 'tariff', tariff: rate, expected: null }).reply({
    tariff: rate, cost_month_eur: '1.00', cost_ytd_eur: '3.25', message: 'Gespeichert',
  })
  await stale.reply({ tariff: null, cost_month_eur: null })
  el('overviewNav').click()
  assert.equal(text('monthCost'), 'ca. 1,00 €')
  assert.equal(text('cost'), '3,25 €')
  assert.equal(el('removePrice').hidden, false)
  poll()
  await take().reply()
  assert.equal(el('price_ct').value, '10')
})

test('a tariff change works without a base tariff and marks only the measured period as active', async t => {
  const { take, el, edit, text, window } = dashboard(t)
  const later = { '2026-04': { price_ct: '20', base_eur: '0' } }
  await take().reply({ tariff_changes: later })
  el('setPrice').click()
  edit('changePrice', '10')
  edit('changeBase', '1')
  el('tariffChange').querySelector('[type=submit]').click()
  await take({ action: 'tariff_change', month: '2026-02', tariff: rate, expected: null })
    .reply({ tariff_changes: { ...later, '2026-02': rate } })
  assert.match(text('baseValidity'), /Januar 2026/)
  assert.match(el('changeList').querySelector('strong').parentNode.textContent, /^Ab Februar 2026/)
  assert.equal(el('changeList').querySelectorAll('strong').length, 1)
  window.confirm = () => true
  el('removeChange').click()
  await take({ action: 'tariff_change', month: '2026-02', tariff: null, expected: rate })
    .reply({ tariff_changes: later })
  assert.equal(el('changePrice').value, '')
  assert.match(text('baseValidity'), /März 2026/)
  assert.equal(el('changeList').querySelector('strong'), null)
})

for (const [form, field, base, remove, action] of [
  ['tariff', 'price_ct', 'base_eur', 'removePrice', { action: 'tariff' }],
  ['tariffChange', 'changePrice', 'changeBase', 'removeChange', { action: 'tariff_change', month: '2026-02' }],
]) {
  const server = tariff => form === 'tariff' ? { tariff } : { tariff_changes: { '2026-02': tariff } }
  const changed = { ...rate, base_eur: '7' }

  test(form + ' protects both price fields until an explicit retry after a conflict', async t => {
    const { take, el, edit, poll, text } = dashboard(t)
    await take().reply(server(rate))
    el('settingsNav').click()
    edit(field, '12')
    poll()
    await take().reply(server(changed))
    assert.equal(el(field).value, '12')
    assert.equal(el(base).value, '1')
    assert.match(text(form), /Entwurf bleibt erhalten/)
    const submit = el(form).querySelector('[type=submit]')
    submit.click()
    await take({ ...action, tariff: { ...rate, price_ct: '12' }, expected: rate })
      .reply('Preise geändert', 409)
    await take().reply(server(changed))
    assert.match(text(form), /Preise geändert/)
    edit(base, '7')
    submit.click()
    const merged = { ...changed, price_ct: '12' }
    await take({ ...action, tariff: merged, expected: changed })
      .reply({ ...server(merged), message: 'Tarif gespeichert.' })
    assert.match(text(form), /Tarif gespeichert/)
  })

  test(form + ' keeps the failed deletion visible after the conflict refresh and next poll', async t => {
    const { take, el, poll, window, text } = dashboard(t)
    await take().reply(server(rate))
    el('settingsNav').click()
    window.confirm = () => true
    el(remove).click()
    await take({ ...action, tariff: null, expected: rate }).reply('Preise geändert', 409)
    await take().reply(server(changed))
    poll()
    await take().reply()
    assert.equal(el(base).value, '7')
    assert.match(text(form), /nicht entfernt/)
  })
}

test('invalid prices and payments identify the field, then clear the error on correction', async t => {
  const { take, el, document, edit, text } = dashboard(t)
  await take().reply({ tariff: rate, tariff_changes: { '2026-02': rate } })
  el('settingsNav').click()
  for (const [form, field, bad, valid] of [
    ['tariff', 'price_ct', '10,00001', '10,0001'],
    ['tariff', 'base_eur', '-1', '0'],
    ['tariffChange', 'changeBase', '1.222', '1.22'],
    ['payments', 'payment03', '1234567', '12,00'],
  ]) {
    edit(field, bad)
    el(form).querySelector('[type=submit]').click()
    const message = el(field).getAttribute('aria-describedby')
    assert.equal(document.activeElement, el(field))
    assert.equal(el(field).getAttribute('aria-invalid'), 'true')
    assert.ok(text(message))
    edit(field, valid)
    assert.equal(text(message), '')
    assert.equal(el(field).hasAttribute('aria-invalid'), false)
  }
})

test('all twelve payments save in order, and zero differs from an explicitly removed payment', async t => {
  const { take, el, edit, window, text } = dashboard(t)
  await take().reply()
  el('openPayments').click()
  const months = Array.from({ length: 12 }, (_, i) => String(i + 1).padStart(2, '0'))
  for (const month of months) edit('payment' + month, month === '01' ? '0' : '12,50')
  el('savePayments').click()
  const payments = {}
  for (const month of months) {
    const key = '2026-' + month
    payments[key] = month === '01' ? '0' : '12.50'
    await take(payment(key, payments[key])).reply({ payments: { ...payments } })
  }
  assert.match(text('payments'), /12 Monate gespeichert/)
  assert.equal(el('payment01').value, '0')
  edit('payment01', '')
  let warning
  window.confirm = message => { warning = message; return false }
  el('savePayments').click()
  assert.match(warning, /Januar 2026/)
  window.confirm = () => true
  el('savePayments').click()
  delete payments['2026-01']
  await take(payment('2026-01', null, '0')).reply({ payments })
  assert.match(text('payments'), /Januar 2026 entfernt/)
})

test('polling preserves the original payment version until a conflict is reviewed', async t => {
  const { take, el, edit, poll, text } = dashboard(t)
  await take().reply({ payments: { '2026-01': '12.50' } })
  el('openPayments').click()
  edit('payment01', ' 15.20 ')
  poll()
  await take().reply({ payments: { '2026-01': '14' } })
  assert.equal(el('payment01').value, ' 15.20 ')
  assert.match(text('payment01Saved'), /14,00 €/)
  el('savePayments').click()
  await take(payment('2026-01', '15.20', '12.50')).reply('Betrag geändert', 409)
  await take().reply()
  assert.match(text('payments'), /Betrag geändert/)
  el('savePayments').click()
  await take(payment('2026-01', '15.20', '14')).reply({ payments: { '2026-01': '15.20' } })
  assert.equal(text('payment01Saved'), '')
  poll()
  await take().reply({ payments: { '2026-01': '17' } })
  assert.equal(el('payment01').value, '17')
  edit('payment02', '11')
  el('savePayments').click()
  await take(payment('2026-02', '11')).reply({ payments: { '2026-01': '17', '2026-02': '11' } })
  assert.match(text('payments'), /Februar 2026 gespeichert/)
})

test('partial save stops on conflict and protects newer drafts for pending and unsent months', async t => {
  const { take, el, edit, text } = dashboard(t)
  await take().reply({ payments: { '2026-02': '20' } })
  el('openPayments').click()
  edit('payment01', '11')
  edit('payment02', '30')
  edit('payment03', '40')
  el('savePayments').click()
  const january = take(payment('2026-01', '11'))
  edit('payment02', '20')
  await january.reply({ payments: { '2026-01': '11', '2026-02': '25' } })
  await take(payment('2026-02', '30', '20')).reply('Betrag geändert', 409)
  await take().reply()
  assert.match(text('payments'), /1 von 3 Änderungen gespeichert.*Februar 2026.*Betrag geändert/)
  assert.equal(el('payment02').value, '20')
  assert.match(text('payment02Saved'), /25,00 €/)
  assert.equal(el('payment03').value, '40')
})

test('the report link returns to the measured year only after consent to discard an open draft', async t => {
  const { take, el, edit, window, document } = dashboard(t)
  await take().reply()
  el('openPayments').click()
  edit('paymentYear', '2025')
  edit('payment01', '12,')
  el('toReport').click()
  window.confirm = () => false
  el('openPayments').click()
  assert.equal(el('paymentYear').value, '2025')
  assert.equal(el('payment01').value, '12,')
  el('toReport').click()
  window.confirm = () => true
  el('openPayments').click()
  assert.equal(el('paymentYear').value, '2026')
  assert.equal(el('payment01').value, '')
  assert.equal(document.activeElement, el('paymentHeading'))
})
