'use strict'
const test = require('node:test')
const assert = require('node:assert/strict')
const { dashboard } = require('./dashboard-helpers.cjs')

test('CSV uses measured range, opt-in and a protected relative download', async t => {
  const { el, edit, window, take, poll } = dashboard(t)
  await take().reply()
  assert.ok(el('downloadCSV'))
  const files = []
  window.URL.createObjectURL = () => 'blob:synthetic'
  window.HTMLAnchorElement.prototype.click = function() { files.push(this.download) }
  el('downloadCSV').click()
  const download = take({start:'2026-01', end:'2026-02', include_costs:false}, 'export.csv')
  poll()
  await take().reply()
  assert.ok(el('downloadCSV').disabled)
  await download.reply('fixture')
  assert.match(files[0], /2026-01.*2026-02.*csv/)
  edit('fromMonth','02')
  el('includeCosts').click()
  el('downloadCSV').click()
  await take({start:'2026-02', end:'2026-02', include_costs:true}, 'export.csv').reply('Kein Messwert', 400)
  assert.match(el('csv').textContent, /Kein Messwert/)
  assert.equal(files.length, 1)
})

test('Reversed range and month 121 fail locally, 120 passes, repair blocks export', async t => {
  const { el, edit, document, take, poll } = dashboard(t)
  await take().reply()
  assert.ok(el('fromYear'))
  el('csv').closest('details').open = true
  edit('fromYear','2027')
  el('downloadCSV').click()
  assert.equal(document.activeElement, el('toYear'))
  edit('fromYear','2016')
  edit('toMonth','01')
  el('downloadCSV').click()
  assert.match(el('csvError').textContent, /120/)
  edit('fromMonth','02')
  el('downloadCSV').click()
  await take({start:'2016-02', end:'2026-01', include_costs:false}, 'export.csv').reply('',503)
  poll()
  await take().reply({needs_repair:true})
  assert.ok(el('downloadCSV').disabled)
})

test('Notifications are independent opt-ins and polling preserves drafts', async t => {
  const { el, take, poll } = dashboard(t)
  await take().reply({notifications:{readings:false, errors:false}})
  assert.ok(el('notifyErrors'))
  el('notifyErrors').click()
  poll()
  await take().reply()
  const notifications = {readings:false,errors:true}
  el('saveNotifications').click()
  const pending = take({action:'notifications', notifications:{...notifications, previous:{readings:false, errors:false}}})
  el('notifyReadings').click()
  await pending.reply({notifications})
  assert.ok(el('notifyReadings').checked)
  assert.match(el('notifications').textContent, /noch nicht gespeichert/)
})

test('Polling merges a remote opt-out with a local draft on the other switch', async t => {
  const { el, take, poll } = dashboard(t)
  await take().reply({notifications:{readings:true, errors:false}})
  el('notifyErrors').click()
  poll()
  await take().reply({notifications:{readings:false, errors:false}})
  const notifications = {readings:false, errors:true}
  el('saveNotifications').click()
  await take({action:'notifications', notifications:{...notifications, previous:{readings:false, errors:false}}}).reply({notifications})
  assert.equal(el('notifyReadings').checked, false)
  assert.equal(el('notifyErrors').checked, true)
})

test('Before polling, a stale tab sends its baseline and adopts a remote opt-out', async t => {
  const { el, take } = dashboard(t)
  const previous = {readings:true, errors:false}
  await take().reply({notifications:previous})
  // Undoing a local edit before saving leaves this switch unchanged.
  el('notifyReadings').click()
  el('notifyReadings').click()
  el('notifyErrors').click()
  el('saveNotifications').click()
  const merged = {readings:false, errors:true}
  await take({action:'notifications', notifications:{readings:true, errors:true, previous}})
    .reply({notifications:merged})
  assert.equal(el('notifyReadings').checked, false)
  el('notifyReadings').click()
  el('saveNotifications').click()
  const pending = take({action:'notifications', notifications:{readings:true, errors:true, previous:merged}})
  el('notifyReadings').click()
  await pending.reply({notifications:{readings:true, errors:true}})
  assert.equal(el('notifyReadings').checked, false)
  assert.match(el('notifications').textContent, /noch nicht gespeichert/)
})

test('CSV follows the newest reading until a user chooses the range', async t => {
  const ui = dashboard(t)
  const { el, edit, take, poll } = ui
  await take().reply()
  assert.equal(el('toMonth').value, '02')
  poll()
  await take().reply({data:{...ui.state.data, last_month_period:'2026-03'}})
  assert.equal(el('toMonth').value, '03')
  edit('toMonth','01')
  poll()
  await take().reply({data:{...ui.state.data, last_month_period:'2026-04'}})
  assert.equal(el('toMonth').value, '01')
})

test('CSV reversed months in the same year focus the end month', async t => {
  const { el, edit, document, take } = dashboard(t)
  await take().reply()
  el('exportPanel').open = true
  edit('fromMonth','02')
  edit('toMonth','01')
  el('downloadCSV').click()
  assert.equal(document.activeElement, el('toMonth'))
  assert.match(el('csvError').textContent, /Startmonat/)
})
