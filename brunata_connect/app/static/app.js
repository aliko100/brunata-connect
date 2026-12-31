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
  if (!settings) hideCode()
  chart()
  window.scrollTo(0, 0)
  if (focus) el(focus).focus()
}
el('settingsNav').onclick = () => navigate(true)
el('overviewNav').onclick = () => navigate(false)
el('fixLogin').onclick = el('setup').onclick = () => navigate(true, 'email')
el('setPrice').onclick = () => navigate(true, 'price_ct')
el('openErrors').onclick = () => {
  el('errorLog').open = true
  navigate(true, 'errorHeading')
}
el('openOutput').onclick = () => navigate(true, 'output')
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
  show('monthCost', s.tariff ? 'ca. ' + money(s.cost_month_eur) : 'Letzter Messwert')
  show('missing', d.last_month_period < s.target ? 'Für ' + month(s.target) + ' fehlt noch der Messwert.' : '')
  const end = month(d.last_month_period).split(' ')[0]
  const shortEnd = new Date(d.last_month_period + '-01T12:00:00').toLocaleDateString('de-DE', {month:'short'})
  const period = end === 'Januar' ? end : 'Jan.–' + shortEnd
  show('year', period + ' ' + d.year)
  show('comparison', 'Zu ' + period + ' ' + (d.year - 1))
  show('costPeriod', 'Kosten ' + period)
  el('estimate').hidden = s.cost_ytd_eur == null
  show('total', energy(d.year_to_date))
  show('coverage', d.year_to_date == null ? 'Monatswerte fehlen' : 'Seit Jahresbeginn')
  const change = d.change_percent
  show('change', change == null ? '–' : (change > 0 ? '+' : '') + fmt(change) + ' %')
  show('prior', d.prior_year_same_period == null ? 'Vergleich unvollständig' :
    'Vorjahr ' + energy(d.prior_year_same_period))
  show('cost', money(s.cost_ytd_eur))
  show('setPrice', s.tariff ? 'Tarif ändern' : 'Tarif einrichten')
  const wide = ['month', 'total', 'cost', 'change'].some(id => el(id).textContent.length > 12)
  document.querySelector('.summary').classList.toggle('wide', wide)
  show('forecast', end === 'Dezember' ? '' : d.forecast_year == null ?
    'Jahresprognose nicht verfügbar. Für einzelne Monate fehlen Werte.' :
    'Jahresprognose ' + d.year + ' · ' + energy(d.forecast_year))
}

function renderDevice(s) {
  el('devicePanel').hidden = s.output !== 'device'
  show('deviceState', s.device_connected ? 'Gerät verbunden. Sensoren lassen sich unter Geräte & Dienste konfigurieren.' :
    s.paired ? 'Verbindungscode erstellt. Keine aktuelle Verbindung.' : 'Bereit zum Verbinden')
  if (s.pairing_code) {
    el('code').value = s.pairing_code
    el('codeBox').hidden = false
    show('copyCode','Kopieren')
  }
  if (s.output !== 'device' || s.device_connected || el('settings').hidden) hideCode()
  const output = {
    local:'Nur in der App',
    device:s.device_connected ? 'Gerät verbunden' : 'Gerät nicht verbunden',
    mqtt:!s.mqtt ? 'MQTT offline' : s.data && !s.published ? 'MQTT · Übertragung ausstehend' : 'MQTT online'
  }
  const offline = s.output === 'mqtt' && !s.mqtt
  el('openOutput').hidden = !offline
  show('mqtt', offline && s.data ? 'MQTT offline. Deine Daten bleiben lokal verfügbar.' : output[s.output])
}

function passwordPolicy() {
  const keep = state?.email && state.email === el('email').value.trim()
  el('password').required = !keep
  el('pwHint').hidden = !keep
}
el('email').oninput = passwordPolicy

