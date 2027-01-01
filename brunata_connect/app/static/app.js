'use strict'

const el = id => document.getElementById(id)
function show(id, text) {
  if (el(id).textContent !== text) el(id).textContent = text
}
function fmt(n) {
  // Match chart quantities even when three decimal places would display zero.
  const options = n > 0 && n < 0.01
    ? {maximumSignificantDigits:3, notation:n < 0.00001 ? 'scientific' : 'standard'}
    : {maximumFractionDigits:3}
  return n.toLocaleString('de-DE', options)
}
const energy = n => n == null ? '–' : fmt(n) + ' kWh'
const money = n => n == null ? '–' : Number(n).toLocaleString('de-DE', {style:'currency', currency:'EUR'})
const month = m => new Date(m + '-01T12:00:00').toLocaleDateString('de-DE', {month:'long', year:'numeric'})

const theme = el('theme')
const system = matchMedia('(prefers-color-scheme: dark)')
function applyTheme() {
  let scheme = theme.value
  if (scheme === 'auto') {
    scheme = system.matches ? 'dark' : 'light'
    try {
      if (parent !== window) {
        const root = parent.document.documentElement
        const ha = parent.document.querySelector('home-assistant') || root
        const style = parent.getComputedStyle(ha)
        const mode = style.colorScheme
        const background = style.getPropertyValue('--primary-background-color').trim()
        if (['light', 'dark'].includes(mode)) scheme = mode
        else if (/^#[0-9a-f]{6}$/i.test(background)) {
          const [r,g,b] = background.slice(1).match(/../g).map(c => parseInt(c,16))
          scheme = (r*299 + g*587 + b*114) < 128000 ? 'dark' : 'light'
        }
      }
    } catch { /* Ingress may isolate the parent frame. */ }
  }
  document.documentElement.dataset.scheme = scheme
}
try {
  const saved = localStorage.getItem('brunata-theme')
  if (['light','dark'].includes(saved)) theme.value = saved
} catch { /* Private browsing may disable storage. */ }
try {
  if (parent !== window) {
    const observer = new MutationObserver(applyTheme)
    for (const host of parent.document.querySelectorAll('html, home-assistant')) {
      observer.observe(host, {attributes:true, attributeFilter:['class','style']})
    }
  }
} catch { /* Isolated frames use the browser preference. */ }
theme.onchange = () => {
  applyTheme()
  try { localStorage.setItem('brunata-theme', theme.value) } catch {}
}
system.addEventListener('change', applyTheme)
applyTheme()

let state, poll, pendingRead, writing = false, testing = false
function updateForecast() {
  weather.compare(state)
  el('forecast').hidden = el('chartyear')?.value !== String(state.data?.year)
}
el('chart').addEventListener('change', updateForecast)
function chart() {
  if (!state?.data || el('overview').hidden) return
  window.renderConsumptionChart(el('chart'), state)
  updateForecast()
}
function navigate(settings, focus) {
  el('overview').hidden = settings
  el('settings').hidden = !settings
  el('openErrors').hidden = settings || !(state?.sync_error || state?.blocked)
  el('overviewNav').setAttribute('aria-current', settings ? 'false' : 'page')
  el('settingsNav').setAttribute('aria-current', settings ? 'page' : 'false')
  chart()
  window.scrollTo(0, 0)
  if (focus) {
    const target = el(focus)
    const panel = target.closest('#settings > details')
    if (panel) panel.open = true
    if (target.disabled && panel) panel.querySelector('summary').focus()
    else target.focus()
  }
}
el('settingsNav').onclick = () => navigate(true)
el('overviewNav').onclick = () => navigate(false)
el('fixLogin').onclick = el('setup').onclick = () => navigate(true, 'email')
el('setPrice').onclick = () => {
  const hasChanges = Object.keys(state.tariff_changes).length > 0
  navigate(true, hasChanges ? 'changeHeading' : 'price_ct')
}
el('openErrors').onclick = () => {
  el('errorLog').open = true
  navigate(true, 'errorHeading')
}
function deviceTarget() {
  if (el('deviceActions').contains(el('integrations')) && !el('integrations').hidden) return 'integrations'
  if (el('discover').hidden || el('discover').disabled) return 'deviceState'
  return 'discover'
}
el('openDevice').onclick = () => navigate(true, deviceTarget())
el('retry').onclick = () => request()

