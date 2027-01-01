// styles and drawChart are included by build.py. No external dependencies.
const tag = 'brunata-connect-card'
const views = [
  {value:'months', label:'Monate'},
  {value:'comparison', label:'Summe'},
  {value:'weather', label:'Wetter'}
]
const options = {show_chart:true, show_costs:true, chart_view:'months', show_forecast:true, show_tips:false}

function trend(year, prior, {change, delta}, adjusted) {
  if (change == null) {
    const label = adjusted ? 'Wetterbereinigte Differenz ' : 'Differenz '
    return label + (delta > 0 ? '+' : '') + energy(delta) +
      '. Bei 0 kWh im Vergleichsjahr ist keine Prozentangabe möglich.'
  }
  const subject = adjusted ? 'Bei gleichem Wetter hättest du ' : 'Du hast '
  if (change === 0) return subject + year + ' genauso viel wie ' + prior + ' verbraucht.'
  const difference = heatingAnalysis.formatChange(change, true)
  return subject + year + ' ' + difference + ' verbraucht als ' + prior + '.'
}

function comparisonBar(title, value, maximum, series) {
  const row = document.createElement('div')
  row.className = 'comparison-row series-' + series
  const label = document.createElement('span')
  label.textContent = title
  const amount = document.createElement('strong')
  amount.textContent = energy(value)
  const bar = document.createElement('span')
  bar.className = value === 0 ? 'comparison-bar empty' : 'comparison-bar'
  bar.setAttribute('aria-hidden', 'true')
  bar.style.width = (maximum ? 100 * (value / maximum) : 0) + '%'
  const caption = document.createElement('div')
  caption.append(label, amount)
  row.append(caption, bar)
  return row
}

const number = new Intl.NumberFormat('de-DE', {maximumFractionDigits: 3})
const euro = new Intl.NumberFormat('de-DE', {style: 'currency', currency: 'EUR'})
const timestamp = new Intl.DateTimeFormat('de-DE', {dateStyle: 'medium', timeStyle: 'short'})
const monthName = period => new Date(period + '-01T12:00:00').toLocaleDateString('de-DE', {month:'long', year:'numeric'})
const money = amount => amount == null ? '' : 'ca. ' + euro.format(Number(amount))
function energy(value) {
  if (value == null) return 'Monatswerte fehlen'
  const kWh = value > 0 && value < 0.01
    ? value.toLocaleString('de-DE', {maximumSignificantDigits:3, notation:value < 0.00001 ? 'scientific' : 'standard'})
    : number.format(value)
  return kWh + ' kWh'
}
const problems = {
  no_sensor: 'Aktiviere den Monatsverbrauch unter Geräte & Dienste bei BRUNATA Connect.',
  unauthorized: 'Für diese Karte fehlt das Leserecht für den BRUNATA-Monatsverbrauch.',
  update_required: 'Aktualisiere die App BRUNATA Connect, um die Karte zu verwenden.',
  unavailable: 'Die BRUNATA-App ist nicht erreichbar. Prüfe, ob sie läuft.',
  unknown_command: 'Prüfe, ob die Integration BRUNATA Connect eingerichtet und aktuell ist.'
}
const notices = {
  login: 'Anmeldung fehlgeschlagen. Prüfe den Zugang in der BRUNATA-App.',
  error: 'Letzter Abruf fehlgeschlagen. Prüfe die Synchronisierung in der App.',
  repair: 'Monate werden geprüft. Importiere den Verlauf in der BRUNATA-App.',
  busy: 'Daten werden synchronisiert …',
  setup: 'Bitte den Portalzugang in der BRUNATA-App einrichten.'
}

class BrunataConnectCard extends HTMLElement {
  static getStubConfig() { return {...options} }
  static getConfigForm() {
    const labels = {title:'Titel', show_chart:'Vergleich anzeigen', show_costs:'Kosten und Abschläge anzeigen',
      chart_view:'Startansicht im Vergleich', show_forecast:'Prognosen anzeigen', show_tips:'Einsparhinweis anzeigen'}
    return {
      schema: [
        {name:'title', selector:{text:{}}},
        ...Object.entries(options).map(([name, value]) => name === 'chart_view'
          ? {name, default:value, selector:{select:{options:views, mode:'dropdown'}},
              visible:{field:'show_chart', operator:'not_eq', value:false}}
          : {name, default:value, selector:{boolean:{}}})
      ],
      computeLabel: field => labels[field.name]
    }
  }

