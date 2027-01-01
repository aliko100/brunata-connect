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
    if (item.small) bar.classList.add('small-value')
    if (item.value === 0) bar.classList.add('zero')
    return bar
  }

  function keyItem(kind, label) {
    const key = element('span', 'key')
    key.append(element('span', 'sample ' + kind), label)
    return key
  }

  function comparison(report, legend, rows, year, base, status) {
    if (!base) {
      legend.append(keyItem('actual', year))
      report.textContent = 'Messwerte liegen nur für ' + year + ' vor.'
      return
    }
    const {months, current:total, prior:basis, change} = heatingAnalysis(status, year, base).measured
    const common = months.map(month => rows[month - 1])
    if (!common.length) {
      legend.append(keyItem('actual', year), keyItem('prior', base))
      report.textContent = 'Keine gemeinsamen Monate mit Messwerten.'
      return
    }
    // Compress consecutive months only. A gap must never look like a measured month.
    const ranges = []
    for (let i = 0; i < common.length; i++) {
      const first = common[i]
      while (common[i + 1]?.index === common[i].index + 1) i++
      const last = common[i]
      ranges.push(first.name.slice(0, 3) + (first === last ? '' : '–' + last.name.slice(0, 3)))
    }
    const coverage = element('div', '', 'Messwerte in beiden Jahren · ' + common.length + ' von 12 Monaten · ')
    ranges.forEach((range, index) => {
      if (index) coverage.append(', ')
      coverage.append(element('span', 'chart-range', range))
    })
    const values = element('div', 'chart-totals')
    values.append(keyItem('actual', year + ' · ' + quantity(total) + ' kWh'),
                  keyItem('prior', base + ' · ' + quantity(basis) + ' kWh'))
    if (basis === 0) {
      values.append('Keine prozentuale Änderung berechenbar bei 0 kWh im Vergleichsjahr.')
    } else {
      const difference = element('span')
      difference.append(element('strong', '', heatingAnalysis.formatChange(change)), ' gegenüber ' + base)
      values.append(difference)
    }
    report.replaceChildren(coverage, values)
  }

  function createChart(host) {
    // All markup is static. Insert status values exclusively as text.
    host.innerHTML = `
      <div class="chart-heading">
        <h2>Monatsvergleich</h2>
        <div class="chart-years">
          <label>Jahr<select id="chartyear"></select></label>
          <label>Vergleichsjahr<select id="comparisonyear"></select></label>
        </div>
      </div>
      <div class="chart-comparison" aria-live="polite" aria-atomic="true"></div>
      <div class="chart-legend"></div>
      <div class="chart-plot">
        <div class="chart-axis"></div>
        <div id="bars" role="group" aria-label="Monat wählen mit den Pfeiltasten links und rechts"><span class="month-prompt">Monat wählen</span></div>
      </div>
      <div class="chart-reader">
        <button type="button" aria-label="Vorheriger Monat">
          <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M15 5l-7 7 7 7"/></svg>
        </button>
        <div role="tooltip" aria-live="polite" aria-atomic="true"></div>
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
    const base = find('#comparisonyear')
    const bars = find('#bars')
    const tip = find('[role=tooltip]')
    const hint = find('.chart-hint')
    const [back, next] = host.querySelectorAll('.chart-reader button')
    let status, rows, selected, displayed, signature
    let primaryYear, comparisonYear, manual = false

    function show(index, preview = false) {
      displayed = index
      if (!preview) {
        selected = index
        buttons.forEach((button, i) => {
          button.tabIndex = i === index ? 0 : -1
          button.setAttribute('aria-current', String(i === index))
        })
      }
      const { name, current, previous } = rows[index]
      buttons.forEach((button, i) => button.classList.toggle('selected', i === index))
      tip.replaceChildren(
        element('strong', '', name),
        element('span', '', year.value + ' · ' + current.label)
      )
      if (previous) tip.append(element('span', '', base.value + ' · ' + previous.label))
      hint.hidden = true
      tip.hidden = false
    }

    // Only explicit choices pin the year. A mouse preview alone still follows new data.
    function chooseMonth(index) {
      manual = true
      show(index)
    }
    back.onclick = () => chooseMonth((selected + 11) % 12)
    next.onclick = () => chooseMonth((selected + 1) % 12)
    const buttons = names.map((name, index) => {
      const button = element('button')
      button.type = 'button'
      button.onpointerenter = event => {
        if (event.pointerType === 'mouse') show(index, true)
      }
      button.onpointerleave = event => {
        if (event.pointerType === 'mouse' && !tip.hidden && selected !== index) show(selected)
      }
      button.onfocus = button.onclick = () => chooseMonth(index)
      button.onkeydown = event => {
        const destination = {
          ArrowLeft: (index + 11) % 12, ArrowRight: (index + 1) % 12, Home: 0, End: 11
        }[event.key]
        if (typeof destination !== 'number') return
        event.preventDefault()
        if (destination === index) chooseMonth(index)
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
      const y = year.value
      const prior = base.value
      primaryYear = y
      comparisonYear = prior
      rows = names.map((name, index) => ({
        name, index, current: reading(status, y, index),
        previous: prior ? reading(status, prior, index) : null
      }))
      const readings = rows.flatMap(row => prior ? [row.current, row.previous] : [row.current])
      const step = scale(Math.max(...readings.map(item => item.value ?? 0)))
      const report = find('.chart-comparison')
      const legend = find('.chart-legend')
      legend.replaceChildren()
      comparison(report, legend, rows, y, prior, status)
      // At 11rem plot height, 1% is less than two CSS pixels at the default font size.
      for (const item of readings) item.small = item.value > 0 && item.value < step * 4 / 100
      if (readings.some(item => item.kind === 'forecast' && item.value > 0 && !item.small)) {
        legend.append(keyItem('forecast', 'Prognose'))
      }
      if (readings.some(item => item.small && item.kind === 'actual')) legend.append(keyItem('small-value actual', 'Kleiner Messwert'))
      if (readings.some(item => item.small && item.kind === 'forecast')) legend.append(keyItem('small-value forecast', 'Kleine Prognose'))
      if (readings.some(item => item.kind === 'actual' && item.value === 0)) legend.append(keyItem('zero', '0 kWh'))
      if (readings.some(item => item.kind === 'forecast' && item.value === 0)) {
        legend.append(keyItem('zero forecast', '0 kWh (Prognose)'))
      }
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
      for (const title of ['Monat', y, prior].filter(Boolean)) header.append(element('th', '', title))
      find('thead').replaceChildren(header)
      const body = find('tbody')
      body.replaceChildren()
      rows.forEach(({ name, current, previous }, i) => {
        const button = buttons[i]
        const short = name.slice(0, 3)
        const month = short === name ? name : short + ' · ' + name
        button.setAttribute('aria-label', month + ' ' + y + ', ' + current.label +
          (prior ? ', ' + prior + ', ' + previous.label : ''))
        const pair = element('span', 'pair')
        pair.style.setProperty('--month-index', i)
        pair.append(column(current, false, step * 4))
        if (prior) pair.append(column(previous, true, step * 4))
        button.replaceChildren(pair, element('span', 'month-label', short))
        const row = element('tr')
        row.append(element('th', '', name), element('td', '', current.label))
        if (prior) row.append(element('td', '', previous.label))
        body.append(row)
      })
      if (reset) {
        const last = rows.findLastIndex(row => row.current.kind === 'actual')
        show(last < 0 ? 0 : last)
      } else if (!tip.hidden) show(displayed, displayed !== selected)
    }

    year.onchange = base.onchange = event => {
      // Choosing the other series swaps the pair, even with just two years.
      if (year.value === base.value) {
        const other = event.target === year ? base : year
        other.value = event.target === year ? primaryYear : comparisonYear
      }
      manual = true
      draw(year.value !== primaryYear)
    }
    return data => {
      const actual = data.data?.monthly_kwh ?? {}
      const updated = JSON.stringify([data.target, actual, data.forecast_kwh, data.data?.change_percent])
      if (updated === signature) return
      signature = updated
      status = data
      const dates = Object.keys(actual).filter(date => actual[date] != null)
      const years = [...new Set(dates.map(date => date.slice(0, 4)))].sort().reverse()
      if (!years.length) {
        host.removeEventListener('keydown', dismiss)
        document.removeEventListener('keydown', dismissHover)
        host.textContent = 'Noch keine Messwerte vorhanden.'
        charts.delete(host)
        return
      }
      if (!years.includes(primaryYear)) manual = false
      const current = manual ? primaryYear : years[0]
      const prior = manual && years.includes(comparisonYear) && comparisonYear !== current
        ? comparisonYear : years.find(y => y !== current)
      const reset = year.value !== current
      find('.chart-years').hidden = !prior
      year.replaceChildren(...years.map(y => new Option(y, y, false, y === current)))
      base.replaceChildren(...(prior ? years.map(y => new Option(y, y, false, y === prior)) : []))
      draw(reset)
    }
  }

  window.renderConsumptionChart = (host, status) => {
    if (!charts.has(host)) charts.set(host, createChart(host))
    charts.get(host)(status)
  }
})()
