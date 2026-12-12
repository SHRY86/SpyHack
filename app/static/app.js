import {report} from './report.js'
import {capture} from './live.js'
const $ = id => document.getElementById(id)
function charts(data) {
  waveform(data.wave,'wave')
  spectrum(data)
}
function waveform(peaks,id){
  const w=$(id).getContext('2d')
  w.clearRect(0,0,800,80)
  w.fillStyle='#08796d'
  peaks.forEach((v,i)=>w.fillRect(i*2,40-v*39,1.6,Math.max(1,78*v)))
}
function spectrum(data){
  const s=$('spectrum').getContext('2d')
  data.spectrum.forEach((col,i)=>col.forEach((v,j)=>{
    s.fillStyle='rgb('+Math.round(14+v*v/290)+','+(38+Math.round(.78*v))+','+(53+Math.round(.48*v))+')'
    s.fillRect(i,127-j,1,1)
  }))
}

function render(data, file){
  if($('player').src) URL.revokeObjectURL($('player').src)
  $('player').src=URL.createObjectURL(file)
  $('results').hidden=false
  newCase(data)
  showClaims(data)
  $('advice').replaceChildren()
  line($('advice'),'h3',data.warnings.length?'Check for pressure · '+data.warnings.join(', '):'No pressure phrases flagged')
  line($('advice'),'p','Call back on a known number and ask a question only the real person could answer. Never share a one-time code.')
  line($('advice'),'p','Automatic English transcript · check against the audio. '+(data.transcript.map(t=>stamp(t.start)+' '+t.text).join(' / ')||'No clear words recovered.'))
  charts(data)
  $('metadata').replaceChildren()
  line($('metadata'),'p',data.review.join(' ')||'No obvious jumps or date issues. Edits may still be present.')
  for(const [k,v] of Object.entries(data.meta)) line($('metadata'),'div',k+' · '+(v===''?'Unknown':v))
  const hum=data.enf, ctx=$('trace').getContext('2d')
  $('quality').textContent=[hum.quality,hum.reason,hum.coverage?hum.harmonic*50+' Hz band · '+hum.snr+' dB prominence · '+Math.round(hum.coverage*100)+'% coverage':'',data.grid?.reason].filter(Boolean).join(' · ')
  $('trace').hidden=!hum.trace.some(v=>v!==null)
  ctx.clearRect(0,0,800,80)
  ctx.fillStyle='#08796d'
  hum.trace.forEach((v,i)=>{if(v!==null)ctx.fillRect(i*800/hum.trace.length,40-(v-50)*80,Math.max(2,800/hum.trace.length),3)})
  timeline(data.events)
}
let demoFile
$('file').onchange=()=>{
  if(demoFile) for(const key of Object.keys(getClaims())) $(key).value=''
  demoFile=null
  $('results').hidden=true
  $('status').textContent=''
}
$('demo').onclick=async()=>{
  $('demo').disabled=true
  $('status').textContent='Generating demo locally…'
  try{
    const response=await fetch('/demo.wav')
    if(!response.ok)throw Error('Demo unavailable. Check the local server.')
    demoFile=new File([await response.blob()],'Generated demo.wav',{type:'audio/wav'})
    $('file').value=''
    for(const [key,value] of Object.entries({who:'Bank agent',where:'Leeds',event:'Music',when:'2022-01-01T00:05',notes:'Transfer money right now. Do not tell anyone.'})) $(key).value=value
    $('caseForm').requestSubmit()
  }catch(err){$('status').textContent=err.message;$('demo').disabled=false}
}
$('caseForm').onsubmit=async e=>{
  e.preventDefault()
  const file=demoFile||$('file').files[0]
  if(!file){$('status').textContent='Choose a recording first.';return}
  const locks=['liveTab','reportTab','analyse','demo','file',...Object.keys(getClaims())]
  locks.forEach(k=>$(k).disabled=true)
  $('results').hidden=true
  $('status').textContent='Checking audio locally…'
  try{
    const response=await fetch('/analyse',{method:'POST',body:file,headers:{'X-Claims':encodeURIComponent(JSON.stringify(getClaims()))}})
    const data=await response.json()
    if(!response.ok) throw Error(data.detail)
    data.demo=!!demoFile
    $('resultTitle').textContent=demoFile?'Generated demo · simulated audio and caller notes':file.name
    render(data,file)
    $('results').scrollIntoView({block:'start'})
    $('status').textContent='Analysis complete'
  }catch(err){$('status').textContent=err.message}
  finally{locks.forEach(k=>$(k).disabled=false)}
}

