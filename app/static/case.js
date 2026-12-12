// Review judgements are local annotations. They never enter the verdict engine.
const $ = id => document.getElementById(id);
const add=(parent,tag,value)=>{
  const node=document.createElement(tag);
  node.textContent=value;
  parent.append(node);
  return node;
};
const reliability=["A · Completely reliable","B · Usually reliable","C · Fairly reliable","D · Not usually reliable","E · Unreliable","F · Cannot judge"];
const credibility=["1 · Confirmed independently","2 · Probably true","3 · Possibly true","4 · Doubtful","5 · Improbable","6 · Cannot judge"];
const hypotheses=["Claim accurate","Mistake or wrong context","Staged or replayed"];
const short=(s,n)=>s.length>n?s.slice(0,n-1)+"…":s;
function assessment(data,key) {
  const claim=data.verdicts[data.focus];
  const positive=claim?.supporting.includes(key);
  const negative=claim?.opposing.includes(key);
  return data.matrix[data.focus+"-"+key] || [
    positive?"Fits":negative?"Conflicts":"Neutral",
    negative?"Fits":"Neutral",
    "Neutral"
  ];
}
function select(cell,label,options,value,change){
  const el=add(cell,"select","");
  el.setAttribute("aria-label",label);
  for(const text of options) el.add(new Option(text,text));
  el.value=value;
  el.onchange=()=>change(el.value);
}
export function matrix(data,refresh){
  const focus=$("focusClaim");
  focus.replaceChildren();
  data.verdicts.forEach((v,i)=>focus.add(new Option((i+1)+". "+short(v.claim,100),i)));
  if(!focus.length) focus.add(new Option("No claims · review the collection",0));
  focus.value=String(data.focus);
  focus.onchange=()=>{data.focus=Number(focus.value);matrix(data,refresh);refresh();};
  const body=$("matrix");
  body.replaceChildren();
  for(const [key,text] of Object.entries(data.evidence)){
    const row=add(body,"tr","");
    add(row,"th",key+" · "+text);
    const grade=data.grades[key]??=["F","6"];
    [reliability,credibility].forEach((choices,i)=>{
      select(add(row,"td",""),key+(i?" credibility":" reliability"),choices,choices.find(s=>s[0]===grade[i]),v=>{grade[i]=v[0];refresh();});
    });
    const cells=assessment(data,key);
    hypotheses.forEach((h,i)=>select(add(row,"td",""),key+" · "+h,["Neutral","Fits","Conflicts"],cells[i],v=>{
      cells[i]=v;
      data.matrix[data.focus+"-"+key]=cells;
      refresh();
    }));
  }
  if(!body.children.length)add(add(body,"tr",""),"td","No independent evidence to compare.").colSpan=6;
}
export function judgements(data){
  return [
    "Competing hypotheses · claim "+(data.verdicts.length?data.focus+1:"unassigned")+" · "+hypotheses.join(" / "),
    "Admiralty · source A–F, information 1–6. F6 means unassessed. Reviewer annotations cannot change measurements.",
    ...Object.keys(data.evidence).map(k=>k+" · "+(data.grades[k]||["F","6"]).join("")+" · "+assessment(data,k).join(" / ")),
    ...Object.entries(data.matrix).filter(([k])=>!k.startsWith(data.focus+"-")).map(([k,v])=>"Other review · claim "+(Number(k.split("-")[0])+1)+" · "+k.slice(k.indexOf("-")+1)+" · "+v.join(" / "))
  ];
}
export function brief(data,feedback){
  const sheet=$("sheet");
  sheet.replaceChildren();
  add(sheet,"h1","GoldenEar / Verification brief"+(data.demo?" · GENERATED DEMO":""));
  add(sheet,"p",data.id+" · "+data.created+" · SHA-256 "+data.meta.sha256);
  if (data.scam) {
    add(sheet,"h2","Scam risk · "+data.scam.level);
    add(sheet,"p",data.scam.action+" Voice · "+data.voice.overall+". Place and time · "+data.place_time.status+".");
  }
  add(sheet,"h2","Question");
  add(sheet,"p",short(data.question,145));
  const v=data.verdicts[data.focus];
  add(sheet,"h2","Claim ledger · "+data.verdicts.length+" entries");
  if(v){
    add(sheet,"strong",v.status+" · "+(v.confidence==="Inference"?"Inference · ":"")+"Claim "+(data.focus+1));
    add(sheet,"p",short(v.source.startsWith("T")?"Spoken claim · "+v.check:v.claim,140));
    add(sheet,"p",short(v.reason,195));
    const ids=[...v.supporting,...v.opposing];
    add(sheet,"p","For · "+(v.supporting.join(", ")||"None")+"   /   Against · "+(v.opposing.join(", ")||"None"));
    for(const id of ids.slice(0,2))add(sheet,"p",id+" · "+short(data.evidence[id],135));
    add(sheet,"p","Alternatives · "+short(v.alternatives.join(" ")||"Mistaken context, editing or playback.",115));
  } else add(sheet,"p","No claims submitted.");
  add(sheet,"h2","Sources and limits");
  add(sheet,"p",Object.entries(data.sources).map(([k,s])=>k+" · "+short(s.split(" · ")[0],24)).join("  /  "));
  add(sheet,"p","Geographic clues cannot locate a listener precisely. Metadata can change. Sound matches cannot verify identity. Missing data do not establish deception.");
  add(sheet,"h2","What could change the assessment");
  add(sheet,"p",short(data.plan,155));
  add(sheet,"p","Feedback · "+short(feedback.trim()||"Awaiting independent verification.",110));
}
