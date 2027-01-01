'use strict'

window.installWeather = function({el, show, fmt, energy, missingPeriods, displayDate, feedback, request, navigate, updateButtons}) {
  let state, lookup, stations = []
  const picker = el('stationPicker')
  const select = el('station')
  const filter = el('stationFilter')
  const label = station => station.id + ' · ' + station.name
  const report = (message, error) => feedback('weatherForm', message, error)
  const periods = months => missingPeriods(months.map(m => String(m)))
  const status = {
    pending:'Wetterdaten werden geladen …',
    unavailable:'Wetterdaten fehlen. Versuche es später erneut.',
    partial:'Daten unvollständig. Fehlende Monate werden später erneut geprüft.',
    ok:''
  }

  function buttons() {
    el('loadStations').setAttribute('aria-disabled', String(!!lookup || el('loadStations').disabled))
    if (!select.value) el('saveStation').disabled = true
    if (state?.weather?.status === 'pending') el('refreshWeather').disabled = true
  }
  select.onchange = () => {
    show('stationName', select.value ? select.selectedOptions[0].textContent : '')
    updateButtons()
  }
  filter.oninput = () => {
    const term = filter.value.trim().toLowerCase()
    const matches = stations.filter(item => label(item).toLowerCase().includes(term))
    select.replaceChildren(new Option('Station wählen', ''),
      ...matches.map(item => new Option(label(item), item.id)))
    select.onchange()
    report(matches.length ? '' : 'Keine Treffer. Ändere den Namen oder die Kennung.')
  }
  el('chooseStation').onclick = () => navigate(true, 'loadStations')
  el('loadStations').onclick = async () => {
    if (lookup) return
    const controller = lookup = new AbortController()
    const timer = setTimeout(() => controller.abort(), 20000)
    updateButtons()
    report('Stationen werden geladen …')
    try {
      const response = await window.protectedPost('weather/stations', state.csrf, {}, controller.signal)
      if (!response.ok) throw Error()
      const data = await response.json()
      if (lookup !== controller) return
      stations = data.stations
      picker.hidden = false
      filter.value = ''
      filter.oninput()
      if (document.activeElement === el('loadStations')) filter.focus()
    } catch {
      if (lookup === controller) report('Stationen konnten nicht geladen werden. Versuche es erneut.', true)
    } finally {
      clearTimeout(timer)
      if (lookup === controller) lookup = null
      updateButtons()
    }
  }
  el('weatherForm').onsubmit = event => {
    event.preventDefault()
    if (select.value) save(select.value)
  }
  async function save(station_id) {
    select.disabled = filter.disabled = true
    const saved = await request('weather', {station_id}, 'weatherForm')
    select.disabled = filter.disabled = false
    const lostFocus = document.activeElement === document.body || picker.contains(document.activeElement)
    if (saved && lostFocus && !el('settings').hidden) {
      el('loadStations').focus()
    }
  }
  el('disableWeather').onclick = () => save(null)
  el('refreshWeather').onclick = () => request('weather_refresh', {}, 'weatherForm')

  function trend(result, year, base) {
    if (result.change === null) {
      const difference = (result.delta > 0 ? '+' : '') + energy(result.delta)
      return year + ' · Differenz ' + difference + ' gegenüber 0 kWh im Jahr ' + base + '. Keine Prozentangabe möglich.'
    }
    if (result.change === 0) return 'Gleicher Verbrauch in ' + year + ' und ' + base + '.'
    return year + ' · ' + window.heatingAnalysis.formatChange(result.change, true) + ' als ' + base + '.'
  }
  function compare(s) {
    if (!s?.data || !el('chartyear')) return
    const year = el('chartyear').value
    const base = el('comparisonyear').value
    const {measured, normalized:n, hint} = window.heatingAnalysis(s, year, base)
    show('measuredTrend', measured.months.length ?
      'Gemessen im Zeitraum ' + periods(measured.months) + ' · ' + trend(measured, year, base) :
      'Für einen Trend brauchst du Messwerte für denselben Monat in zwei Jahren.')
    show('savingHint', hint)
    const w = s.weather
    el('weatherComparison').hidden = !w
    show('chooseStation', w ? 'Wetterstation ändern' : 'Wetterstation für den Vergleich wählen')
    if (!w) return
    const ready = n.rows.length > 0
    show('weatherSource', 'DWD · ' + el('stationStatus').textContent)
    const count = n.months.length === 1 ? '1 vergleichbarer Monat' : n.months.length + ' vergleichbare Monate'
    show('weatherMonths', ready ? count + ' · ' + periods(n.months) :
      'Noch keine Monate mit passenden Mess- und Wetterdaten in beiden Jahren.')
    show('weatherTotal', ready ? [
      year + ' gemessen · ' + energy(n.measured),
      year + ' bei Wetter wie ' + base + ' · ca. ' + energy(n.current),
      base + ' gemessen · ' + energy(n.prior)
    ].join('\n') : '')
    show('weatherTrend', ready ? 'Wetterbereinigt · ' + trend(n, year, base) : '')
    show('weatherUnpaired', n.unpaired.length ? 'Messwert in einem Jahr fehlt · ' + periods(n.unpaired) : '')
    show('weatherMissing', n.missing.length ? 'Wetterdaten fehlen · ' + periods(n.missing) : '')
    show('weatherMild', n.mild.length ? 'Zu mild · ' + periods(n.mild) : '')
    el('weatherRows').replaceChildren(...n.rows.map(row => {
      const line = document.createElement('p')
      line.textContent = periods([row.month]) + ' ' + year + ' · ' + energy(row.measured) +
        ' bei ' + fmt(row.degreeDays) + ' K·d\nWetterbereinigt ca. ' + energy(row.current) +
        '\n' + periods([row.month]) + ' ' + base + ' · ' + energy(row.prior) + ' bei ' + fmt(row.priorDegreeDays) + ' K·d'
      return line
    }))
  }
  function render(s, action) {
    const w = s.weather
    const changed = JSON.stringify(state?.weather) !== JSON.stringify(w) || state?.settings.zone !== s.settings.zone
    state = s
    if (action === 'reset' || action === 'weather' || s.setup !== 'done') {
      lookup?.abort()
      lookup = null
      stations = []
      picker.hidden = true
      select.replaceChildren()
      filter.value = ''
      report(action === 'weather' ? (w ? 'Station gespeichert.' : 'Wetterbereinigung ausgeschaltet.') : '')
    }
    if (action === 'weather_refresh') report('Aktualisierung angefordert.')
    el('weatherActions').hidden = !w
    show('stationStatus', w ? [w.station_name + ' · ' + w.station_id,
      w.updated_at && 'Stand ' + displayDate(s.settings.zone)(w.updated_at), status[w.status]].filter(Boolean).join(' · ') :
      'Wetterbereinigung ausgeschaltet.')
    if (!w && changed) {
      for (const id of ['weatherSource','weatherMonths','weatherTotal','weatherTrend','weatherUnpaired','weatherMissing','weatherMild','weatherRows']) show(id, '')
      el('weatherDetails').open = false
    }
    if (changed) compare(s)
  }
  return {render, compare, buttons}
}
