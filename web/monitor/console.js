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
function stages(r) {
  const path=node('ol','','path');
  path.setAttribute('aria-label','Recorded workflow states');
  for(const state of r.workflow) path.append(node('li',state.replaceAll('_',' '),state));
  return path;
}
function renderWorkflows() {
  const root=el('paths');
  root.replaceChildren();
  for (const r of events.filter(e=>e.workflow && e.kind!=='claim')) {
    const card=node('article');
    card.append(node('small',new Date(r.ts*1000).toLocaleString()+' · '+r.request.slice(0,8)),
                node('h2',r.tool),stages(r),node('p',r.reason.replaceAll('_',' ')));
    if (r.receipt) card.append(node('small','Receipt '+r.receipt));
    root.append(card);
  }
  if(!root.childElementCount) root.append(node('p','No workflow observations in the loaded events.'));
}
function inspect(r) {
  selected = r.id;
  const view=el('timeline');
  view.replaceChildren(node('h2',r.tool));
  if(r.workflow) view.append(stages(r));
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
  renderWorkflows();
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
  const tools = new Map();
  for(const call of calls){
    const stats=tools.get(call.tool)||{total:0,denied:0};
    stats.total++;
    if(call.authorization==='denied') stats.denied++;
    tools.set(call.tool,stats);
  }
  const distribution=el('distribution');
  distribution.replaceChildren();
  for(const [tool,stats] of tools){
    const line=node('div','','distribution');
    const bar=node('progress','');
    bar.max=stats.total;
    bar.value=stats.denied;
    bar.setAttribute('aria-label',tool+' denial rate');
    line.append(node('span',tool),bar,node('span',stats.denied+' of '+stats.total+' denied'));
    distribution.append(line);
  }
  if(!calls.length) distribution.textContent='Waiting for the first call';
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
tab(recorded && ['#guide','#workflows','#security'].includes(location.hash) ? location.hash.slice(1) : 'activity');
if(recorded) queueMicrotask(refresh);
else setInterval(()=>{if(token&&!document.hidden) refresh();},5000);

let policyState;
function selectedPolicy() {
  return policyState.versions.find(r=>r.id===Number(el('versions').value));
}
function compare() {
  const current=policyState.versions.find(r=>r.id===policyState.active);
  const pretty=row=>row?JSON.stringify(JSON.parse(row.source),null,2):'None';
  el('comparison').textContent=pretty(current)+'\n↓\n'+pretty(selectedPolicy());
}
function showPolicies(state) {
  policyState=state;
  const select=el('versions'), previous=select.value;
  select.replaceChildren(...state.versions.map(r=>new Option('Revision '+r.id,r.id)));
  if(state.versions.some(r=>String(r.id)===previous)) select.value=previous;
  el('active').textContent=state.active?'Active revision '+state.active:'No active revision';
  el('changes').replaceChildren(...state.changes.map(r=>node('p',
    new Date(r.ts*1000).toLocaleString()+' · '+r.actor+' · '+r.action+' '+r.revision)));
  compare();
}
el('versions').onchange=compare;
el('edit').onclick=()=>{if(selectedPolicy()) el('draft').value=selectedPolicy().source;};
el('import').onchange=async()=>{const file=el('import').files[0];if(file) el('draft').value=await file.text();};
el('export').onclick=()=>{try{save('policy',JSON.parse(el('draft').value));}catch{el('result').textContent='Invalid JSON';}};
for(const action of ['save','activate','rollback','validate','simulate']){
  el(action).onclick=async()=>{
    try{
      const body={action,source:el('draft').value};
      if(action==='simulate') body.proposal=JSON.parse(el('proposal').value);
      if(['activate','rollback'].includes(action)){
        if(!selectedPolicy()) throw Error('Select a saved revision.');
        body.revision=selectedPolicy().id;
        body.expected=policyState.active;
        if(!confirm('Replace active revision '+body.expected+' with revision '+body.revision+'?')) return;
        delete body.source;
      }
      const result=await api('policies',body);
      el('result').textContent=JSON.stringify(result,null,2);
      showPolicies(await api('policies'));
      if(action==='save'){el('versions').value=result.revision;compare();}
    }catch(error){el('result').textContent=error.message;}
  };
}
window.refreshManagement=async()=>{
  if(!recorded) {
    const state=await api('policies');
    if(JSON.stringify(policyState)!==JSON.stringify(state)) showPolicies(state);
  }
  const alerts=recorded ? window.recording.alerts : await api('alerts');
  if(el('alert-list').dataset.fingerprint===JSON.stringify(alerts)) return;
  el('alert-list').dataset.fingerprint=JSON.stringify(alerts);
  el('alert-list').replaceChildren(...alerts.map(alert=>{
    const card=node('article','');
    card.append(node('h2',alert.rule.replaceAll('_',' ')+' · '+alert.severity),
      node('p',new Date(alert.ts*1000).toLocaleString()+' · Evidence IDs '+alert.evidence));
    const inspectButton=node('button','Show evidence');
    inspectButton.onclick=async()=>{
      const ids=JSON.parse(alert.evidence);
      let rows=recorded?events:[];
      let before=Math.max(...ids)+1;
      while(!recorded && before>Math.min(...ids)){
        const page=await api('events?before='+before+'&limit=500');
        if(!page.length) break;
        rows=rows.concat(page);
        before=page.at(-1).id;
      }
      const evidence=rows.filter(r=>ids.includes(r.id));
      card.append(node('pre',JSON.stringify(evidence,null,2)));
      inspectButton.disabled=true;
    };
    card.append(inspectButton);
    if(alert.acknowledged) card.append(node('p','Acknowledged by '+alert.actor));
    else if(!recorded){
      const ack=node('button','Acknowledge');
      ack.onclick=async()=>{
        try{await api('alerts',{id:alert.id});await refresh();}
        catch(error){el('status').textContent=error.message;}
      };
      card.append(ack);
    }
    return card;
  }));
  if(!alerts.length) el('alert-list').textContent='No alerts in this window.';
};
if(recorded){
  document.querySelector('[data-tab=policies]').hidden=true;
}