function updateButtons() {
  for (const button of document.querySelectorAll('form button, #pair, #manual, #history')) {
    button.disabled = !state || state.busy || writing
  }
  el('manual').hidden = !state?.email || !state?.data || state.needs_repair
  el('history').hidden = !state?.email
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
function showTariffNotice(text) {
  tariffNotice = text
  feedback('tariff', text)
}

el('tariff').addEventListener('input', () => {
  if (matchesTariff(state.tariff)) showTariffNotice('')
})

function updateTariff(previous, current, local) {
  if (!local) {
    if (prices.every(id => previous?.[id] === current?.[id])) return
    if (!matchesTariff(previous)) {
      const change = current ? 'Der gespeicherte Tarif wurde geändert.' : 'Der gespeicherte Tarif wurde entfernt.'
      showTariffNotice(matchesTariff(current) ? '' : change + ' Dein Entwurf bleibt erhalten.')
      return
    }
  }
  clearValidation(el('tariff'))
  showTariffNotice('')
  for (const id of prices) el(id).value = current?.[id].replace('.', ',') ?? ''
}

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

function render(s, action, edited) {
  const prev = state
  const init = !prev || action === 'reset'
  state = s
  el('overviewNav').disabled = el('settingsNav').disabled = false
  const date = displayDate(s.settings.zone)
  if (init || (action === 'output' && !edited)) el('output').value = s.output
  if (init || ['delete','save'].includes(action)) {
    if (!edited) {
      el('email').value = s.email
      el('password').value = ''
    }
    passwordPolicy()
  }
  if (init) {
    clearValidation(el('schedule'))
    for (const [k,v] of Object.entries(s.settings)) el(k)[k === 'enabled' ? 'checked' : 'value'] = v
  }
  if (action === 'tariff' && edited) {
    tariffNotice = ''
  } else {
    updateTariff(prev?.tariff, s.tariff, init || action === 'tariff')
  }
  el('removePrice').hidden = !s.tariff
  el('delete').hidden = !s.email
  el('reset').hidden = !s.can_reset
  show('settingsTitle', !s.email && !s.data ? 'BRUNATA einrichten' : 'Einstellungen')
  const previousSuccess = s.sync_error || s.blocked
  const label = previousSuccess ? 'Letzter erfolgreicher Abruf ' : 'Letzter Abruf '
  show('last', s.last ? label + date(s.last) : 'Noch kein erfolgreicher Abruf')
  el('openErrors').hidden = !previousSuccess || !el('settings').hidden
  show('next', s.next ? 'Nächster Abruf ' + date(s.next, true) :
    s.blocked ? 'Automatik gesperrt' : !s.email ? 'Kein Portalzugang' : 'Automatik deaktiviert')
  const alerts = []
  if (s.busy) alerts.push('Portal wird gelesen …')
  if (s.sync_error && !s.blocked) alerts.push(s.sync_error)
  if (s.blocked) alerts.push('Anmeldung fehlgeschlagen. Automatik gesperrt. Prüfe und speichere deinen Zugang erneut.')
  if (s.needs_repair) alerts.push('Monatskorrektur ausstehend. Bitte Verlauf importieren.')
  if (!s.email && s.data) alerts.push('Zugang fehlt. Der gespeicherte Verlauf bleibt verfügbar.')
  if (prev?.busy && !s.busy && !testing && !alerts.length) alerts.push(s.message)
  show('message', alerts.join(' '))
  el('notice').classList.toggle('error', !!(s.sync_error || s.blocked || s.needs_repair))
  el('fixLogin').hidden = !(s.blocked || (!s.email && s.data))
  el('retry').hidden = true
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
  renderReport(s)
  renderDevice(s)
  updateButtons()
  if (init) navigate(!s.email && !s.data)
  else if (JSON.stringify([prev.data,prev.forecast_kwh,prev.target]) !==
           JSON.stringify([s.data,s.forecast_kwh,s.target])) chart()
}

function feedback(form, text, error = false) {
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
  clearTimeout(poll)
  // A user action supersedes a background read. Never replay a POST.
  pendingRead?.abort()
  const controller = new AbortController()
  pendingRead = action ? null : controller
  writing = !!action
  updateButtons()
  const changed = ['save', 'schedule', 'tariff', 'output', 'delete'].includes(action)
    ? watchDraft(form) : () => false
  let firstImport = false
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
        if (form) feedback(form, problem, true)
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
    render(s, action, edited)
    firstImport = action === 'save' && !s.data && !edited
    if (form && action !== 'test') {
      const confirmations = {save:'Zugangsdaten gespeichert.', output:'Ausgabe gespeichert.', pair:''}
      const confirmation = confirmations[action] ?? s.message
      const draft = edited ? ' Neuere Änderungen sind noch nicht gespeichert.' : ''
      feedback(form, confirmation + draft)
    }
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
      if (firstImport) navigate(false, 'history')
      poll = setTimeout(() => request(), state?.busy ? 1200 : 30000)
    }
  }
}
function hideCode() {
  el('code').value = ''
  el('codeBox').hidden = true
}
el('hideCode').onclick = hideCode
el('copyCode').onclick = async () => {
  try {
    await navigator.clipboard.writeText(el('code').value)
    show('copyCode', 'Kopiert')
  } catch {
    el('code').select()
    show('copyCode', 'Bitte manuell kopieren')
  }
}

