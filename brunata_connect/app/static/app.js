const el = id => document.getElementById(id)
const show = (id, value) => el(id).textContent = value
const fmt = n => n == null ? '–' : n.toLocaleString('de-DE',{maximumFractionDigits:3})
const energy = n => n == null ? '–' : fmt(n)+' kWh'
const month = m => m ? new Date(m+'-01T12:00:00').toLocaleDateString('de-DE',{month:'long',year:'numeric'}) : '–'
let state, poll, pending=false
function chart() {
  const values = Array.from({length:12},(_,i)=>state.data?.monthly_kwh[el('chartyear').value+'-'+String(i+1).padStart(2,'0')])
  const max = Math.max(1,...values.map(v=>v??0))
  el('bars').replaceChildren(...values.map((v,i)=>{
    const col=document.createElement('div'), label=document.createElement('em'), bar=document.createElement('i')
    label.textContent=fmt(v)
    bar.style.height=(v==null?0:Math.max(2,118*v/max))+'px'
    col.append(label,bar,'Jan Feb Mär Apr Mai Jun Jul Aug Sep Okt Nov Dez'.split(' ')[i])
    return col
  }))
}
function render(s,action) {
  const first=!state
  state=s
  const d=s.data
  const date=t=>t?new Date(t).toLocaleString('de-DE',{timeZone:s.settings.zone,dateStyle:'medium',timeStyle:'short'})+' · '+s.settings.zone:'–'
  show('mqtt',s.mqtt?(s.data&&!s.published?'MQTT · ausstehend':'● MQTT online'):'○ MQTT offline')
  show('message',s.message || (!s.email?'Speichere zuerst deinen Portalzugang.':''))
  if(s.blocked&&!s.busy) el('message').append(' Automatik gesperrt. Zugangsdaten prüfen und erneut speichern.')
  show('period',month(s.target))
  show('month',energy(d?.monthly_kwh[s.target]))
  show('missing',d?.monthly_kwh[s.target]==null?'Noch kein Messwert':'Tatsächlicher Verbrauch')
  show('year',d?'Jahr '+d.year+' bis '+month(d.last_month_period).split(' ')[0]:'Abrechnungsjahr')
  show('total',energy(d?.year_to_date))
  show('prior','Vorjahreszeitraum '+energy(d?.prior_year_same_period)+(d?.change_percent==null?'':' ('+fmt(d.change_percent)+' %)'))
  show('forecast',energy(d?.forecast_year))
  const selected=el('chartyear').value
  const years=[...new Set(Object.keys(d?.monthly_kwh??{}).map(m=>m.slice(0,4)))].sort().reverse()
  if(!years.length) years.push(s.target.slice(0,4))
  el('chartyear').replaceChildren(...years.map(y=>new Option(y,y,false,y===selected)))
  chart()
  for(const k of ['last','next']) show(k,date(s[k]))
  show('latest',month(d?.last_month_period))
  if(action==='test'&&s.email) el('password').blur()
  if(first||['delete','save','reset'].includes(action)){
    el('email').value=s.email
    el('password').value=''
    el('password').placeholder=s.email?'Gespeichert · leer lassen zum Behalten':'Passwort'
  }
  if(first||action==='reset') for(const [k,v] of Object.entries(s.settings)) el(k)[k==='enabled'?'checked':'value']=v
  for(const b of document.querySelectorAll('button')) b.disabled=s.busy||(!s.email&&['manual','history'].includes(b.id))
  el('delete').hidden=!s.email
  el('reset').hidden=!!s.email||!s.data
  el('errors').replaceChildren(...(s.errors.length?s.errors:[['','Keine Fehler']]).map(([t,msg])=>{
    const p=document.createElement('p');p.textContent=date(t)+' · '+msg;return p
  }))
}
async function request(action,fields={}) {
  if(pending)return
  pending=true
  clearTimeout(poll)
  try {
    const response=await fetch('api',action?{method:'POST',headers:{'Content-Type':'application/json','X-CSRF':state.csrf},body:JSON.stringify({action,...fields})}:{})
    if(!response.ok)throw Error([400,409].includes(response.status)?await response.text():'Verbindung prüfen und Seite neu laden.')
    render(await response.json(),action)
  } catch(e){show('message',e.message)}
  finally{pending=false;poll=setTimeout(()=>request(),state?.busy?1200:30000)}
}
el('chartyear').onchange=chart
el('portal').onsubmit=e=>{e.preventDefault();request(e.submitter.id,{email:el('email').value,password:el('password').value})}
el('schedule').onsubmit=e=>{e.preventDefault();request('schedule',{settings:{enabled:el('enabled').checked,regular:+el('regular').value,check:+el('check').value,time:el('time').value,zone:el('zone').value}})}
for(const k of ['history','manual','delete','reset'])el(k).onclick=()=>{
  if(k==='delete'&&!confirm('Gespeicherte Zugangsdaten löschen?'))return
  if(k==='reset'&&!confirm('Alle lokalen Messwerte und Einstellungen endgültig löschen? MQTT bleibt unverändert.'))return
  request(k)
}
request()