  constructor() {
    super()
    this.attachShadow({mode:'open'})
    this.shadowRoot.innerHTML = `
      <style></style>
      <ha-card>
        <header role="presentation">
          <h2><ha-icon icon="mdi:radiator" aria-hidden="true"></ha-icon><span id="title"></span></h2>
          <p id="sync"></p>
        </header>
        <p id="notice" role="status">Verbrauch wird geladen …</p>
        <button id="retry" type="button" hidden>Erneut versuchen</button>
        <div id="report" hidden>
          <dl>
            <div><dt id="period"></dt><dd><span id="month"></span><small id="monthCost"></small></dd></div>
            <div><dt id="year"></dt><dd><span id="total"></span><small id="totalCost"></small></dd></div>
          </dl>
          <p id="change"></p>
          <p id="forecast"></p>
          <p id="missing"></p>
          <section id="billingSummary" aria-labelledby="billingPeriod" hidden>
            <h3 id="billingPeriod"></h3>
            <p id="amounts"><span id="paidAmount"></span><strong id="balance"></strong></p>
            <p id="billingGaps"></p>
          </section>
          <section id="chart"></section>
        </div>
      </ha-card>`
    this.shadowRoot.querySelector('style').textContent = styles
    this._get('retry').onclick = () => this._fetch()
    this._generation = 0
  }

  _get(id) { return this.shadowRoot.getElementById(id) }
  _text(id, value) { this._get(id).textContent = value }
  getCardSize() { return this._config?.show_chart ? 16 : 5 }

  setConfig(config) {
    const previous = this._config?.chart_view
    this._config = {...options, ...config}
    if (!views.some(item => item.value === this._config.chart_view)) this._config.chart_view = 'months'
    if (previous !== this._config.chart_view && this._get('view')) this._get('view').value = this._config.chart_view
    this._text('title', config.title?.trim() || 'Heiz\u00adverbrauch')
    if (this._result) this._render()
    else this._start()
  }

  set hass(value) {
    const previous = this._hass
    this._hass = value
    const dark = value.themes?.darkMode ?? matchMedia('(prefers-color-scheme: dark)').matches
    const scheme = dark ? 'dark' : 'light'
    if (this.dataset.scheme !== scheme) this.dataset.scheme = scheme
    if (!this.isConnected) return
    const sensor = this._result?.entity_id
    if (previous?.connection !== value.connection || previous?.user?.id !== value.user?.id ||
        previous?.connected !== value.connected || (sensor && !value.states[sensor])) {
      this._clear()
      this._start()
    } else if (sensor && previous.states[sensor] !== value.states[sensor]) {
      this._fetch()
    } else if (!previous) this._start()
  }

  connectedCallback() { this._start() }
  disconnectedCallback() { this._clear() }

  _start() {
    if (!this._hass || !this._config || !this.isConnected || this._timer) return
    if (this._hass.connected === false) {
      this._notice('Keine Verbindung zu Home Assistant.', true)
      return
    }
    this._timer = setInterval(() => this._fetch(), 60000)
    this._fetch()
  }

  _clear() {
    clearInterval(this._timer)
    this._timer = null
    this._generation++
    this._pending = false
    this._result = null
    this._clearReport()
    this._get('retry').hidden = true
    this._notice('Verbrauch wird geladen …')
  }

  _clearReport() {
    this._get('report').hidden = true
    for (const id of ['period','month','monthCost','year','total','totalCost','sync','change','forecast','missing']) this._text(id, '')
    this._billing(null)
    // The chart releases its document-level hover listener when its data is cleared.
    const chart = this._get('chart')
    if (chart.childElementCount) drawChart(chart, {})
    chart.replaceChildren()
  }

  _notice(message, error = false) {
    const node = this._get('notice')
    if (node.textContent !== message) node.textContent = message
    node.toggleAttribute('data-error', error)
  }

  async _fetch() {
    if (this._pending || !this.isConnected || !this._timer) return
    const generation = this._generation
    this._pending = true
    this._get('retry').disabled = true
    try {
      const result = await this._hass.callWS({type:'brunata_connect/dashboard'})
      if (generation !== this._generation) return
      if (!this._hass.states[result.entity_id]) throw {code:'unauthorized'}
      this._result = result
      this._render()
    } catch (error) {
      if (generation !== this._generation) return
      this._result = null
      this._clearReport()
      this._notice(problems[error?.code] || 'Verbindung zur BRUNATA-Integration fehlgeschlagen.', true)
      this._get('retry').hidden = false
    } finally {
      if (generation === this._generation) {
        this._pending = false
        this._get('retry').disabled = false
      }
    }
  }