const stamp=t=>Math.floor(t/60)+':'+String(Math.floor(t%60)).padStart(2,'0')+'.'+Math.floor(t*10)%10
function timeline(events,playable=true){
  $('events').replaceChildren()
  if(!events.length) $('events').textContent='No clear sounds detected.'
  for(const event of events){
    const b=document.createElement(playable?'button':'span')
    b.textContent=stamp(event.start)+' – '+stamp(event.end)+'  ·  '+event.label+'  '+event.score.toFixed(2)
    if(playable) b.onclick=async()=>{
      $('player').currentTime=event.start
      try{await $('player').play()}catch{$('status').textContent='Playback unavailable in this browser. Try a WAV file.'}
    }
    $('events').append(b)
  }
}

const getClaims=()=>Object.fromEntries(['who','where','when','event','notes'].map(key=>[key,$(key).value]))
function line(parent,tag,text,cls=''){
  const el=document.createElement(tag)
  el.textContent=text
  el.className=cls
  parent.append(el)
  return el
}
function showClaims(data){
  const root=$('verdicts')
  root.replaceChildren()
  if(!data.verdicts.length) line(root,'p','No claims entered. Review the evidence below.')
  for(const v of data.verdicts){
    const row=line(root,'article','')
    line(row,'strong',v.status,v.status.toLowerCase())
    line(row,'b',v.field+' · '+v.claim)
    line(row,'p',v.reason+' Confidence: '+v.confidence+(v.start===null?'':' · '+stamp(v.start)))
  }
}

let stopCapture
function view(id){
  if(id!=='report') $(id+'Claims').append($('claims'))
  if(id!=='upload')$('player').pause()
  if(id==='report') refresh()
  for(const name of ['upload','live','report']){
    $(name).hidden=name!==id
    $(name+'Tab').setAttribute('aria-pressed',name===id)
  }
  $('status').textContent=''
  $('results').hidden=id!=='upload'||!$('player').src
}
$('reportTab').onclick=()=>view('report')
$('uploadTab').onclick=()=>view('upload')
$('liveTab').onclick=()=>view('live')
$('consent').onchange=()=>$('start').disabled=!$('consent').checked
$('start').onclick=async()=>{
  for(const key of ['uploadTab','reportTab','source','consent','start']) $(key).disabled=true
  $('updates').textContent='Waiting for permission…'
  $('liveWarnings').textContent=''
  const claims=getClaims()
  stopCapture=await capture($('source').value==='tab',claims,data=>{
    if(data.seconds===1)newCase({claims,events:[],transcript:[],warnings:[],review:[]})
    current.meta={source:'Live '+$('source').value+' · mono PCM16 LE 16 kHz, completed seconds only',seconds:data.seconds,sha256:data.sha256}
    current.events.push(...data.events.filter(e=>e.end>data.seconds-1))
    current.transcript.push(...data.transcript)
    current.warnings=[...new Set([...current.warnings,...data.warnings])]
    current.verdicts=data.verdicts
    waveform(data.wave,'monitor')
    if(data.warnings.length) $('liveWarnings').textContent='Pause and verify · '+data.warnings.join(', ')
    $('updates').textContent=[stamp(data.seconds),data.warning,...data.events.map(e=>e.label)].filter(Boolean).join(' · ')
  },msg=>{
    $('updates').textContent=msg
    for(const key of ['uploadTab','reportTab','source','consent']) $(key).disabled=false
    $('consent').checked=false
    $('start').hidden=false
    $('stop').hidden=true
  })
  if(stopCapture){
    $('start').hidden=true
    $('stop').hidden=false
    $('updates').textContent='Listening…'
  }
}
$('stop').onclick=()=>stopCapture?.()
window.addEventListener('pagehide',()=>stopCapture?.())
view('upload')

let current
function newCase(data){
  current={...data,id:crypto.randomUUID().slice(0,8),created:new Date().toISOString()}
  $('feedback').value=''
}
function refresh(){
  $('empty').hidden=!!current
  $('case').hidden=!current
  if(current)$('summary').textContent=report(current,$('feedback').value)
}
$('feedback').oninput=refresh
$('download').onclick=()=>{
  const a=document.createElement('a')
  a.download='Corroborate-'+current.id+'.txt'
  a.href=URL.createObjectURL(new Blob([$('summary').textContent],{type:'text/plain'}))
  a.click()
  setTimeout(()=>URL.revokeObjectURL(a.href),2000)
}
