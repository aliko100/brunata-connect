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
  function take(expected = null, path = 'api') {
    const call = pending.shift()
    assert.ok(call, 'Expected request for ' + (expected?.action ?? 'status'))
    const { url, options, resolve } = call
    assert.equal(new URL(url, document.baseURI).href, document.baseURI + path)
    assert.equal(options.method ?? 'GET', expected ? 'POST' : 'GET')
    if (expected) {
      assert.equal(options.headers['X-CSRF'], state.csrf)
      assert.deepEqual(JSON.parse(options.body), expected)
    } else assert.equal(options.body, undefined)
    return {
      signal: options.signal,
      async reply(patch = {}, status = 200) {
        const ok = status === 200
        if (path === 'api' && ok && !options.signal.aborted) state = { ...state, ...patch }
        const payload = ok ? structuredClone({ ...state, ...patch }) : undefined
        resolve({ ok, status, blob: async () => patch, json: async () => payload, text: async () => patch })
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

const comparisons = [
  [201, 160, 25.63, '+25,63 %', '25,63 % mehr'],
  [119, 160, -25.63, '-25,63 %', '25,63 % weniger'],
  [44.73, 2.24, 1896.88, '+1.896,88 %', '1.896,88 % mehr'],
  [100.005, 100, 0.01, '+0,01 %', '0,01 % mehr'],
  [99.995, 100, -0.01, '-0,01 %', '0,01 % weniger'],
  [100.001, 100, 0, 'unter 0,01 % mehr', 'unter 0,01 % mehr'],
  [99.999, 100, 0, 'unter 0,01 % weniger', 'unter 0,01 % weniger'],
  [100, 100, 0, '0 %', null],
].map(([value, prior, change_percent, label, trend]) => ({
  label, trend, data: {
    year:2026, last_month_period:'2026-01', last_month:value,
    year_to_date:value, prior_year_same_period:prior, change_percent,
    monthly_kwh:{'2025-01':prior,'2026-01':value}
  }
}))

const twoMonths = {
  year:2026, last_month_period:'2026-02', last_month:0.01,
  year_to_date:44.73, prior_year_same_period:2.24, change_percent:1896.88,
  monthly_kwh:{'2025-01':2.23, '2025-02':0.01, '2026-01':44.72, '2026-02':0.01}
}

module.exports = { comparisons, dashboard, login, settings, twoMonths }
