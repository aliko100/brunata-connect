const assert = require('node:assert/strict')
const test = require('node:test')
const { readFileSync } = require('node:fs')
const { join } = require('node:path')
const { runInNewContext } = require('node:vm')

const window = {}
const path = join(__dirname, '../brunata_connect/app/static/analysis.js')
runInNewContext(readFileSync(path, 'utf8'), {window})

function compare(actual, days, a = 2026, b = 2025, target = '2026-03') {
  const report = {
    data: {monthly_kwh: actual},
    target, forecast_kwh: {'2026-03': 800, '2025-03': 900},
    weather: days && {status: 'ok', updated_at: '2026-04-04T12:00:00Z', monthly_degree_days: days},
  }
  return structuredClone(window.heatingAnalysis(report, a, b))
}

const winter = {'2026-01': 600, '2025-01': 500}
const colder = {'2026-01': 600, '2025-01': 400}

test('estimated change may reverse the measured trend, including when swapping years', () => {
  const {measured, normalized, hint} = compare(winter, colder)
  assert.deepEqual(measured.months, [1])
  assert.equal(measured.current, 600)
  assert.equal(measured.prior, 500)
  assert.ok(Math.abs(measured.change - 20) < 0.00001)
  assert.equal(normalized.current, 400)
  assert.equal(normalized.measured, 600)
  assert.ok(Math.abs(normalized.change + 20) < 0.00001)
  assert.deepEqual(normalized.rows, [
    {month: 1, measured: 600, current: 400, prior: 500, degreeDays: 600, priorDegreeDays: 400}
  ])
  assert.equal(hint, '')
  const swapped = compare(winter, colder, '2025', '2026')
  assert.equal(swapped.normalized.current, 750)
  assert.equal(swapped.normalized.change, 25)
  assert.match(swapped.hint, /Januar 2025/)
  assert.match(swapped.hint, /Heizzeiten/)
  assert.doesNotMatch(swapped.hint, /€|garantiert/)
})

test('normalizes each month before summing; exactly 100 K·d qualifies on both sides', () => {
  const {normalized} = compare(
    {...winter, '2026-02': 100, '2025-02': 10, '2026-03': 5, '2025-03': 6},
    {...colder, '2026-02': 100, '2025-02': 200, '2026-03': 100, '2025-03': 100}
  )
  assert.deepEqual(normalized.months, [1, 2, 3])
  assert.equal(normalized.measured, 705)
  assert.equal(normalized.current, 605)
  assert.equal(normalized.prior, 516)
})

test('low degree days, missing weather and missing readings are separate exclusions', () => {
  const actual = {...winter, '2026-02': 0, '2025-02': 88, '2026-03': 2, '2025-03': 12}
  for (const days of [
    {'2026-02': 0, '2025-02': 300}, {'2026-02': 300, '2025-02': 99.9}
  ]) {
    const {measured, normalized} = compare(actual, {...colder, ...days})
    assert.deepEqual(measured.months, [1, 2, 3])
    assert.equal(measured.current, 602)
    assert.equal(measured.prior, 600)
    assert.deepEqual(normalized.mild, [2])
    assert.deepEqual(normalized.missing, [3])
    assert.deepEqual(normalized.months, [1])
    assert.equal(normalized.prior, 500)
    assert.equal(normalized.measured, 600)
  }
})

test('one-sided gaps refer to completed months only, in either year', () => {
  const actual = {...winter, '2026-02': 0, '2025-03': 88, '2025-04': 90}
  for (const [a, b] of [[2026, 2025], [2025, 2026]]) {
    const {measured, normalized} = compare(actual, colder, a, b)
    assert.deepEqual(normalized.unpaired, [2, 3])
    assert.deepEqual(measured.months, [1])
    assert.deepEqual(normalized.missing, [])
    assert.deepEqual(normalized.mild, [])
    assert.deepEqual(normalized.months, [1])
  }
  assert.deepEqual(compare(winter, colder).normalized.unpaired, [])
})

