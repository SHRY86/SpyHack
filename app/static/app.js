const $ = id => document.getElementById(id)
function charts(data) {
  const w=$('wave').getContext('2d')
  w.clearRect(0,0,800,80)
  w.fillStyle='#08796d'
  data.wave.forEach((v,i)=>w.fillRect(i*2,40-v*39,1.6,Math.max(1,78*v)))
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
  showClaims(data)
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
$('caseForm').onsubmit=async e=>{
  e.preventDefault()
  const file=$('file').files[0]
  if(!file){$('status').textContent='Choose a recording first.';return}
  $('status').textContent='Checking audio locally…'
  try{
    const response=await fetch('/analyse',{method:'POST',body:file,headers:{'X-Claims':encodeURIComponent(JSON.stringify(getClaims()))}})
    const data=await response.json()
    if(!response.ok) throw Error(data.detail)
    render(data,file)
    $('status').textContent='Analysis complete'
  }catch(err){$('status').textContent=err.message}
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

const getClaims=()=>Object.fromEntries(['who','where','when','event'].map(key=>[key,$(key).value]))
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