function renderReport(s) {
  const d = s.data
  el('report').hidden = !d
  el('empty').hidden = !!d
  el('setup').hidden = !!s.email
  show('emptyHint', s.email ? 'Importiere den Verlauf aus dem Portal. Das kann einige Minuten dauern.' :
    'Speichere zuerst deinen Zugang für BRUNATA Köln/Hürth.')
  if (!d) return
  show('period', month(d.last_month_period))
  show('month', energy(d.last_month))
  show('monthCost', s.cost_month_eur != null ? 'ca. ' + money(s.cost_month_eur) : '')
  show('missing', d.last_month_period < s.target ? 'Für ' + month(s.target) + ' fehlt noch der Messwert.' : '')
  const end = month(d.last_month_period).split(' ')[0]
  const shortEnd = new Date(d.last_month_period + '-01T12:00:00').toLocaleDateString('de-DE', {month:'short'})
  const period = end === 'Januar' ? end : 'Jan.–' + shortEnd
  show('year', period + ' ' + d.year)
  show('comparison', 'Zu ' + period + ' ' + (d.year - 1))
  show('costPeriod', 'Kosten ' + period + ' ' + d.year)
  el('estimate').hidden = s.cost_ytd_eur == null
  show('total', energy(d.year_to_date))
  show('coverage', d.year_to_date == null ? 'Monatswerte fehlen' : 'Seit Jahresbeginn')
  show('change', window.heatingAnalysis.yearChange(d) ?? '–')
  show('prior', d.prior_year_same_period == null ? 'Vergleich unvollständig' :
    'Vorjahr ' + energy(d.prior_year_same_period))
  show('cost', money(s.cost_ytd_eur))
  show('setPrice', s.tariff || Object.keys(s.tariff_changes).length ? 'Tarif ändern' : 'Tarif einrichten')
  renderBilling(s.billing)
  const wide = ['month', 'total', 'cost', 'change'].some(id => el(id).textContent.length > 12)
  document.querySelector('.summary').classList.toggle('wide', wide)
  show('forecast', end === 'Dezember' ? '' : d.forecast_year == null ?
    'Jahresprognose nicht verfügbar. Für einzelne Monate fehlen Werte.' :
    'Jahresprognose ' + d.year + ' · ' + energy(d.forecast_year))
}

function syncSummary(result) {
  const changes = []
  if (result.new.length) changes.push(result.new.length === 1 ?
    'Neu für ' + month(result.new[0]) : result.new.length + ' neue Monatswerte')
  if (result.corrected.length) changes.push(result.corrected.length === 1 ?
    month(result.corrected[0]) + ' korrigiert' : result.corrected.length + ' Monatswerte korrigiert')
  return changes.join(' · ') || 'Monatswerte unverändert'
}

function renderDevice(s) {
  const status = s.device_state
  const setup = s.setup === 'sensors'
  const retry = s.last && (status === 'idle' || status === 'error')
  el('discover').hidden = !retry
  el('finishSetup').hidden = !setup
  const help = el('deviceHelp')
  help.hidden = !retry && status !== 'ready'
  if (help.hidden) help.open = false
  // Only offer a second Home Assistant tab as a fallback during setup.
  const link = el('integrations')
  const fallback = setup || retry
  const anchor = el(fallback ? 'install' : 'finishSetup')
  if (link.parentElement !== anchor.parentElement) anchor.before(link)
  link.hidden = fallback ? help.hidden : status !== 'connected' && status !== 'ready'
  const messages = {
    idle:s.last ? 'Starte die Verbindung, um deine Sensoren in Home Assistant einzurichten.' :
      'Nach dem ersten Import kannst du die Sensoren einrichten.',
    connecting:'Verbindung mit Home Assistant läuft …',
    ready:setup ? 'Wechsle zurück zum Einrichtungsdialog von Home Assistant und wähle dort deine Sensoren aus.' :
      'Öffne „Geräte & Dienste“ und wähle bei BRUNATA Connect deine Sensoren aus.',
    connected:'Home Assistant ist verbunden. Über „Konfigurieren“ bei BRUNATA Connect kannst du die Sensoren ändern.',
    error:'Die Verbindung zu Home Assistant ist fehlgeschlagen. Prüfe, ob die Integration installiert ist, und versuche es erneut.'
  }
  show('deviceState', status === 'idle' && s.busy ?
    'Du kannst die Verbindung nach dem Abruf starten.' : messages[status])
  el('deviceState').classList.toggle('error', status === 'error')
  show('discover', status === 'error' ? 'Erneut verbinden' : 'Verbindung starten')
  el('cardHint').hidden = status !== 'connected' || setup
  el('openDevice').hidden = !s.last
  show('openDevice', status === 'connected' ? 'Sensoren verwalten' : 'Sensoren einrichten')
  show('importResult', setup && s.data ?
    'Verlauf importiert. Letzter Messwert im ' + month(s.data.last_month_period) + ' · ' + energy(s.data.last_month) : '')
}