  _billing(summary, range) {
    const visible = this._config?.show_costs && summary
    this._get('billingSummary').hidden = !visible
    if (!visible) {
      for (const id of ['billingPeriod','paidAmount','balance','billingGaps']) this._text(id, '')
      return
    }
    const {paid_eur, balance_eur, payment_gaps, price_gaps, reading_gaps} = summary
    this._text('billingPeriod', 'Abschläge · ' + range)
    this._text('paidAmount', paid_eur == null ? '' : 'Gezahlt ' + euro.format(paid_eur))
    const due = Number(balance_eur)
    this._text('balance', balance_eur == null ? '' : due === 0 ? 'Ausgeglichen' :
      (due > 0 ? 'Nachzahlung ' : 'Guthaben ') + money(Math.abs(due)))
    const gaps = []
    if (payment_gaps) gaps.push(payment_gaps === 1 ? '1 Abschlag fehlt' : payment_gaps + ' Abschläge fehlen')
    if (price_gaps) gaps.push('Tarif fehlt für ' + price_gaps + (price_gaps === 1 ? ' Monat' : ' Monate'))
    if (reading_gaps) gaps.push(reading_gaps === 1 ? '1 Messwert fehlt' : reading_gaps + ' Messwerte fehlen')
    this._text('billingGaps', gaps.join(' · '))
  }

  _setupComparison(chart) {
    const heading = chart.querySelector('.chart-heading')
    if (!heading) return
    heading.querySelector('h2').textContent = 'Vergleich'
    const label = document.createElement('label')
    label.className = 'view-label'
    const select = document.createElement('select')
    select.id = 'view'
    for (const {value, label} of views) select.add(new Option(label, value))
    select.value = this._config.chart_view
    label.append('Ansicht', select)
    heading.querySelector('.chart-years').before(label)
    chart.insertAdjacentHTML('beforeend', `
      <div id="analysis" aria-live="polite" aria-atomic="true"></div>
      <p id="tip"></p>
      <details id="method">
        <summary>Wie wird das Wetter berücksichtigt?</summary>
        <p><a id="source" href="https://opendata.dwd.de/climate_environment/CDC/derived_germany/techn/monthly/heating_degreedays/hdd_3807/recent/" target="_blank" rel="noopener noreferrer"></a><span id="dataStand"></span></p>
        <p>Die Wetterdaten stehen unter <a href="https://creativecommons.org/licenses/by/4.0/" target="_blank" rel="noopener noreferrer">CC BY 4.0</a> und können vorläufig sein.</p>
        <p id="weatherGaps"></p>
        <p>Für beide Jahre müssen je Monat mindestens 100 Kelvin-Tage vorliegen.
        Wir multiplizieren den Verbrauch mit dem Verhältnis der Gradtage des Vergleichsjahrs zu denen des gewählten Jahres.</p>
      </details>`)
    for (const field of heading.querySelectorAll('select')) {
      field.addEventListener('change', () => this._comparison())
    }
  }

  _comparison() {
    const chart = this._get('chart')
    const view = this._get('view')?.value
    if (!view) return
    const year = Number(this._get('chartyear').value)
    const prior = Number(this._get('comparisonyear').value)
    const monthly = view === 'months'
    const adjusted = view === 'weather'
    for (const node of chart.querySelectorAll('.chart-comparison,.chart-legend,.chart-plot,.chart-reader,details:not(#method)')) {
      node.hidden = !monthly
    }
    const panel = this._get('analysis')
    panel.hidden = monthly
    const {weather} = this._result
    const method = this._get('method')
    method.hidden = !adjusted || !weather || !prior
    const date = new Date(weather?.updated_at)
    const stamp = weather?.updated_at && Number.isFinite(date.getTime()) ? ' · Stand ' + timestamp.format(date) : ''
    this._text('source', method.hidden ? '' : weather.source || 'DWD CDC')
    this._text('dataStand', method.hidden ? '' : (weather.method ? ' · ' + weather.method : '') + stamp)
    const result = prior && (!monthly || this._config.show_tips) ? heatingAnalysis(this._result, year, prior) : null
    this._text('tip', this._config.show_tips && result?.hint ? result.hint : '')
    const names = 'Jan Feb Mär Apr Mai Jun Jul Aug Sep Okt Nov Dez'.split(' ')
    const list = months => months.map(m => names[m - 1]).join(', ')
    const gaps = []
    if (!method.hidden) {
      const {unpaired, missing, mild} = result.normalized
      if (unpaired.length) gaps.push('In einem der beiden Jahre fehlt der Messwert für ' + list(unpaired))
      if (missing.length) gaps.push('Wetterdaten fehlen für ' + list(missing))
      if (mild.length) gaps.push('Zu mild für den Vergleich · ' + list(mild))
    }
    this._text('weatherGaps', gaps.join('. '))
    if (monthly) {
      panel.replaceChildren()
      return
    }

    const values = adjusted ? result?.normalized : result?.measured
    let message
    if (!prior) message = 'Für den Vergleich brauchst du Messwerte für zwei Jahre.'
    else if (adjusted && !weather) message = 'Du kannst den Wettervergleich in der BRUNATA-App aktivieren.'
    else if (adjusted && weather.status === 'pending' && !values.months.length) message = 'Wetterdaten werden abgerufen …'
    else if (adjusted && weather.status === 'unavailable') message = 'Wetterdaten sind gerade nicht verfügbar.'
    else if (!values?.months.length) message = adjusted
      ? 'Keine gemeinsamen Monate mit Messwerten und ausreichend Gradtagen.'
      : 'Keine gemeinsamen Monate mit Messwerten.'
    if (message) {
      if (panel.textContent !== message) panel.textContent = message
      return
    }

    const {months, current, prior:base, measured} = values
    const coverage = document.createElement('p')
    coverage.textContent = (adjusted && weather.status === 'partial' ? 'Wetterdaten lückenhaft · ' : '') +
      months.length + ' von 12 Monaten · ' + list(months)
    const maximum = Math.max(current, base, measured ?? 0)
    const rows = [coverage]
    if (adjusted && weather.status === 'pending') {
      const updating = document.createElement('p')
      updating.textContent = 'Wetterdaten werden aktualisiert' + (stamp || ' · Stand unbekannt')
      rows.unshift(updating)
    }
    if (adjusted) rows.push(comparisonBar(year + ' gemessen', measured, maximum, 'actual'))
    rows.push(comparisonBar(year + (adjusted ? ' bei Wetter von ' + prior : ' gemessen'),
      current, maximum, adjusted ? 'adjusted' : 'actual'))
    rows.push(comparisonBar(prior + ' gemessen', base, maximum, 'prior'))
    const summary = document.createElement('div')
    summary.textContent = trend(year, prior, values, adjusted)
    rows.push(summary)
    if (adjusted) {
      const note = document.createElement('p')
      note.textContent = 'Die Wetterbereinigung ist eine Schätzung. Die Kosten bleiben unverändert.'
      rows.push(note)
    }
    // Keep the live region quiet on polling when values did not change.
    if (panel.childNodes.length !== rows.length || rows.some((row, i) => !row.isEqualNode(panel.childNodes[i]))) {
      panel.replaceChildren(...rows)
    }
  }