test('zero is measured, not a basis for a percentage or an excuse to fill a gap', () => {
  const zero = compare({'2026-01': 0, '2025-01': 5}, colder)
  assert.equal(zero.measured.change, -100)
  assert.equal(zero.normalized.current, 0)
  assert.equal(zero.normalized.change, -100)
  const inverse = compare({'2026-01': 5, '2025-01': 0}, colder)
  assert.equal(inverse.measured.change, null)
  assert.equal(inverse.normalized.change, null)
  assert.equal(inverse.measured.delta, 5)
  assert.equal(inverse.normalized.delta, 5 * 400 / 600)
  assert.equal(compare({}, colder).normalized.delta, null)
  assert.equal(compare({'2026-01': 0, '2025-01': 0}, colder).normalized.delta, 0)
  assert.equal(inverse.normalized.prior, 0)
  assert.equal(compare(winter).normalized.current, null)
})

test('only usable weather with a timestamp can affect values or the tip', () => {
  const actual = {'2026-01': 125, '2025-01': 95}
  const report = {target:'2026-01', data:{monthly_kwh:actual}}
  const monthly_degree_days = {'2026-01': 100, '2025-01': 100}
  const stamp = '2026-02-02T18:00:00+01:00'
  for (const [status, updated_at] of [
    ['unavailable', null], ['unavailable', stamp], ['unknown', stamp], ['ok', null],
    ['partial', 'private'], ['pending', '2026-02-02T18:00:00']
  ]) {
    const weather = {status, updated_at, monthly_degree_days}
    const result = window.heatingAnalysis({...report, weather}, 2026, 2025)
    assert.equal(result.normalized.current, null)
    assert.equal(result.measured.delta, 30)
    assert.doesNotMatch(result.hint, /wetterbereinigt/)
  }
  for (const status of ['ok', 'partial', 'pending']) {
    const weather = {status, updated_at:stamp, monthly_degree_days}
    const result = window.heatingAnalysis({...report, weather}, 2026, 2025)
    assert.equal(result.normalized.delta, 30)
    assert.match(result.hint, /wetterbereinigt/)
  }
})

test('never fills in forecasts, malformed numbers, a single year or open months', () => {
  for (const value of [null, undefined, '5', false, -1, NaN, Infinity]) {
    const actual = {'2026-03': value, '2025-03': 98, '2026-04': 20, '2025-04': 80}
    const {measured, normalized, hint} = compare(actual, colder)
    assert.deepEqual(measured.months, [])
    assert.equal(measured.current, null)
    assert.equal(normalized.prior, null)
    assert.equal(hint, '')
    assert.equal(compare(winter, {...colder, '2026-01': value}).normalized.current, null)
  }
  assert.equal(compare(winter, colder, '2026', 2026).measured.change, null)
  assert.equal(compare(winter, colder, 2026, '').normalized.current, null)
  assert.equal(compare(winter, colder, 2026, 2025, '2025-12').measured.current, null)
})

test('a measured increase without weather suggests a check without claiming a cause', () => {
  const result = compare(winter)
  assert.match(result.hint, /Januar 2026/)
  assert.match(result.hint, /[Ww]etter/)
  assert.doesNotMatch(result.hint, /€|garantiert/)
})

test('equal decimal sums are a tie even when summation order differs', () => {
  const values = {'2026-01': 1.1, '2026-02': 2.2, '2025-01': 3.3, '2025-02': 0}
  const days = {'2026-01': 350, '2026-02': 480, '2025-01': 350, '2025-02': 480}
  for (const [a, b] of [[2026, 2025], [2025, 2026]]) {
    const {measured, normalized} = compare(values, days, a, b)
    assert.equal(measured.change, 0)
    assert.equal(normalized.change, 0)
  }
  assert.ok(compare({...values, '2026-02': 2.200001}, days).measured.change > 0)
  assert.equal(compare({'2026-01': 2e-15, '2025-01': 1e-15}, days).measured.change, 100)
})
