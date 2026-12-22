'use strict';
const el = id => document.getElementById(id);
const recorded = !!window.recording;
let token = '', events = [], selected, loading = false, limit = 100;
function node(tag, text, cls='') {
  const item = document.createElement(tag);
  item.textContent = text;
  item.className = cls;
  return item;
}
async function api(path, body) {
  const result = await fetch('/api/'+path, {method:body ? 'POST':'GET',
    headers:{Authorization:'Bearer '+token,'Content-Type':'application/json'},
    body:body ? JSON.stringify(body) : undefined, cache:'no-store'});
  if (!result.ok) throw Error('Request failed ('+result.status+'). Check access, configuration and connection.');
  return result.json();
}
function save(name, data) {
  const link = document.createElement('a');
  link.href = URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:'application/json'}));
  link.download = name+'.json';
  link.click();
  setTimeout(()=>URL.revokeObjectURL(link.href),1000);
}
function tab(id) {
  for (const b of document.querySelectorAll('[data-tab]')) {
    el(b.dataset.tab).hidden = b.dataset.tab !== id;
    b.setAttribute('aria-pressed', b.dataset.tab === id);
  }
}
for (const b of document.querySelectorAll('[data-tab]')) b.onclick=()=>tab(b.dataset.tab);
function inspect(r) {
  selected = r.id;
  const view=el('timeline');
  view.replaceChildren(node('h2',r.tool));
  for(const [key,value] of Object.entries({
    Proposal:r.valid?'Validated':'Invalid or unknown',Intent:r.intent,Authorization:r.authorization,
    Reason:r.reason,Execution:r.execution,Verification:r.verification,
    'Wall / thread CPU':r.elapsed_us+' / '+r.cpu_us+' µs',Session:r.session,Request:r.request,'Decision / receipt':r.call
  })) {
    const box=node('div','','stage');
    box.append(node('small',key),node('div',value));
    view.append(box);
  }
}
function list(id,rows) {
  const root=el(id);
  root.replaceChildren();
  if (!rows.length) root.append(node('p','No matching events'));
  for (const r of rows) {
    const b=node('button','','row');
    b.append(node('span',r.tool),node('span',r.authorization==='denied'?'denied':r.execution,
      r.authorization==='denied'||r.execution==='failed'?'warn':''),
      node('small',new Date(r.ts*1000).toLocaleString()+' · '+r.verification+' · '+r.session.slice(0,8)));
    b.onclick=()=>{tab('activity');inspect(r);el('timeline').scrollIntoView({block:'nearest'});};
    root.append(b);
  }
}
function render() {
  const calls=events.filter(r=>r.kind==='dispatch');
  const sessions=el('sessions'), old=sessions.value;
  const ids=new Set(calls.map(r=>r.session));
  sessions.replaceChildren(new Option('All sessions',''));
  for(const id of ids) sessions.add(new Option(id,id));
  sessions.value=ids.has(old)?old:'';
  const counts={Sessions:ids.size,Authorized:calls.filter(r=>r.authorization==='authorized').length,
    Denied:calls.filter(r=>r.authorization==='denied').length,'Verified writes':calls.filter(r=>r.verification==='verified').length};
  el('metrics').replaceChildren(...Object.entries(counts).map(([key,value])=>{
    const box=node('article',key);box.append(node('b',value));return box;
  }));
  const filter=el('outcome').value;
  const shown=calls.filter(r=>(!sessions.value||sessions.value===r.session)&&r.tool.includes(el('search').value)&&
    (!filter||[r.authorization,r.execution,r.verification].includes(filter)));
  list('calls',shown);
  list('errors',calls.filter(r=>r.execution==='failed'||r.verification==='uncertain'));
  list('queue',calls.filter(r=>r.reason==='approval_required'));
  if(shown.length) inspect(shown.find(r=>r.id===selected)||shown[0]);
  else el('timeline').replaceChildren();
  el('more').hidden=recorded||events.length<limit;
}
for(const id of ['sessions','outcome','search']) el(id).oninput=render;
async function collect(max) {
  const rows=[];
  while(rows.length<max){
    const size=Math.min(500,max-rows.length);
    const page=await api('events?limit='+size+(rows.length?'&before='+rows.at(-1).id:''));
    rows.push(...page);
    if(page.length<size) break;
  }
  return rows;
}
async function refresh() {
  if(loading) return;
  loading=true;
  try {
    events=recorded?window.recording.events:await collect(limit);
    el('login').hidden=true;
    el('app').hidden=false;
    el('lock').hidden=recorded;
    render();
    el('status').textContent=events.length+' events loaded · '+(recorded?'Recorded synthetic demonstration':'Last refresh '+new Date().toLocaleTimeString());
    if(window.refreshManagement) await window.refreshManagement();
  } catch(error){el('status').textContent=error.message;}
  finally{loading=false;}
}
el('login').onsubmit=e=>{e.preventDefault();token=el('token').value;el('token').value='';refresh();};
el('lock').onclick=()=>location.reload();
el('more').onclick=()=>{limit+=100;refresh();};
el('download').onclick=async()=>{
  try{save('agentguard-audit',recorded?events:await collect(Infinity));}
  catch(error){el('status').textContent=error.message;}
};
el('mode').textContent=recorded?'Recorded · Synthetic':'Local telemetry · 5s polling';
tab('activity');
if(recorded) refresh();
else setInterval(()=>{if(token&&!document.hidden) refresh();},5000);