let editingLogin = false
function renderSetup(s, prev, action) {
  if (s.setup !== 'import' || action === 'setup' || s.busy) editingLogin = false
  const stage = editingLogin ? 'login' : s.setup
  const wizard = stage !== 'done'
  const sensors = stage === 'sensors'
  el('step').hidden = !wizard
  show('step', sensors ? 'Schritt 2 von 2' : 'Schritt 1 von 2')
  document.querySelector('nav').hidden = wizard
  document.querySelector('main').classList.toggle('wizard', wizard)
  for (const panel of document.querySelectorAll('#settings > details')) {
    const current = stage === 'login' && panel.contains(el('access')) ||
      sensors && panel.contains(el('sensors'))
    panel.hidden = wizard && !current
    if (wizard || prev?.setup !== s.setup) panel.open = !!current
  }
  el('access').hidden = wizard && stage !== 'login'
  el('sensors').hidden = wizard && !sensors
  show('settingsTitle', {
    login:'Portalzugang einrichten', import:'Verlauf importieren',
    sensors:'Sensoren für Home Assistant', done:'Einstellungen'
  }[stage])
  el('importPanel').hidden = stage !== 'import'
  el('retryImport').hidden = el('editLogin').hidden = s.busy
  show('importStatus', s.busy ?
    'Der Import kann einige Minuten dauern. Ist der Tab mit dem Home-Assistant-Dialog offen, wählst du dort deine Sensoren aus.' :
    s.sync_error || 'Der Import wurde unterbrochen. Versuche es erneut.')
  el('importStatus').classList.toggle('error', !s.busy)
  el('loginIntro').hidden = !wizard
  el('loginSettings').hidden = el('test').hidden = wizard
  show('save', wizard ? 'Anmelden und importieren' : 'Speichern')
  el('delete').hidden = wizard || !s.email
  if (!prev || prev.setup !== s.setup || ['reset', 'edit', 'setup'].includes(action)) {
    const focus = action === 'edit' ? 'email' : s.blocked && wizard ? 'password' :
      !prev ? null : wizard ? 'settingsTitle' : 'reportTitle'
    const partial = !wizard && !s.email && !s.data
    navigate(wizard || partial, partial ? 'email' : focus)
  }
}

function passwordPolicy() {
  const configured = state?.setup === 'done'
  const keep = configured && !state.blocked && state.email && state.email === el('email').value.trim()
  el('password').required = !keep
  show('pwHint', configured && state.blocked ? 'Gib dein Passwort erneut ein und speichere den Zugang.' :
    keep ? 'Leer lassen, um das gespeicherte Passwort zu behalten.' : '')
}
el('email').oninput = passwordPolicy

function updateButtons() {
  for (const button of document.querySelectorAll('form:not(#csv) button, #discover, #retryImport, #editLogin, #finishSetup, #manual, #history')) {
    button.disabled = !state || state.busy || writing
  }
  weather.buttons()
  for (const id of ['email', 'password']) el(id).readOnly = state?.setup !== 'done' && writing
  for (const id of ['changeYear','changeMonth','paymentYear']) el(id).disabled = writing
  for (const button of el('changeList').querySelectorAll('button')) button.disabled = writing
  const canFetch = state?.email && !state.blocked
  el('history').hidden = !canFetch
  el('manual').hidden = !canFetch || !state.data || state.needs_repair
}

const pricePatterns = {
  price_ct:/^[0-9]{1,6}([.,][0-9]{1,4})?$/,
  base_eur:/^[0-9]{1,6}([.,][0-9]{1,2})?$/
}
const prices = Object.keys(pricePatterns)
function matchesTariff(tariff) {
  return prices.every(id => {
    const value = el(id).value.trim().replace(',', '.')
    if (!tariff) return value === ''
    // Incomplete decimals are still drafts, even if Number would coerce them.
    return pricePatterns[id].test(value) && Number(value) === Number(tariff[id])
  })
}

// The shared tariff can still differ after correcting an invalid field.
let tariffNotice = ''
// Keep the full original pair of prices, including the field the user didn't edit.
let tariffExpected, changeExpected
function showTariffNotice(text) {
  tariffNotice = text
  feedback('tariff', text)
}

el('tariff').addEventListener('input', () => {
  if (matchesTariff(state.tariff)) {
    tariffExpected = state.tariff
    showTariffNotice('')
  }
})

function updateTariff(previous, current, local) {
  if (!local) {
    if (prices.every(id => previous?.[id] === current?.[id])) return
    if (!matchesTariff(previous)) {
      const change = current ? 'Tarif geändert. Gespeichert sind ' + tariffDescription(current) + '.' :
        'Der gespeicherte Tarif wurde entfernt.'
      const matches = matchesTariff(current)
      if (matches) tariffExpected = current
      showTariffNotice(matches ? '' : change + ' Dein Entwurf bleibt erhalten.')
      return
    }
  }
  tariffExpected = current
  clearValidation(el('tariff'))
  showTariffNotice('')
  for (const id of prices) el(id).value = current?.[id].replace('.', ',') ?? ''
}

const monthNames = 'Januar Februar März April Mai Juni Juli August September Oktober November Dezember'.split(' ')
const monthNumber = i => String(i + 1).padStart(2, '0')
const decimal = value => value?.replace('.', ',') ?? ''

