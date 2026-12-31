(() => {
  const names = 'Januar Februar März April Mai Juni Juli August September Oktober November Dezember'.split(' ')
  const format = new Intl.NumberFormat('de-DE', { maximumFractionDigits: 3 })
  const charts = new WeakMap()

  function element(tag, className = '', text = '') {
    const node = document.createElement(tag)
    node.className = className
    node.textContent = text
    return node
  }

  function quantity(value) {
    if (value > 0 && value < 0.01) {
      return value.toLocaleString('de-DE', {
        maximumSignificantDigits: 3, notation: value < 0.00001 ? 'scientific' : 'standard'
      })
    }
    return format.format(value)
  }

  function reading(status, year, index) {
    const key = year + '-' + String(index + 1).padStart(2, '0')
    const actual = status.data?.monthly_kwh[key]
    const value = actual ?? status.forecast_kwh?.[key]
    if (value == null) {
      const missing = key <= status.target
      return { kind: missing ? 'missing' : 'open', label: missing ? 'Fehlt' : 'Offen' }
    }
    const kind = actual == null ? 'forecast' : 'actual'
    return { kind, value, label: quantity(value) + ' kWh' + (kind === 'forecast' ? ' (Prognose)' : '') }
  }

  // Four equal intervals, rounded up to readable increments in kWh.
  function scale(maximum) {
    const step = (maximum || 4) / 4
    const unit = 10 ** Math.floor(Math.log10(step))
    return [1, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10].find(n => n * unit >= step) * unit
  }

  function column(item, prior, ceiling) {
    const bar = element('span', 'column ' + item.kind + (prior ? ' prior' : ''))
    bar.style.height = ((item.value ?? 0) / ceiling * 100) + '%'
    if (item.value === 0) bar.classList.add('zero')
    return bar
  }

  function keyItem(kind, label) {
    const key = element('span', 'key')
    key.append(element('span', 'sample ' + kind), label)
    return key
  }

  function createChart(host) {
    // All markup is static. Insert status values exclusively as text.
    host.innerHTML = `
      <div class="chart-heading">
        <h2>Monatsvergleich</h2>
        <select id="chartyear" aria-label="Diagrammjahr"></select>
      </div>
      <div class="chart-legend"></div>
      <div class="chart-plot">
        <div class="chart-axis"></div>
        <div id="bars"></div>
      </div>
      <div class="chart-reader">
        <button type="button" aria-label="Vorheriger Monat">
          <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M15 5l-7 7 7 7"/></svg>
        </button>
        <div role="tooltip" aria-live="polite"></div>
        <span class="chart-hint" hidden>Wähle einen Monat für Details.</span>
        <button type="button" aria-label="Nächster Monat">
          <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M9 5l7 7-7 7"/></svg>
        </button>
      </div>
      <details>
        <summary>Monatswerte als Tabelle</summary>
        <table aria-label="Heizverbrauch in kWh"><thead></thead><tbody></tbody></table>
      </details>`

    const find = selector => host.querySelector(selector)
    const year = find('#chartyear')
    const bars = find('#bars')
    const tip = find('[role=tooltip]')
    const hint = find('.chart-hint')
    const [back, next] = host.querySelectorAll('.chart-reader button')
    let status, requestedYear, rows, selected, signature

    function show(index, preview = false) {
      if (!preview) {
        selected = index
        buttons.forEach((button, i) => button.tabIndex = i === index ? 0 : -1)
      }
      const { name, current, previous } = rows[index]
      buttons.forEach((button, i) => button.classList.toggle('selected', i === index))
      tip.replaceChildren(
        element('strong', '', name),
        element('span', '', year.value + ' · ' + current.label),
        element('span', '', (year.value - 1) + ' · ' + previous.label)
      )
      hint.hidden = true
      tip.hidden = false
    }

    back.onclick = () => show((selected + 11) % 12)
    next.onclick = () => show((selected + 1) % 12)
    const buttons = names.map((name, index) => {
      const button = element('button')
      button.type = 'button'
      button.onpointerenter = event => {
        if (event.pointerType === 'mouse') show(index, true)
      }
      button.onpointerleave = event => {
        if (event.pointerType === 'mouse' && !tip.hidden && selected !== index) show(selected)
      }
      button.onfocus = button.onclick = () => show(index)
      button.onkeydown = event => {
        const destination = {
          ArrowLeft: (index + 11) % 12, ArrowRight: (index + 1) % 12, Home: 0, End: 11
        }[event.key]
        if (typeof destination !== 'number') return
        event.preventDefault()
        if (destination === index) show(index)
        else buttons[destination].focus()
      }
      bars.append(button)
      return button
    })
    function dismiss(event) {
      if (event.key !== 'Escape' || tip.hidden) return
      tip.hidden = true
      hint.hidden = false
      buttons.forEach(button => button.classList.remove('selected'))
    }
    host.addEventListener('keydown', dismiss)
    // Hover alone does not move keyboard focus. Leave other controls' Escape alone.
    function dismissHover(event) {
      if (event.target === document.body) dismiss(event)
    }
    bars.onpointerenter = event => {
      if (event.pointerType === 'mouse') document.addEventListener('keydown', dismissHover)
    }
    bars.onpointerleave = event => {
      if (event.pointerType === 'mouse') document.removeEventListener('keydown', dismissHover)
    }

    function draw(reset) {
      const y = Number(year.value)
      rows = names.map((name, index) => ({
        name, current: reading(status, y, index), previous: reading(status, y - 1, index)
      }))
      const prior = rows.some(row => row.previous.value != null)
      const readings = rows.flatMap(row => prior ? [row.current, row.previous] : [row.current])
      const step = scale(Math.max(...readings.map(item => item.value ?? 0)))
      const legend = find('.chart-legend')
      legend.replaceChildren(keyItem('actual', String(y)))
      legend.append(prior ? keyItem('prior', String(y - 1)) : 'Keine Werte für ' + (y - 1))
      if (readings.some(item => item.kind === 'forecast')) legend.append(keyItem('forecast', 'Prognose'))
      if (readings.some(item => item.value === 0)) legend.append(keyItem('zero', '0 kWh'))
      if (readings.some(item => item.kind === 'missing')) legend.append(keyItem('missing', 'Fehlt'))
      if (readings.some(item => item.kind === 'open')) legend.append(keyItem('open', 'Offen'))

      const axis = find('.chart-axis')
      axis.replaceChildren(element('span', 'unit', 'kWh'))
      for (let i = 4; i >= 0; i--) {
        const value = step * i
        const tick = element('span', 'tick', quantity(value))
        if (value >= 100000) tick.textContent = value.toLocaleString('de-DE', { notation: 'compact', maximumSignificantDigits: 3 })
        axis.append(tick)
      }
      const header = element('tr')
      for (const title of ['Monat', y, y - 1]) header.append(element('th', '', title))
      find('thead').replaceChildren(header)
      const body = find('tbody')
      body.replaceChildren()
      rows.forEach(({ name, current, previous }, i) => {
        const button = buttons[i]
        const short = name.slice(0, 3)
        const month = short === name ? name : short + ' · ' + name
        button.setAttribute('aria-label', month + ' ' + y + ', ' + current.label + ', ' + (y - 1) + ', ' + previous.label)
        const pair = element('span', 'pair')
        pair.style.setProperty('--month-index', i)
        pair.append(column(current, false, step * 4))
        if (prior) pair.append(column(previous, true, step * 4))
        button.replaceChildren(pair, element('span', 'month-label', short))
        const row = element('tr')
        row.append(element('th', '', name), element('td', '', current.label), element('td', '', previous.label))
        body.append(row)
      })
      if (reset) {
        const last = rows.findLastIndex(row => row.current.kind === 'actual')
        show(last < 0 ? 0 : last)
      } else if (!tip.hidden) show(selected)
    }

    year.onchange = () => {
      requestedYear = year.value
      draw(true)
    }
    return data => {
      const actual = data.data?.monthly_kwh ?? {}
      const forecasts = data.forecast_kwh ?? {}
      const latest = data.data?.last_month_period ?? data.target
      const updated = JSON.stringify([data.target, latest, actual, forecasts])
      if (updated === signature) return
      signature = updated
      status = data
      const dates = [data.target, ...Object.keys(actual), ...Object.keys(forecasts)]
      const years = [...new Set(dates.map(date => date.slice(0, 4)))].sort().reverse()
      if (!years.includes(requestedYear)) requestedYear = null
      const current = requestedYear ?? latest.slice(0, 4)
      const reset = year.value !== current
      year.replaceChildren(...years.map(y => new Option(y, y, false, y === current)))
      draw(reset)
    }
  }

  window.renderConsumptionChart = (host, status) => {
    if (!charts.has(host)) charts.set(host, createChart(host))
    charts.get(host)(status)
  }
})()
