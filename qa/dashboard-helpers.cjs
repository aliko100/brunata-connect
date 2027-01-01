'use strict'

const assert = require('node:assert/strict')
const { readFileSync } = require('node:fs')
const { join } = require('node:path')
const { setImmediate } = require('node:timers/promises')
const { JSDOM, VirtualConsole } = require('jsdom')

const asset = file => readFileSync(join(__dirname, '../brunata_connect/app/static', file), 'utf8')
const settings = { enabled: true, regular: 16, check: 26, time: '06:00', zone: 'Europe/Berlin' }
const login = { setup: 'login', email: '', last: null, device_state: 'idle', data: null, billing: null }

function dashboard(t, { isolated = false } = {}) {
  const errors = []
  const virtualConsole = new VirtualConsole().on('jsdomError', error => errors.push(error))
  const dom = new JSDOM(asset('index.html'), {
    url: 'https://host.invalid/api/hassio_ingress/session/',
    runScripts: 'outside-only',
    virtualConsole,
  })
  const { window } = dom
  const { document } = window
  const el = id => document.getElementById(id)
  const text = id => el(id).textContent.replaceAll('\u00a0', ' ')
  const edit = (id, value) => {
    const field = el(id)
    field.value = value
    field.dispatchEvent(new window.Event(field.tagName === 'SELECT' ? 'change' : 'input', { bubbles: true }))
  }
  window.matchMedia = () => ({ matches: isolated, addEventListener() {} })
  window.scrollTo = window.HTMLElement.prototype.scrollIntoView = () => {}
  if (isolated) {
    const deny = () => { throw new window.DOMException('Denied', 'SecurityError') }
    Object.defineProperty(window, 'localStorage', { get: deny })
    const parent = Object.defineProperty({}, 'document', { get: deny })
    Object.defineProperty(window, 'parent', { value: parent })
  }

  // Drive the app's own scheduled callbacks without sleeping or calling render directly.
  const timers = new Map()
  let nextTimer = 1
  window.setTimeout = (callback, delay) => {
    const id = nextTimer++
    timers.set(id, { callback, delay })
    return id
  }
  window.clearTimeout = id => timers.delete(id)
  function poll(delay = 30000) {
    const scheduled = [...timers].filter(([, timer]) => timer.delay === delay)
    assert.equal(scheduled.length, 1, 'Expected one scheduled poll after ' + delay + ' ms')
    const [[id, { callback }]] = scheduled
    timers.delete(id)
    callback()
  }

  let state = {
    setup: 'done', email: 'demo@example.invalid', csrf: 'synthetic', device_state: 'connected',
    busy: false, blocked: false, settings, errors: [], missing_months: ['2026-03'],
    last: '2026-04-04T10:00:00Z', target: '2026-03', message: '', forecast_kwh: {},
    tariff: null, tariff_changes: {}, payments: {},
    data: {
      year: 2026, last_month_period: '2026-02', last_month: 0, year_to_date: 12.5,
      monthly_kwh: { '2025-01': 10, '2025-02': 15, '2026-01': 12.5, '2026-02': 0 },
      prior_year_same_period: 25, change_percent: -50, forecast_year: null,
    },
    billing: {
      start: '2026-01', end: '2026-02', paid_eur: null, balance_eur: null,
      missing_readings: [], missing_tariffs: ['2026-01', '2026-02'],
      missing_payments: ['2026-01', '2026-02'],
    },
  }
  const pending = []
  window.fetch = (url, options) => new Promise(resolve => pending.push({ url, options, resolve }))
  // Take a request separately from its reply to exercise stale responses and concurrent edits.
  function take(expected = null) {
    const call = pending.shift()
    assert.ok(call, 'Expected request for ' + (expected?.action ?? 'status'))
    const { url, options, resolve } = call
    assert.equal(new URL(url, document.baseURI).href, document.baseURI + 'api')
    assert.equal(options.method ?? 'GET', expected ? 'POST' : 'GET')
    if (expected) {
      assert.equal(options.headers['X-CSRF'], state.csrf)
      assert.deepEqual(JSON.parse(options.body), expected)
    } else assert.equal(options.body, undefined)
    return {
      signal: options.signal,
      async reply(patch = {}, status = 200) {
        const ok = status === 200
        if (ok && !options.signal.aborted) state = { ...state, ...patch }
        const payload = ok ? structuredClone({ ...state, ...patch }) : undefined
        resolve({ ok, status, json: async () => payload, text: async () => patch })
        await setImmediate()
      },
    }
  }
  t.after(() => {
    window.close()
    assert.deepEqual(errors, [])
    assert.equal(pending.length, 0, 'Unexpected API request')
  })
  for (const script of document.scripts) window.eval(asset(script.getAttribute('src')))
  return { window, document, el, edit, text, poll, take, get state() { return state } }
}

module.exports = { dashboard, login, settings }