function missingPeriods(months) {
  const ranges = []
  for (let i = 0; i < months.length; i++) {
    const first = Number(months[i].slice(-2))
    while (i + 1 < months.length && Number(months[i + 1].slice(-2)) === Number(months[i].slice(-2)) + 1) i++
    const last = Number(months[i].slice(-2))
    ranges.push(monthNames[first - 1] + (first === last ? '' : '–' + monthNames[last - 1]))
  }
  return ranges.join(', ')
}

function renderBilling(billing) {
  el('billingSummary').hidden = !billing
  if (!billing) return
  const {start, end, paid_eur, balance_eur, missing_readings, missing_tariffs, missing_payments} = billing
  show('billingPeriod', 'Abschläge · ' + (start === end ? '' : 'Januar–') + month(end))
  show('paidAmount', paid_eur == null ? '' : 'Gezahlt ' + money(paid_eur))
  const due = Number(balance_eur)
  show('balance', balance_eur == null ? '' : due === 0 ? 'Ausgeglichen' :
    (due > 0 ? 'Nachzahlung' : 'Guthaben') + ' ca. ' + money(Math.abs(due)))
  const gaps = []
  if (missing_readings.length) gaps.push('Messwerte fehlen für ' + missingPeriods(missing_readings))
  if (missing_tariffs.length) gaps.push('Tarif fehlt für ' + missingPeriods(missing_tariffs))
  if (missing_payments.length) gaps.push('Abschläge fehlen für ' + missingPeriods(missing_payments))
  show('billingGaps', gaps.join(' · '))
  show('openPayments', missing_payments.length ? 'Abschläge erfassen' : 'Abschläge ändern')
}

for (const select of [el('changeYear'), el('paymentYear')]) {
  for (let year = 2099; year >= 2000; year--) select.add(new Option(year, year))
}
const paymentInputs = monthNames.map((name, i) => {
  el('changeMonth').add(new Option(name, monthNumber(i)))
  const label = document.createElement('label')
  const field = document.createElement('input')
  field.id = 'payment' + monthNumber(i)
  field.inputMode = 'decimal'
  field.autocomplete = 'off'
  const note = document.createElement('small')
  note.id = field.id + 'Saved'
  label.append(name + ' (€)', field, note)
  el('paymentFields').append(label)
  return field
})

let changeDate, paymentYear
function setChangeDate(date) {
  changeDate = date
  el('changeYear').value = date.slice(0, 4)
  el('changeMonth').value = date.slice(-2)
}
function changeValues() {
  return {price_ct:el('changePrice').value.trim(), base_eur:el('changeBase').value.trim()}
}
function changeEdited(saved) {
  const draft = changeValues()
  return prices.some(key => saved ? !pricePatterns[key].test(draft[key]) ||
    Number(draft[key].replace(',', '.')) !== Number(saved[key]) : draft[key] !== '')
}
el('tariffChange').addEventListener('input', event => {
  if (event.target.tagName !== 'INPUT') return
  const saved = state.tariff_changes[changeDate]
  if (!changeEdited(saved)) {
    changeExpected = saved ?? null
    feedback('tariffChange','')
  }
})
function selectChange(date) {
  if (date !== changeDate && changeEdited(state.tariff_changes[changeDate]) &&
      !confirm('Ungespeicherte Preise verwerfen und den Monat wechseln?')) {
    setChangeDate(changeDate)
    return
  }
  if (date !== changeDate) {
    setChangeDate(date)
    removalErrors.delete('tariffChange')
    updateChange(null, true)
  }
}
function tariffDescription(tariff) {
  return decimal(tariff.price_ct) + ' ct/kWh · ' + money(tariff.base_eur) + ' pro Monat'
}
function updateChange(previous, load, preserve = false) {
  const changes = state.tariff_changes
  const current = changes[changeDate]
  const before = previous?.[changeDate]
  const list = el('changeList')
  const period = state.billing?.end ?? ''
  if (load || list.dataset.period !== period || JSON.stringify(previous) !== JSON.stringify(changes)) {
    list.dataset.period = period
    const dates = Object.keys(changes).sort().reverse()
    const active = dates.find(date => date <= period)
    const first = dates.at(-1)
    if (first) {
      const [year, number] = first.split('-').map(Number)
      const end = new Date(year, number - 2, 1).toLocaleDateString('de-DE', {month:'long',year:'numeric'})
      show('baseValidity', 'Gültig bis einschließlich ' + end + '.')
    } else {
      show('baseValidity', 'Diese Preise gelten bis zum ersten Tarifwechsel.')
    }
    list.replaceChildren(...dates.map(date => {
      const button = document.createElement('button')
      button.type = 'button'
      button.className = 'link'
      if (date === changeDate) button.setAttribute('aria-current','true')
      const detail = document.createElement('span')
      detail.textContent = tariffDescription(changes[date])
      button.append('Ab ' + month(date), detail)
      if (date === active) {
        const note = document.createElement('strong')
        note.textContent = 'Gilt für ' + month(period)
        button.append(note)
      }
      button.onclick = () => {
        selectChange(date)
        el('changePrice').focus()
      }
      return button
    }))
  }
  el('removeChange').hidden = !current
  if (load || !changeEdited(current)) changeExpected = current ?? null
  if (preserve) return
  if (!load && JSON.stringify(before) === JSON.stringify(current)) return
  if (!load && changeEdited(before)) {
    feedback('tariffChange', changeEdited(current) ? 'Tarifwechsel geändert. Dein Entwurf bleibt erhalten. ' +
      (current ? 'Gespeichert sind ' + tariffDescription(current) + '.' : 'Der Wechsel wurde entfernt.') : '')
    return
  }
  changeExpected = current ?? null
  clearValidation(el('tariffChange'))
  feedback('tariffChange','')
  el('changePrice').value = decimal(current?.price_ct)
  el('changeBase').value = decimal(current?.base_eur)
}
el('changeYear').onchange = el('changeMonth').onchange = () => {
  selectChange(el('changeYear').value + '-' + el('changeMonth').value)
}

