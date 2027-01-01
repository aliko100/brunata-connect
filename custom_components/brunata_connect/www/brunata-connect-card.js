// Generated with python dashboard/build.py. Edit dashboard/ and app/static/ instead.
const styles = String.raw`:host {
  color-scheme:light;
  --surface:#fff;
  --page:var(--surface);
  --secondary:var(--muted);
  --status-surface:var(--soft);
  --error-surface:color-mix(in srgb,var(--danger) 8%,var(--surface));
  --font:system-ui,sans-serif;
  --weight-label:500;
  --weight-action:600;
  --weight-title:650;
  --leading-title:1.3;
  --leading-body:1.5;
  --leading-value:1.25;
  --text-heading:1.375rem;
  --text-amount:1.625rem;
  --radius-flat:0;
  --divider:1px solid var(--line);
  --control-frame:1px solid var(--control-border);
  --shadow:none;
  --transition:160ms ease-out;
  --text:#142f40;
  --muted:#4e6574;
  --line:#d7e2e6;
  --accent:#007482;
  --soft:#e1f3f3;
  --focus:#005fc3;
  --danger:#a82733;
  --control-border:#77868b;
  --chart-actual:var(--accent);
  --chart-prior:#718595;
  --chart-forecast:#99501a;
  --space-1:.25rem;
  --space-2:.5rem;
  --space-3:.75rem;
  --space-4:1rem;
  --space-5:1.5rem;
  --space-6:2rem;
  --radius-control:6px;
  --radius-panel:10px;
  --text-sm:.875rem;
  --text-base:1rem;
  --text-title:1.125rem;
  --gutter:2rem;
  accent-color:var(--accent);
  scrollbar-color:var(--control-border) var(--surface);
}
:host([data-scheme=dark]) {
  color-scheme:dark;
  --surface:#112126;
  --text:#eef6fa;
  --muted:#afc4ce;
  --line:#34484f;
  --accent:#60dad5;
  --soft:#1d4045;
  --focus:#96caff;
  --danger:#ffa2a2;
  --control-border:#93a5ae;
  --chart-prior:#94aabc;
  --chart-forecast:#ffb584;
}

:host {
  display:block;
  min-width:0;
  container:report / inline-size;
}
* {box-sizing:border-box}
[hidden], p:empty, small:empty {display:none!important}
:focus-visible {outline:3px solid var(--focus); outline-offset:3px}
::selection {background:var(--accent); color:var(--surface)}
ha-card {
  display:block;
  background:var(--ha-card-background,var(--card-background-color,var(--surface)));
  color:var(--primary-text-color,var(--text));
  font:var(--text-base)/var(--leading-body) var(--ha-font-family-body,var(--font));
  font-variant-numeric:tabular-nums;
  overflow-wrap:anywhere;
  padding:var(--space-4);
}
h2, p, dl, dd {margin:0}
h2 {font:var(--weight-title) var(--text-title)/var(--leading-title) var(--ha-font-family-heading,var(--font))}
header {display:flex; flex-wrap:wrap; gap:var(--space-1) var(--space-3); align-items:center; justify-content:space-between}
header h2 {display:flex; align-items:center; gap:var(--space-2); min-width:0}
header ha-icon {color:var(--accent); --mdc-icon-size:22px}
p,dt,small {color:var(--muted); font-size:var(--text-sm)}
#notice:not(:empty), #missing:not(:empty) {margin-top:var(--space-3)}
#notice[data-error] {color:var(--danger)}
dl {display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:var(--space-3); margin-block:var(--space-4) var(--space-2)}
dl.wide {grid-template-columns:repeat(auto-fit,minmax(min(100%,16rem),1fr))}
dl>div {min-width:0}
dd {font-size:1.25rem; line-height:var(--leading-value); font-weight:var(--weight-title); margin-top:var(--space-1); letter-spacing:-.02em}
#month {color:var(--accent)}
small {display:block; margin-top:var(--space-1); font-weight:400; line-height:var(--leading-body); letter-spacing:normal}
#billingSummary {margin-top:var(--space-3)}
#billingPeriod {color:var(--muted); font:inherit; font-size:var(--text-sm); font-weight:var(--weight-label); margin:0}
#amounts {display:flex; flex-wrap:wrap; gap:0 var(--space-4); color:inherit}
#amounts :empty {display:none}
#balance {font-weight:var(--weight-title)}
#chart {border-top:var(--divider); margin-top:var(--space-4); padding-top:var(--space-4)}
button,select {font:inherit; min-width:0; max-width:100%; min-height:44px; border-radius:var(--radius-control)}
select {
  height:max(44px,2.75rem);
  border:var(--control-frame);
  background:var(--surface);
  color:var(--text);
  padding:var(--space-2) var(--space-3);
}
button,summary {font-size:var(--text-sm); font-weight:var(--weight-action); cursor:pointer}
button {border:1px solid transparent; padding:var(--space-2) var(--space-4); color:var(--accent); background:none}
#retry {padding-inline:0; text-decoration:underline; text-underline-offset:.2em}
@container report (max-width:19rem) {
  ha-card {padding:var(--space-3)}
  dl {grid-template-columns:1fr}
}
@container report (min-width:33rem) {
  dd {font-size:var(--text-amount)}
  ha-card {padding:var(--space-5)}
}
/* Keep the user's text size and give long headings the icon's space. */
@container report (max-width:13rem) {
  ha-card {padding-inline:var(--space-1)}
  header ha-icon {display:none}
  h2 {hyphens:auto}
}
@container months (max-width:6.25rem) {
  #chart #bars button {grid-column:span 6}
}

.view-label {display:flex; align-items:center; flex-wrap:wrap; gap:var(--space-2); font-size:var(--text-sm)}
#view {font-size:var(--text-base)}
#tip:not(:empty), #analysis, #method p + p {margin-top:var(--space-3)}
#analysis {display:grid; grid-template-columns:minmax(0,1fr); gap:var(--space-3); font-size:var(--text-sm)}
.comparison-row > div {display:flex; margin-bottom:var(--space-1); flex-wrap:wrap; justify-content:space-between; gap:var(--space-1) var(--space-2)}
.comparison-bar {display:block; height:.625rem; background:var(--chart-actual); min-width:1px}
.series-adjusted .comparison-bar {background:transparent; border:2px solid var(--chart-actual)}
.series-prior .comparison-bar {background:var(--chart-prior)}
.comparison-row .empty {min-width:.625rem; border:2px solid currentColor; border-radius:50%; background:none}
@media (forced-colors:active) {
  .comparison-row .comparison-bar {forced-color-adjust:none; background:CanvasText}
  .series-adjusted .comparison-bar, .comparison-row .empty {background:Canvas; border-color:CanvasText}
  .series-prior .comparison-bar:not(.empty) {background:Canvas; border:2px dashed CanvasText}
}
@container chart (min-width:36rem) {
  .view-label {display:block; margin-inline-start:auto; margin-inline-end:var(--space-1)}
  #view {display:block; margin-top:var(--space-1)}
  .comparison-row > div {justify-content:start; column-gap:var(--space-3)}
  #method p {max-width:70ch}
}
#method a {color:var(--accent); text-underline-offset:.2em}

#chart {
  display: block;
  container: chart / inline-size;
  font-variant-numeric: tabular-nums;
  min-width: 0;
  overflow-wrap: anywhere;
}
.chart-heading, .chart-legend, .chart-totals, #chart .key {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: var(--space-2);
}
.chart-heading { justify-content: space-between }
.chart-years:not([hidden]) {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: var(--space-3);
  width: min(100%, 16rem);
}
.chart-years label { font-size: var(--text-sm); min-width: 0 }
.chart-years select {
  display: block;
  width: 100%;
  min-height: 44px;
  margin-top: .25rem;
  font-size: 1rem;
}
.chart-comparison {
  margin-top: var(--space-3);
  text-wrap: pretty;
  color: var(--muted);
  font-size: var(--text-sm);
}
.chart-range { white-space: nowrap }
.chart-totals {
  margin-top: var(--space-2);
  column-gap: var(--space-4);
  color: var(--text, inherit);
}
.chart-totals strong { font-size: inherit }
.chart-totals .sample { flex: none }
@container chart (max-width: 30rem) {
  .chart-years:not([hidden]) { width: 100% }
  .chart-totals { column-gap: var(--space-3) }
}
@container chart (max-width: 14rem) {
  .chart-years:not([hidden]) { grid-template-columns: minmax(0, 1fr) }
}

.chart-legend {
  margin-block: var(--space-2) var(--space-3);
  column-gap: var(--space-4);
  color: var(--muted);
  font-size: var(--text-sm);
}
#chart .key { gap: 6px; flex-wrap: nowrap; font-size: inherit; color: inherit }
#chart .sample { display: inline-grid; place-items: center; width: 14px; height: 14px }
#chart .actual, #chart .prior, #chart .forecast {
  --ink-series: var(--chart-actual);
  background: var(--ink-series);
  border-radius: 2px 2px 0 0;
}
#chart .prior { --ink-series: var(--chart-prior) }
#chart .sample.prior { width: 8px }
#chart .forecast {
  --ink-series: var(--chart-forecast);
  background: repeating-linear-gradient(-45deg, var(--ink-series) 0 2px, var(--soft) 2px 5px);
  box-shadow: inset 0 0 0 1px var(--ink-series);
}
#chart .forecast.prior { --ink-series: var(--chart-prior) }
.chart-plot {
  padding-inline-end: .5rem;
  --plot-height: 14rem;
  display: grid;
  grid-template-columns: max-content minmax(0, 1fr);
  column-gap: var(--space-2);
  padding-block: 2.25rem 0;
}
.chart-axis {
  min-width: 2rem;
  position: relative;
  height: var(--plot-height);
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  text-align: right;
}
#chart .tick, #chart .unit, #bars .month-label {
  color: var(--muted);
  font-size: var(--text-sm);
  font-weight: 450;
}
.chart-axis .unit { position: absolute; bottom: calc(100% + .875rem); right: 0 }
.chart-axis .tick { position: relative; line-height: 0 }
.chart-axis .tick::after {
  content: "";
  position: absolute;
  left: calc(100% + var(--space-2));
  top: 0;
  width: calc(100cqi - 100% - var(--space-2) - .5rem);
  border-top: 1px solid var(--line);
}
.chart-axis .tick:last-child::after { border-color: var(--control-border) }
#bars {
  container: months / inline-size;
  display: grid;
  grid-template-columns: repeat(12, minmax(0, 1fr));
  gap: 0;
  margin: 0;
}
#bars button {
  position: relative;
  display: block;
  background: transparent;
  color: inherit;
  width: 100%;
  min-width: 0;
  padding: 0;
  border: 0;
  border-radius: 0;
  outline-offset: -2px;
}
#bars button.selected {
  background: color-mix(in srgb, var(--accent) 9%, transparent);
}
#bars button:focus-visible { outline: 2px solid var(--focus) }
#bars .pair {
  display: flex;
  justify-content: center;
  align-items: end;
  gap: clamp(1px, .42cqi, 5px);
  height: var(--plot-height);
}
#bars .column {
  display: grid;
  place-items: center;
  position: relative;
  width: 40%;
  max-width: 36px;
}
#bars .column.prior { width: 23%; max-width: 20px }
#chart :is(.zero,.missing,.open)::after {
  content: "";
  display: block;
  box-sizing: border-box;
  width: 8px;
  height: 8px;
  color: var(--ink-series, var(--muted));
}
#bars :is(.zero,.missing,.open)::after {
  position: absolute;
  width: min(9px, 100%);
  height: auto;
  aspect-ratio: 1;
  background: var(--surface);
}
/* The triangle marks presence. It does not change the scaled column height. */
#chart .sample:is(.small-value,.zero) { background: none; box-shadow: none }
#chart .small-value::after {
  content: "";
  width: min(9px, 100%);
  height: 7px;
  background: var(--ink-series);
  clip-path: polygon(50% 0, 100% 100%, 0 100%);
}
#bars .small-value::after { position: absolute; bottom: 0 }
#chart .small-value.forecast::after { clip-path: polygon(0 0, 100% 0, 50% 100%) }
#chart .zero::after { border: 2px solid currentColor; border-radius: 50% }
#chart .forecast.zero::after { border-style: dashed }
#chart .sample.zero::after { width: 12px; height: 12px }
#chart .missing::after {
  background: linear-gradient(45deg, transparent 40%, currentColor 40% 60%, transparent 60%),
              linear-gradient(-45deg, transparent 40%, currentColor 40% 60%, transparent 60%);
}
#chart .open::after { height: 2px; background: currentColor }
#bars .month-label {
  grid-template-columns: max-content;
  justify-content: center;
  display: grid;
  place-items: center;
  height: 2.25rem;
  padding-top: .25rem;
}
#bars .selected .month-label { color: var(--accent); font-weight: 700 }
#bars button[aria-current=true] .month-label {
  text-decoration: underline;
  text-underline-offset: .2em;
}
.chart-reader, #chart [role=tooltip]:not([hidden]) {
  display: flex;
  justify-content: center;
  align-items: center;
  gap: var(--space-4);
}
.chart-reader {
  margin-top: var(--space-2);
  padding-block: var(--space-2);
  min-height: 3rem;
  text-align: center;
  font-size: var(--text-sm);
  overflow-wrap: anywhere;
}
#chart [role=tooltip] { flex-wrap: wrap; row-gap: 0 }
#chart [role=tooltip] strong { font-size: inherit }
#chart [role=tooltip] span { color: inherit; font-size: inherit }
#chart .chart-reader button {
  display: none;
  padding: 0;
  align-items: center;
  justify-content: center;
  min-width: 44px;
  min-height: 44px;
  color: var(--accent);
  background: transparent;
}
#chart .chart-reader button:is(:hover,:active) { background: var(--soft) }
#chart .chart-reader svg { margin: 0 }
#chart details { padding: 0; border-top: 1px solid var(--line); margin-top: var(--space-2) }
#chart summary { color: var(--accent); min-height: 44px; padding-block: var(--space-3) }
#chart table {
  width: 100%;
  border-collapse: collapse;
  table-layout: fixed;
  font-size: var(--text-sm);
  overflow-wrap: anywhere;
}
#chart :is(th,td) {
  padding: var(--space-2) 2px;
  text-align: right;
  border-bottom: 1px solid var(--line);
}
#chart th:first-child { width: 30%; text-align: left }
@container chart (max-width: 42rem) {
  .chart-plot { --plot-height: 11rem }
  .chart-reader { justify-content: space-between; gap: 0; min-height: 5.5rem }
  #chart .chart-reader button { display: flex }
  #chart [role=tooltip]:not([hidden]) { flex-direction: column; gap: 0 }
  .chart-legend { column-gap: var(--space-3) }
}
/* Keep each pair connected to its button while giving the label a wider
   touch target than a single column. Alternate rows never share a target. */
@container months (max-width: 27rem) or (width < 528px) {
  #bars button {
    --offset: calc(var(--plot-height) + var(--space-2));
    justify-self: center;
    max-width: none;
    width: clamp(24px, 16.66cqi, max(44px, 2rem));
    height: max(44px, 1.75rem);
    align-self: start;
    margin-top: var(--offset);
  }
  #bars button:nth-of-type(even) { --offset: calc(var(--plot-height) + var(--space-2) + max(44px, 1.75rem)) }
  #bars .month-label { padding: 0; height: 100% }
  #bars .pair {
    position: absolute;
    top: calc(-1 * var(--offset));
    left: calc(50% - 100cqi / 24);
    width: calc(100cqi / 12);
  }
  #bars .selected .pair { background: color-mix(in srgb, var(--accent) 9%, transparent) }
  #bars .column { width: 46% }
  #bars .column.prior { width: 28% }
}

.month-prompt { display: none }

/* When even staggered labels collide, switch to a chronological month
   keypad. Keep each bar attached to the same button and scale. */
@container chart (max-width: 16rem) or (width < 318px) {
  #bars { position: relative; padding-top: calc(var(--plot-height) + var(--space-2)) }
  .month-prompt {
    display: block;
    grid-column: 1 / -1;
    color: var(--muted);
    font-size: var(--text-sm);
    margin-block: var(--space-2);
  }
  #bars .selected .pair {
    outline: 2px solid var(--focus);
    outline-offset: -1px;
  }
  #bars button {
    position: static;
    grid-column: span 3;
    width: 100%;
    height: max(44px, 1.75rem);
    margin-top: 0;
    filter: none;
  }
  #bars .pair {
    top: 0;
    left: calc(var(--month-index) * 100% / 12);
    width: calc(100% / 12);
  }
}

@media (forced-colors: active) {
  /* Only the data marks need their fills and patterns preserved. */
  #chart :is(.sample,.column) {
    forced-color-adjust: none;
    --ink-series: CanvasText;
    --chart-prior: CanvasText;
    --soft: Canvas;
    --surface: Canvas;
    color: CanvasText;
  }
  #chart :is(.sample,.column).prior.actual {
    background: Canvas;
    box-shadow: inset 0 0 0 1px CanvasText;
  }
  #chart .sample.prior {
    background: Canvas;
    box-shadow: inset 0 0 0 1px CanvasText;
  }
  #bars .selected .month-label { color: CanvasText }
}
@container chart (max-width: 13rem) {
  #bars button { grid-column: span 4 }
}
/* Give the month its own line so the two years stay aligned at text zoom. */
@container chart (max-width: 21rem) {
  #chart table, #chart thead, #chart tbody { display: block }
  #chart tr { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)) }
  #chart th:first-child { grid-column: 1 / -1; width: auto; border: 0; padding-bottom: 0 }
  #chart :is(th,td):not(:first-child) { padding-top: 0 }
}
`

// Isolate the shared chart from other cards on the same dashboard.
const drawChart = ((window) => {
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
return window.renderConsumptionChart
})({})

const heatingAnalysis = ((window) => {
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
return window.heatingAnalysis
})({})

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