el('outputForm').onsubmit = e => {
  e.preventDefault()
  const output = el('output').value
  if (state.output === 'mqtt' && output !== 'mqtt') {
    const warning = 'Die bestehenden MQTT-Sensoren werden nicht mehr aktualisiert. ' +
      'Gespeicherte Broker-Nachrichten bleiben bestehen. Fortfahren?'
    if (!confirm(warning)) return
  }
  if (state.output === 'device' && state.paired && output !== 'device') {
    if (!confirm('Die Geräteverbindung wird getrennt und der Code ungültig. Fortfahren?')) return
  }
  request('output', {output}, 'outputForm')
}
el('pair').onclick = () => {
  const warning = 'Der alte Code wird ungültig. Die Integration muss erneut verbunden werden. Fortfahren?'
  if (state.paired && !confirm(warning)) return
  request('pair', {}, 'devicePanel')
}

el('portal').onsubmit = e => {
  e.preventDefault()
  request(e.submitter?.id || 'save', {email:el('email').value,password:el('password').value}, 'portal')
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
    if (field && field.id === error?.id) {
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
const validPrices = validateFields('tariff', 'priceError', [
  {
    id:'price_ct',
    invalid:() => !pricePatterns.price_ct.test(el('price_ct').value.trim()),
    text:'Gib für den Arbeitspreis eine Zahl ab 0 mit höchstens 6 Vor- und 4 Nachkommastellen ein.'
  },
  {
    id:'base_eur',
    invalid:() => !pricePatterns.base_eur.test(el('base_eur').value.trim()),
    text:'Gib für den Grundpreis eine Zahl ab 0 mit höchstens 6 Vor- und 2 Nachkommastellen ein.'
  }
])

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
  request('tariff', {tariff}, 'tariff')
}
el('removePrice').onclick = () => {
  if (confirm('Gespeicherten Tarif entfernen? Die Messwerte bleiben erhalten.')) {
    request('tariff', {tariff:null}, 'tariff')
  }
}
for (const k of ['history','manual','delete','reset']) el(k).onclick = () => {
  if (k === 'delete' && !confirm('Gespeicherte Zugangsdaten löschen? Der Verlauf bleibt erhalten.')) return
  if (k === 'reset' && !confirm('Alle lokalen Messwerte, Tarif und Einstellungen endgültig löschen? Externe Sensoren bleiben unverändert.')) return
  request(k, {}, ['delete','reset'].includes(k) ? 'portal' : null)
}
request()