const paymentAmount = field => field.value.trim().replace(',', '.') || null
// A poll may update the report while the user is still editing an older value.
const paymentBases = new Map()
const pendingPayments = new Set()
function paymentChanges() {
  const changes = []
  paymentInputs.forEach((field, i) => {
    const key = paymentYear + '-' + monthNumber(i)
    const amount = paymentAmount(field)
    if ((state.payments[key] ?? null) !== amount) {
      changes.push({month:key, amount_eur:amount, expected:paymentBases.get(key)})
    }
  })
  return changes
}

function updatePayments(previous, load, submitted) {
  if (load) {
    paymentBases.clear()
    clearValidation(el('payments'))
    feedback('payments','')
  }
  paymentInputs.forEach((field, i) => {
    const key = paymentYear + '-' + monthNumber(i)
    const stored = state.payments[key] ?? null
    const before = previous?.[key] ?? null
    // Rebase only the submitted month after its own save or 409 refresh.
    if (submitted === key) paymentBases.set(key, stored)
    if (!load && before === stored) return
    const amount = paymentAmount(field)
    const note = field.id + 'Saved'
    const untouched = submitted !== key && !pendingPayments.has(key) && amount === before
    if (load || amount === stored || untouched) {
      paymentBases.set(key, stored)
      field.value = decimal(stored)
      show(note,'')
    } else {
      show(note, stored == null ? 'Eintrag entfernt' : 'Gespeichert ' + money(stored))
    }
  })
}

function selectPaymentYear(year) {
  if (year === paymentYear) return
  if (paymentChanges().length && !confirm('Ungespeicherte Abschläge verwerfen und das Jahr wechseln?')) {
    el('paymentYear').value = paymentYear
    return
  }
  paymentYear = year
  el('paymentYear').value = year
  updatePayments(null, true)
}
el('paymentYear').onchange = () => selectPaymentYear(el('paymentYear').value)

function updateBillingForms(prev, init, action, edited, submitted) {
  if (init) {
    const period = state.billing?.end ?? state.target
    setChangeDate(period)
    paymentYear = period.slice(0, 4)
    el('paymentYear').value = paymentYear
  }
  const changed = action === 'tariff_change'
  updateChange(prev?.tariff_changes, init || changed, changed && edited)
  updatePayments(prev?.payments, init, submitted)
}

el('openChange').onclick = () => el('changeHeading').focus()
el('openPayments').onclick = () => {
  selectPaymentYear(state.billing.end.slice(0, 4))
  navigate(true, 'paymentHeading')
}
el('toReport').onclick = () => navigate(false, 'reportTitle')

function displayDate(zone) {
  const format = timeZone => new Intl.DateTimeFormat('de-DE', {
    timeZone, dateStyle:'medium', timeStyle:'short'
  })
  let formatter
  try {
    formatter = format(zone)
  } catch (error) {
    // The browser may not support every time zone available to the scheduler.
    if (!(error instanceof RangeError)) throw error
    formatter = format('UTC')
    return time => formatter.format(new Date(time)) + ' · UTC'
  }
  return (time, label = false) => formatter.format(new Date(time)) + (label ? ' · ' + zone : '')
}

