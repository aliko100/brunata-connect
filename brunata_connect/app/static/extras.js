'use strict'

window.protectedPost = async function(path, csrf, data, signal) {
  return fetch(path, {
    method:'POST', headers:{'Content-Type':'application/json','X-CSRF':csrf},
    signal, body:JSON.stringify(data)
  })
}

window.installExtras = function({el, monthNames, monthNumber, feedback, request, validateFields}) {
  let state, download, rangeEdited = false
  let submitted
  for (const prefix of ['from','to']) {
    monthNames.forEach((name, i) => el(prefix + 'Month').add(new Option(name, monthNumber(i))))
    for (let y = 2099; y >= 2000; y--) el(prefix + 'Year').add(new Option(y, y))
  }
  const key = prefix => el(prefix + 'Year').value + '-' + el(prefix + 'Month').value
  const serial = prefix => Number(el(prefix + 'Year').value) * 12 + Number(el(prefix + 'Month').value)
  const valid = validateFields('csv', 'csvError', [{
    id:'toYear', invalid:() => +el('toYear').value < +el('fromYear').value,
    text:'Das Endjahr darf nicht vor dem Startjahr liegen.'
  }, {
    id:'toMonth', invalid:() => serial('to') < serial('from'),
    text:'Das Ende muss im Startmonat oder danach liegen.'
  }, {
    id:'toMonth', invalid:() => serial('to') - serial('from') >= 120,
    text:'Wähle höchstens 120 Monate einschließlich Start und Ende.'
  }])

  el('csv').onchange = () => { rangeEdited = true }

  function availability() {
    el('downloadCSV').disabled = !!download || !!state.needs_repair
  }
  el('csv').onsubmit = async event => {
    event.preventDefault()
    if (download || state.needs_repair || !valid()) return
    const start = key('from'), end = key('to')
    const controller = download = new AbortController()
    const timer = setTimeout(() => controller.abort(), 20000)
    availability()
    feedback('csv', 'CSV wird erstellt …')
    try {
      const response = await window.protectedPost('export.csv', state.csrf,
        {start, end, include_costs:el('includeCosts').checked}, controller.signal)
      if ([400,409].includes(response.status)) {
        const error = await response.text()
        if (download === controller) feedback('csv', error, true)
        return
      }
      if (!response.ok) throw Error()
      const blob = await response.blob()
      if (download !== controller || state.needs_repair) return
      const link = document.createElement('a')
      link.download = 'brunata-' + start + '-' + end + '.csv'
      link.href = URL.createObjectURL(blob)
      setTimeout(() => URL.revokeObjectURL(link.href), 60000)
      link.click()
      feedback('csv', 'Download gestartet.')
    } catch {
      if (download === controller) feedback('csv', 'Download fehlgeschlagen. Versuche es erneut.', true)
    } finally {
      clearTimeout(timer)
      if (download === controller) download = null
      availability()
    }
  }

  const readings = el('notifyReadings'), errors = el('notifyErrors')
  el('notifications').oninput = () => feedback('notifications', '')
  el('notifications').onsubmit = event => {
    event.preventDefault()
    submitted = {readings:readings.checked, errors:errors.checked}
    request('notifications', {notifications:{...submitted, previous:state.notifications}}, 'notifications')
  }
  return (s, action) => {
    const reset = action === 'reset' || s.setup !== 'done'
    if (reset) {
      download?.abort()
      download = null
      rangeEdited = false
      el('includeCosts').checked = false
      el('exportPanel').open = false
      feedback('csv', '')
      feedback('notifications', '')
    }
    // On a successful save, keep only edits made since the request started.
    const baseline = action === 'notifications' ? submitted : state?.notifications
    for (const [name, field] of [['readings', readings], ['errors', errors]]) {
      if (reset || field.checked === !!baseline?.[name]) field.checked = !!s.notifications?.[name]
    }
    if (s.needs_repair) feedback('csv', 'Importiere zuerst den Verlauf zur Monatskorrektur.', true)
    else if (state?.needs_repair) feedback('csv', '')
    state = s
    availability()
    el('exportPanel').hidden = reset || !(s.data || Object.keys(s.forecast_kwh).length)
    if (!rangeEdited && !el('exportPanel').hidden) {
      const period = s.data?.last_month_period || s.target
      el('fromYear').value = el('toYear').value = period.slice(0, 4)
      el('fromMonth').value = '01'
      el('toMonth').value = period.slice(-2)
    }
  }
}
