// Shared by the Ingress report and the self-contained Lovelace card.
// Readings remain authoritative for billing and all HA sensors.
(() => {
  const names = 'Januar Februar März April Mai Juni Juli August September Oktober November Dezember'.split(' ')
  const valid = value => Number.isFinite(value) && value >= 0

  function totals(rows) {
    const months = rows.map(row => row.month)
    const sum = key => rows.length ? rows.reduce((amount, row) => amount + row[key], 0) : null
    const current = sum('current')
    const prior = sum('prior')
    return {months, current, prior, ...compare(current, prior)}
  }

  function compare(current, prior) {
    if (current == null || prior == null) return {delta:null, change:null}
    // At most twelve additions plus the per-month conversion. Decimal kWh
    // sums such as 1.1 + 2.2 and 3.3 must not imply a real increase.
    const tolerance = 16 * Number.EPSILON * Math.max(current, prior)
    const delta = Math.abs(current - prior) <= tolerance ? 0 : current - prior
    const change = prior ? 100 * delta / prior : null
    return {delta, change: Number.isFinite(change) ? change : null}
  }

  function suggestion(rows, year, priorYear, adjusted) {
    // Surface one specific month to investigate, without attributing the difference
    // to the household or converting an estimate into a savings promise.
    let candidate
    let largest = 0.01
    for (const row of rows) {
      const extra = row.current - row.prior
      if (extra > largest) {
        candidate = row
        largest = extra
      }
    }
    if (!candidate) return ''
    const label = names[candidate.month - 1]
    const basis = adjusted ? 'wetterbereinigt' : 'ohne Wetterbereinigung'
    return 'Im ' + label + ' ' + year + ' lag der Verbrauch ' + basis +
      ' höher als im ' + label + ' ' + priorYear + '. Prüfe, ob die Heizzeiten zu deiner Anwesenheit passen.'
  }

  window.heatingAnalysis = (report, year, priorYear) => {
    const currentYear = String(year)
    const reference = String(priorYear)
    const actual = report.data?.monthly_kwh || {}
    const weather = report.weather
    const stamp = weather?.updated_at
    // A refresh may still have usable observations from the last successful run.
    const usable = ['ok', 'partial', 'pending'].includes(weather?.status) &&
      typeof stamp === 'string' && /(?:Z|[+-]\d{2}:\d{2})$/.test(stamp) && Number.isFinite(Date.parse(stamp))
    const days = usable ? (weather.monthly_degree_days || {}) : {}
    const pairs = [], rows = [], missing = [], mild = [], unpaired = []
    const years = [currentYear, reference]
    const comparable = currentYear !== reference && years.every(y => /^[0-9]{4}$/.test(y))
    if (comparable && /^[0-9]{4}-(0[1-9]|1[0-2])$/.test(report.target)) {
      for (let month = 1; month <= 12; month++) {
        const [a, b] = years.map(y => y + '-' + String(month).padStart(2, '0'))
        const measured = actual[a], prior = actual[b]
        if (a > report.target || b > report.target) continue
        if (valid(measured) !== valid(prior)) unpaired.push(month)
        if (!valid(measured) || !valid(prior)) continue
        pairs.push({month, current: measured, prior})
        const degreeDays = days[a], priorDegreeDays = days[b]
        if (!valid(degreeDays) || !valid(priorDegreeDays)) {
          missing.push(month)
        } else if (degreeDays < 100 || priorDegreeDays < 100) {
          // A product threshold, not part of the DWD definition of a degree day.
          mild.push(month)
        } else {
          const current = measured * priorDegreeDays / degreeDays
          rows.push({month, measured, current, prior, degreeDays, priorDegreeDays})
        }
      }
    }
    const normalized = {
      ...totals(rows), rows, missing, mild, unpaired,
      measured: rows.length ? rows.reduce((sum, row) => sum + row.measured, 0) : null
    }
    const measured = totals(pairs)
    const data = report.data
    // The server rounds from decimal kWh. Reuse that result only for the
    // exact January-to-latest period, never for a subset or a year swap.
    if (pairs.length && Number(currentYear) - 1 === Number(reference) &&
        data.last_month_period === currentYear + '-' + String(pairs.length).padStart(2, '0') &&
        pairs.every((row, i) => row.month === i + 1) &&
        compare(measured.current, data.year_to_date).delta === 0 &&
        compare(measured.prior, data.prior_year_same_period).delta === 0 &&
        data.change_percent != null) {
      measured.change = yearPercent(data)
    }
    const hint = suggestion(rows.length ? rows : pairs, currentYear, reference, rows.length > 0)
    return {measured, normalized, hint}
  }

  function formatChange(change, prose = false) {
    if (change === 0) return '0 %'
    // Remove subtraction noise at half-cent boundaries (100.005 vs 100).
    // Only the displayed percentage is rounded. Keep the original direction.
    const magnitude = Number(Math.abs(change).toFixed(12))
    const amount = magnitude.toLocaleString('de-DE', {maximumFractionDigits:2})
    if (prose || amount === '0') {
      return (amount === '0' ? 'unter 0,01' : amount) + (prose ? '\u00a0' : ' ') +
        '% ' + (change > 0 ? 'mehr' : 'weniger')
    }
    return (change > 0 ? '+' : '-') + amount + ' %'
  }

  function yearPercent(data) {
    // The sensor rounds tiny changes to zero. Recover direction from complete totals.
    if (data.change_percent !== 0) return data.change_percent
    return compare(data.year_to_date, data.prior_year_same_period).change ?? 0
  }

  function yearChange(data) {
    const change = yearPercent(data)
    return change == null ? null : formatChange(change)
  }

  Object.assign(window.heatingAnalysis, {formatChange, yearChange})
})()