function render(s, action, edited, submitted) {
  const prev = state
  const init = !prev || action === 'reset'
  state = s
  el('overviewNav').disabled = el('settingsNav').disabled = false
  const date = displayDate(s.settings.zone)
  if (init || prev.setup !== s.setup || ['delete','save','setup'].includes(action)) {
    if (!edited) {
      el('email').value = s.email
      el('password').value = ''
    }
  }
  passwordPolicy()
  if (init) {
    clearValidation(el('schedule'))
    for (const [k,v] of Object.entries(s.settings)) el(k)[k === 'enabled' ? 'checked' : 'value'] = v
  }
  if (action === 'tariff' && edited) {
    tariffExpected = s.tariff
    tariffNotice = ''
  } else {
    updateTariff(prev?.tariff, s.tariff, init || action === 'tariff')
  }
  el('removePrice').hidden = !s.tariff
  updateBillingForms(prev, init, action, edited, submitted)
  el('reset').hidden = !s.can_reset
  const failed = s.sync_error || s.blocked
  const label = failed ? 'Letzter erfolgreicher Abruf ' : 'Letzter Abruf '
  show('last', s.last ? label + date(s.last) : 'Noch kein erfolgreicher Abruf')
  el('openErrors').hidden = !failed || !el('settings').hidden
  const reason = {regular:'Monatsabruf', check:'Kontrolle auf fehlende Werte', retry:'Wiederholung'}
  show('next', s.next ? reason[s.next_reason] + ' am ' + date(s.next, true) :
    s.blocked ? 'Automatik gesperrt' : !s.email ? 'Kein Portalzugang' : 'Automatik deaktiviert')
  show('syncResult', s.sync_result ? 'Beim letzten erfolgreichen Abruf · ' + syncSummary(s.sync_result) : '')
  const gaps = s.missing_months.filter(m => m !== s.target)
  show('gaps', !gaps.length ? '' : 'Frühere Lücken · ' + gaps.slice(0, 3).map(month).join(', ') +
    (gaps.length > 3 ? ' und ' + (gaps.length - 3) + ' weitere' : ''))
  const alerts = []
  if (s.busy) alerts.push('Portal wird gelesen …')
  const loginError = s.sync_error || 'Anmeldung fehlgeschlagen. Prüfe deinen Benutzernamen und dein Passwort.'
  if (s.blocked) alerts.push(loginError, 'Automatik gesperrt.')
  else if (s.sync_error) {
    // Saving clears the block but the last sync error survives until a successful import.
    const previousLogin = s.sync_error.match(/^Anmeldung (?:unterbrochen|fehlgeschlagen)\./)
    alerts.push(previousLogin ? 'Letzter Abruf · ' + previousLogin[0] : s.sync_error)
  }
  if (s.needs_repair && !s.blocked) alerts.push('Monatskorrektur ausstehend. Bitte Verlauf importieren.')
  if (!s.email && s.data) alerts.push('Zugang fehlt. Der gespeicherte Verlauf bleibt verfügbar.')
  if (prev?.busy && !s.busy && !testing && !alerts.length) alerts.push(s.message)
  show('message', s.setup === 'done' ? alerts.join(' ') : s.blocked ? loginError : '')
  el('notice').classList.toggle('error', !!(s.sync_error || s.blocked || s.needs_repair))
  el('fixLogin').hidden = s.setup !== 'done' || !(s.blocked || (!s.email && s.data))
  el('retry').hidden = true
  if (action === 'setup' || action === 'reset') feedback('portal', '')
  if (testing) {
    feedback('portal', s.message)
    testing = s.busy
  }
  if (!prev || prev.settings.zone !== s.settings.zone || JSON.stringify(prev.errors) !== JSON.stringify(s.errors)) {
    el('errors').replaceChildren(...s.errors.map(([t,msg]) => {
      const p = document.createElement('p')
      p.textContent = date(t) + ' · ' + msg
      return p
    }))
    if (!s.errors.length) show('errors','Keine Fehler')
  }
  renderExtras(s, action)
  weather.render(s, action)
  renderReport(s)
  renderDevice(s)
  updateButtons()
  renderSetup(s, prev, action)
  if (!init && prev.setup === s.setup && JSON.stringify([prev.data,prev.forecast_kwh,prev.target]) !==
           JSON.stringify([s.data,s.forecast_kwh,s.target])) chart()
}

// The automatic refresh after a rejected deletion must not erase its explanation.
const removalErrors = new Set()
for (const form of ['tariff', 'tariffChange']) {
  el(form).addEventListener('input', () => {
    if (removalErrors.delete(form)) feedback(form, '')
  })
}
function feedback(form, text, error = false) {
  if (!error && removalErrors.has(form)) return
  const target = el(form).querySelector('[role=status]')
  target.textContent = text
  target.classList.toggle('error', error)
  if (error) target.scrollIntoView({block:'nearest'})
}

// Capture only the controls of the submitted form, never the surrounding page.
function watchDraft(form) {
  const values = Array.from(el(form).querySelectorAll('input, select'), field => {
    const key = field.type === 'checkbox' ? 'checked' : 'value'
    return {field, key, value:field[key]}
  })
  return id => values.some(({field, key, value}) =>
    (!id || field.id === id) && field[key] !== value
  )
}