  _render() {
    const result = this._result
    const data = result.data
    const period = data.last_month_period
    const hasData = !!period && data.last_month != null
    this._get('retry').hidden = true
    if (!hasData) this._clearReport()
    else this._get('report').hidden = false
    const message = notices[result.sync_state] || (hasData ? '' : 'Noch keine Messwerte. Importiere den Verlauf in der BRUNATA-App.')
    this._notice(message, ['login','error','repair'].includes(result.sync_state))
    this._text('sync', data.sync_at ? 'Abruf ' + timestamp.format(new Date(data.sync_at)) : '')
    if (!hasData) return

    const year = Number(period.slice(0,4))
    const end = new Date(period + '-01T12:00:00').toLocaleDateString('de-DE', {month:'short'})
    const range = period.endsWith('-01') ? 'Januar' : 'Jan.–' + end
    const month = energy(data.last_month)
    const total = energy(data.year_to_date)
    const monthCost = this._config.show_costs ? money(result.cost_month_eur) : ''
    const totalCost = this._config.show_costs ? money(result.cost_ytd_eur) : ''
    this._text('period', monthName(period))
    this._text('month', month)
    this._text('monthCost', monthCost)
    this._text('year', range + ' ' + year)
    this._text('total', total)
    this._text('totalCost', totalCost)
    this._billing(result.billing, range + ' ' + year)
    this.shadowRoot.querySelector('dl').classList.toggle('wide',
      [month,total,monthCost,totalCost].some(value => value.length > 14))
    const delta = heatingAnalysis.yearChange(data)
    this._text('change', delta == null ? '' : delta + ' gegenüber ' + range + ' ' + (year - 1))
    this._text('forecast', !this._config.show_forecast || data.forecast_year == null ? '' :
      'Jahresprognose ' + year + ' · ' + energy(data.forecast_year))
    this._text('missing', period < result.target ? 'Für ' + monthName(result.target) + ' fehlt der Messwert.' : '')
    const chart = this._get('chart')
    chart.hidden = !this._config.show_chart
    if (!chart.hidden) {
      drawChart(chart, this._config.show_forecast ? result : {...result, forecast_kwh:{}})
      if (!this._get('view')) this._setupComparison(chart)
      this._comparison()
    }
  }
}

if (!customElements.get(tag)) {
  customElements.define(tag, BrunataConnectCard)
  window.customCards = window.customCards || []
  window.customCards.push({
    type:tag, name:'BRUNATA Connect',
    description:'Heizverbrauch, geschätzte Kosten, Abschläge und Monatswerte im Jahresvergleich.',
    documentationURL:'https://github.com/aliko100/brunata-connect/blob/main/brunata_connect/DOCS.md#lovelace-karte'
  })
}