async function request(action, fields = {}, form) {
  if (writing || (action && (!state || state.busy))) return
  if (action) removalErrors.delete(form)
  if (action === 'reset') removalErrors.clear()
  clearTimeout(poll)
  // A user action supersedes a background read. Never replay a POST.
  pendingRead?.abort()
  const controller = new AbortController()
  pendingRead = action ? null : controller
  writing = !!action
  updateButtons()
  let conflict = false
  const changed = ['save', 'schedule', 'tariff', 'tariff_change', 'delete', 'notifications'].includes(action)
    ? watchDraft(form) : () => false
  const timeout = setTimeout(() => controller.abort('timeout'), 20000)
  try {
    const options = action ? {
      method:'POST', headers:{'Content-Type':'application/json','X-CSRF':state.csrf},
      body:JSON.stringify({action,...fields})
    } : {}
    const response = await fetch('api', {...options,signal:controller.signal})
    if (!response.ok) {
      if ([400,409].includes(response.status)) {
        const problem = await response.text()
        conflict = response.status === 409 && ['tariff','tariff_change','payment'].includes(action)
        if (conflict && fields.tariff === null) {
          removalErrors.add(form)
          const item = action === 'tariff' ? 'Grundtarif' : 'Tarifwechsel ab ' + month(fields.month)
          feedback(form, item + ' wurde nicht entfernt. ' + problem, true)
        } else if (form) feedback(form, problem, true)
        else {
          show('message', problem)
          el('notice').classList.add('error')
        }
        return
      }
      throw Error()
    }
    const s = await response.json()
    if (controller.signal.aborted) return
    if (action === 'test') testing = true
    const edited = changed()
    // Compare the local draft only. Deleting credentials never sends the password.
    if (['save', 'delete'].includes(action) && edited && !changed('password')) {
      el('password').value = ''
    }
    // A conflict refresh acknowledges only the rejected editor, never another draft.
    const reviewed = action ?? fields.review
    if (!action && reviewed === 'tariff') tariffExpected = s.tariff
    if (!action && reviewed === 'tariff_change' && fields.month === changeDate) {
      changeExpected = s.tariff_changes[changeDate] ?? null
    }
    render(s, action, edited, reviewed === 'payment' ? fields.month : undefined)
    if (form && ['save','delete','schedule','tariff','tariff_change','notifications'].includes(action)) {
      const confirmations = {notifications:'Hinweise gespeichert.', save:'Zugangsdaten gespeichert.'}
      const confirmation = confirmations[action] ?? s.message
      const draft = edited ? ' Neuere Änderungen sind noch nicht gespeichert.' : ''
      feedback(form, confirmation + draft)
    }
    return true
  } catch {
    if (controller.signal.aborted && controller.signal.reason !== 'timeout') return
    const text = 'Verbindung unterbrochen. Prüfe die Verbindung und lade den Stand erneut.'
    show('message', text)
    if (form) feedback(form, text, true)
    el('notice').classList.add('error')
    el('retry').hidden = false
  } finally {
    clearTimeout(timeout)
    if (action || pendingRead === controller) {
      pendingRead = null
      writing = false
      updateButtons()
      if (action === 'discover' && !el('settings').hidden) {
        el(deviceTarget()).focus()
      }
      if (action === 'history' && state.setup === 'import') {
        el('importStatus').focus()
      }
      const waiting = state?.busy || state?.weather?.status === 'pending' || state?.device_state === 'connecting' ||
        (state?.setup === 'sensors' && state.device_state === 'ready')
      if (conflict) request(undefined, {review:action, month:fields.month})
      else poll = setTimeout(() => request(), waiting ? 1200 : 30000)
    }
  }
}
el('discover').onclick = () => request('discover', {}, 'devicePanel')
el('finishSetup').onclick = () => request('finish_setup', {}, 'devicePanel')
el('retryImport').onclick = () => request('history', {}, 'importPanel')
el('editLogin').onclick = () => {
  editingLogin = true
  renderSetup(state, state, 'edit')
}
el('portal').onsubmit = e => {
  e.preventDefault()
  const action = state.setup === 'done' ? e.submitter?.id || 'save' : 'setup'
  request(action, {email:el('email').value,password:el('password').value}, 'portal')
}
function clearValidation(form) {
  for (const field of form.querySelectorAll('[aria-invalid]')) {
    field.removeAttribute('aria-invalid')
    field.removeAttribute('aria-describedby')
  }
  const alert = form.querySelector('[role=alert]')
  alert.textContent = ''
  alert.classList.remove('error')
}

function validateFields(formId, messageId, rules) {
  const form = el(formId)
  function check(focus) {
    const error = rules.find(rule => rule.invalid())
    const field = form.querySelector('[aria-invalid]')
    if (field && field.id === error?.id && el(messageId).textContent === error.text) {
      if (focus) field.focus()
      return false
    }
    clearValidation(form)
    if (!error) return true
    const invalid = el(error.id)
    invalid.setAttribute('aria-invalid', 'true')
    invalid.setAttribute('aria-describedby', messageId)
    show(messageId, error.text)
    el(messageId).classList.add('error')
    if (focus) {
      feedback(formId, formId === 'tariff' ? tariffNotice : '')
      invalid.focus()
    }
    return false
  }
  form.addEventListener('input', () => {
    if (el(messageId).textContent) check(false)
  })
  return () => check(true)
}
const validDays = validateFields('schedule', 'dayError', [{
  id:'check',
  invalid:() => +el('check').value <= +el('regular').value,
  text:'Der Kontrolltag muss nach dem Abruftag liegen.'
}])
function priceRules(price, base) {
  return [
    {
      id:price,
      invalid:() => !pricePatterns.price_ct.test(el(price).value.trim()),
      text:'Gib für den Arbeitspreis eine Zahl ab 0 mit höchstens 6 Vor- und 4 Nachkommastellen ein.'
    },
    {
      id:base,
      invalid:() => !pricePatterns.base_eur.test(el(base).value.trim()),
      text:'Gib für den Grundpreis eine Zahl ab 0 mit höchstens 6 Vor- und 2 Nachkommastellen ein.'
    }
  ]
}
const validPrices = validateFields('tariff', 'priceError', priceRules('price_ct','base_eur'))
const validChange = validateFields('tariffChange', 'changeError', priceRules('changePrice','changeBase'))
const validPayments = validateFields('payments', 'paymentError', paymentInputs.map((field, i) => ({
  id:field.id,
  invalid:() => !!field.value.trim() && !pricePatterns.base_eur.test(field.value.trim()),
  text:monthNames[i] + ' · Gib einen Betrag ab 0 mit höchstens 6 Vor- und 2 Nachkommastellen ein.'
})))

function saveChange(tariff) {
  request('tariff_change', {month:changeDate,tariff,expected:changeExpected}, 'tariffChange')
}
el('tariffChange').onsubmit = event => {
  event.preventDefault()
  if (validChange()) saveChange(changeValues())
}
el('removeChange').onclick = () => {
  if (confirm('Tarifwechsel ab ' + month(changeDate) + ' entfernen? Danach gilt wieder der vorherige Tarif, sofern vorhanden.')) {
    saveChange(null)
  }
}
el('payments').onsubmit = async event => {
  event.preventDefault()
  if (!validPayments()) return
  const changes = paymentChanges()
  if (!changes.length) {
    feedback('payments', 'Keine offenen Änderungen.')
    return
  }
  const removed = changes.filter(item => item.amount_eur == null).map(item => month(item.month))
  if (removed.length && !confirm('Gespeicherte Abschläge entfernen für ' + removed.join(', ') + '?')) return
  // Keep the original snapshot for every month, even as earlier POSTs return newer data.
  for (const item of changes) pendingPayments.add(item.month)
  for (const [index, item] of changes.entries()) {
    feedback('payments', 'Speichere ' + (index + 1) + ' von ' + changes.length + ' …')
    const saved = await request('payment', item, 'payments')
    pendingPayments.delete(item.month)
    if (!saved) {
      pendingPayments.clear()
      const problem = el('payments').querySelector('[role=status]').textContent
      feedback('payments', index + ' von ' + changes.length + ' Änderungen gespeichert. ' +
        month(item.month) + ' · ' + problem, true)
      return
    }
  }
  const message = changes.length === 1 ? 'Abschlag für ' + month(changes[0].month) +
    (removed.length ? ' entfernt.' : ' gespeichert.') : 'Änderungen für ' + changes.length + ' Monate gespeichert.'
  feedback('payments', message + (paymentChanges().length ? ' Neuere Änderungen sind noch nicht gespeichert.' : ''))
}

el('schedule').onsubmit = e => {
  e.preventDefault()
  const settings = {enabled:el('enabled').checked,regular:+el('regular').value,
    check:+el('check').value,time:el('time').value,zone:el('zone').value}
  if (!validDays()) return
  request('schedule', {settings}, 'schedule')
}
el('tariff').onsubmit = e => {
  e.preventDefault()
  if (!validPrices()) return
  const tariff = {price_ct:el('price_ct').value.trim(),base_eur:el('base_eur').value.trim()}
  request('tariff', {tariff,expected:tariffExpected}, 'tariff')
}
el('removePrice').onclick = () => {
  if (confirm('Grundtarif entfernen? Tarifwechsel, Abschläge und Messwerte bleiben erhalten.')) {
    request('tariff', {tariff:null,expected:tariffExpected}, 'tariff')
  }
}
for (const k of ['history','manual','delete','reset']) el(k).onclick = () => {
  if (k === 'delete' && !confirm('Gespeicherte Zugangsdaten löschen? Der Verlauf bleibt erhalten.')) return
  if (k === 'reset' && !confirm('Alle lokalen Messwerte, Tarife, Abschläge und Einstellungen endgültig löschen? Externe Sensoren bleiben unverändert.')) return
  request(k, {}, ['delete','reset'].includes(k) ? 'portal' : null)
}
const renderExtras = window.installExtras({el, monthNames, monthNumber, feedback, request, validateFields})
const weather = window.installWeather({el, show, fmt, energy, missingPeriods, displayDate, feedback, request, navigate, updateButtons})
request()
