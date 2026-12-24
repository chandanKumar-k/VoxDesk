"use strict";

const $ = id => document.getElementById(id);
const paths = {
  wave: 'M3 10v4m4-9v14m5-17v20m5-15v10m4-7v4',
  layers: 'm12 3 10 5-10 5L2 8zM2 12l10 5 10-5M2 16l10 5 10-5',
  note: 'M5 3h14a2 2 0 0 1 2 2v10l-6 6H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2ZM15 21v-6h6M7 8h10M7 12h5',
  history: 'M3 12a9 9 0 1 0 2-6L3 8M3 3v5h5m4-1v5l3 2',
  mic: 'M8 6a4 4 0 0 1 8 0v6a4 4 0 0 1-8 0zM4.5 11.5a7.5 7.5 0 0 0 15 0M12 19v3M9 22h6',
  mute: 'M11 4 5.5 9H2v6h3.5l5.5 5zM16 9l6 6m0-6-6 6',
  speaker: 'M11 4 5.5 9H2v6h3.5l5.5 5zM15 8q4 4 0 8M18 5q7 7 0 14',
  sun: 'M17 12a5 5 0 1 1-10 0 5 5 0 0 1 10 0ZM12 2v2m0 16v2M2 12h2m16 0h2M5 5l1.5 1.5m11 11L19 19M5 19l1.5-1.5m11-11L19 5',
  moon: 'M20.5 14.5A9 9 0 0 1 9.5 3.5a9 9 0 1 0 11 11z',
  gear: 'm10 2-.7 2.4-2 .9-2.4-.7-2 3.6 1.8 1.7v4.2l-1.8 1.7 2 3.6 2.4-.7 2 .9L10 22h4l.7-2.4 2-.9 2.4.7 2-3.6-1.8-1.7V9.9l1.8-1.7-2-3.6-2.4.7-2-.9L14 2zM15.4 12a3.4 3.4 0 1 1-6.8 0 3.4 3.4 0 0 1 6.8 0',
  terminal:'m4 6 6 6-6 6m9 0h7',
  keyboard:'M4 5h16q2 0 2 2v10q0 2-2 2H4q-2 0-2-2V7q0-2 2-2ZM6 9h.1m3.9 0h.1m3.9 0h.1m3.9 0h.1M6 12h.1m3.9 0h.1m3.9 0h.1m3.9 0h.1M8 15h8',
  send:'M12 20V4m-7 7 7-7 7 7', right:'M4 12h16m-6-6 6 6-6 6',
  arrow:'M6 18 18 6M7 6h11v11',
  play:'M6 4.5 19 12 6 19.5z', pause:'M8 5v14m8-14v14',
  reset:'M3 6v5h5M3 11a9 9 0 1 1 2.5 7',
  plus:'M12 4v16M4 12h16', close:'m6 6 12 12M6 18 18 6', stop:'M6 6h12v12H6z',
  trash:'M3 6h18M6 6l1 15h10l1-15M9 6V3h6v3M10 10v7m4-7v7',
  check:'M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0Zm-13 0 3 3 5-6',
  notepad:'M6 4h12q2 0 2 2v14H4V6q0-2 2-2ZM8 2v4m4-4v4m4-4v4M8 10h8M8 14h8',
  camera:'M4 7h3l2-3h6l2 3h3q2 0 2 2v9q0 2-2 2H4q-2 0-2-2V9q0-2 2-2Zm12 6a4 4 0 1 1-8 0 4 4 0 0 1 8 0',
  calc:'M6 2h12q2 0 2 2v16q0 2-2 2H6q-2 0-2-2V4q0-2 2-2ZM8 7h8M8 11h.1m4 0h.1m4 0h.1M8 15h.1m4 0h.1m4 0h.1M8 18h.1m4 0h.1m4 0h.1',
  monitor:'M4 4h16q2 0 2 2v9q0 2-2 2H4q-2 0-2-2V6q0-2 2-2ZM12 17v4m-5 0h10',
  code:'m8 6-6 6 6 6m8-12 6 6-6 6M14 3l-4 18',
  copy:'M8 8h13v13H8zM4 16H3V3h13v1',
};

function icon(name) {
  const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  const path = document.createElementNS(svg.namespaceURI, 'path');
  const attrs = {viewBox:'0 0 24 24', fill:['play','stop'].includes(name)?'currentColor':'none',
    stroke:'currentColor', 'stroke-width':'1.8', 'stroke-linecap':'round',
    'stroke-linejoin':'round', 'aria-hidden':'true'};
  for (const [key,value] of Object.entries(attrs)) svg.setAttribute(key,value);
  path.setAttribute('d',paths[name]);
  svg.append(path);
  return svg;
}
document.querySelectorAll('[data-icon]').forEach(el=>el.replaceWith(icon(el.dataset.icon)));
function el(tag, cls='', text='') {
  const node=document.createElement(tag);
  node.className=cls;
  node.textContent=text;
  return node;
}
function button(label, cls, action, symbol) {
  const node=el('button',cls,label);
  node.type='button';
  if(symbol) node.prepend(icon(symbol));
  node.addEventListener('click',action);
  return node;
}
function iconButton(name, label, action) {
  const node=button('', 'icon',action,name);
  node.setAttribute('aria-label',label);
  node.title=label;
  return node;
}

let state, page='home', selected=25, offset=0, lastEnd=0, ticket=null;
let activeMic=null, toastID, busy=false;
const modal=$('modal'), body=$('modalBody');
const session=document.querySelector('meta[name=session]').content;
const stamp=t=>new Date(t*1000).toLocaleString(undefined,{month:'short',day:'numeric',hour:'numeric',minute:'2-digit'});

function toast(message) {
  clearTimeout(toastID);
  $('notice').textContent=message;
  $('notice').hidden=false;
  toastID=setTimeout(()=>$('notice').hidden=true,4000);
}
function feedback(text, error=false, suggestion=null) {
  const box=$('answer');
  box.classList.toggle('error',error);
  box.hidden=!text;
  box.textContent=text;
  if(suggestion) {
    const b=button('Try “'+suggestion.text+'”','link',()=>fillCommand(suggestion.text));
    b.title='Phrase similarity '+suggestion.similarity+' out of 1';
    box.append(b);
  }
}
function problem(message) {
  if(modal.open) {
    $('modalError').textContent=message;
    $('modalError').hidden=false;
  } else if(page==='home') feedback(message,true);
  else toast(message);
}
async function api(op, fields={}) {
  try {
    const response=await fetch('/api',{method:'POST',headers:{'Content-Type':'application/json','X-VoxDesk':session},
      body:JSON.stringify({op,...fields})});
    const result=await response.json();
    if(result.state) {
      const previous=state;
      state=result.state;
      offset=state.now-Date.now()/1000;
      if(!previous || previous.timer.state!==state.timer.state || state.timer.state!=='idle') {
        selected=state.timer.seconds/60;
      }
      render();
    }
    return result;
  } catch {
    return {error:'Cannot reach VoxDesk. Check the terminal and open the local link again.'};
  }
}
async function refresh() {
  const r=await api('state');
  if(r.error) problem(r.error);
}
async function preference(key,value) {
  const r=await api('prefs',{key,value});
  if(r.error) problem(r.error);
  if(key==='speak' && !value) {cancelFollowUp(); window.speechSynthesis?.cancel();}
}
function speak(text) {
  if(!state?.prefs.speak || !text || activeMic || followUp || !window.speechSynthesis) return;
  speechSynthesis.cancel();
  const utterance=new SpeechSynthesisUtterance(text);
  utterance.lang=state.prefs.language;
  speechSynthesis.speak(utterance);
}
function changePage(name) {
  if(activeMic || followUp) stopMic();
  page=name;
  document.querySelectorAll('.page').forEach(n=>n.hidden=n.id!==name);
  document.querySelectorAll('nav button').forEach(n=>{
    if(n.dataset.page===name) n.setAttribute('aria-current','page');
    else n.removeAttribute('aria-current');
  });
  document.title='VoxDesk · '+(name==='home'?'Assistant':name[0].toUpperCase()+name.slice(1));
  window.scrollTo(0,0);
  if(name==='home' && reduced.matches) drawWave(0);
}
document.querySelectorAll('[data-page]').forEach(n=>n.onclick=()=>changePage(n.dataset.page));

function openModal(title) {
  if(activeMic || followUp) stopMic();
  $('modalTitle').textContent=title;
  $('modalError').hidden=true;
  body.replaceChildren();
  if(!modal.open) modal.showModal();
}
function closeModal() {
  if(modal.open) modal.close();
}
$('close').onclick=closeModal;
modal.onclose=()=>{
  if(ticket && !modal.open) {
    stopMic();
    const old=ticket;
    ticket=null;
    api('discard',{ticket:old});
  }
};
function footer(label,action) {
  const row=el('footer');
  const ok=button(label,'primary',async()=>{
    ok.disabled=true;
    try { await action(); } finally { ok.disabled=false; }
  });
  row.append(button('Cancel','secondary',closeModal),ok);
  body.append(row);
  return ok;
}
function dialogField(title, multi, placeholder, max) {
  const label=el('label','',title);
  const input=el(multi?'textarea':'input','field');
  input.placeholder=placeholder;
  input.maxLength=max;
  if(multi) input.rows=4;
  label.append(input);
  body.append(label);
  return input;
}
function preview(r) {
  ticket=r.ticket;
  openModal(state.practice?'Practice · Review only':r.sleep?'Put this laptop to sleep?':
    r.closing?'Close browser windows?':'Review actions');
  const phrase='yes';
  const blocked=r.preview.some(s=>s.problem);
  const handsFree=r.requires_voice && !blocked && !document.hidden;
  const info=state.practice?'Practice only. No actions will run.':
    r.closing?'This includes other windows in the same browser process. Save any unsaved work first.':
    r.sleep?'Save your work first.':'Check the actions below before approving.';
  body.append(el('p','',info));
  const list=el('ol');
  for(const step of r.preview) {
    const li=el('li','',step.label);
    if(step.problem) li.append(el('small','error',step.problem));
    list.append(li);
  }
  body.append(list);
  if(['running','paused'].includes(state.timer.state) && r.preview.some(s=>s.label.includes('minute focus timer'))) {
    body.append(el('p','','Starting a new timer replaces your current session.'));
  }
  const hint=el('p','','Wait for “Listening…”, then say “yes” or “no”.');
  if(handsFree) body.append(hint);
  async function approve(fields) {
    if(!ticket || ticket!==r.ticket) return;
    ticket=null;
    stopMic();
    closeModal();
    await handle(await api('confirm',{ticket:r.ticket,...fields}));
  }
  if(r.requires_voice) {
    const row=el('footer');
    row.append(button('Cancel','secondary',closeModal));
    body.append(row);
  } else {
    const buttonLabel=r.sleep?'Sleep now':r.preview.length===1?'Run action':'Run '+r.preview.length+' steps';
    const ok=footer(buttonLabel,()=>approve({via:r.sleep?'sleep-button':'button'}));
    ok.disabled=blocked;
  }
  if(handsFree) {
    const actions=r.preview.map(s=>s.label.startsWith('Save note · ')?'Save your note':s.label).join(', then ');
    const lead=state.practice?'Practice only. ':'';
    promptThenListen(lead+actions+'. Should I proceed?',{id:ticket,phrase,hint,approve,attempt:0});
  }
}
async function handle(r) {
  if(r.error) {
    const message=[r.reply,r.error].filter(Boolean).join(' ');
    if(page==='home' && !modal.open) feedback(message,true,r.suggestion);
    else problem(message);
    return;
  }
  if(r.preview) return preview(r);
  if(r.view==='help') return palette();
  if(r.view) changePage(r.view);
  if(page==='home') feedback(r.reply);
  else if(r.reply) toast(r.reply);
  speak(r.reply);
}
async function run(text,source='Button',confidence=null,attempt=0) {
  if(!text.trim() || busy) return;
  $('transcript').hidden=source!=='Voice';
  if(source==='Voice') $('transcript').textContent='Heard “'+text+'”';
  if(activeMic || followUp) stopMic();
  busy=true;
  feedback('');
  try {
    const result=await api('command',{text,source,confidence});
    if(source==='Voice' && result.preview?.length && !result.error) {
      await handle(result);
      return;
    }
    if(source==='Voice' && result.retry) {
      if(!modal.open && page==='home' && !document.hidden) {
        retryVoice(result.error,attempt,result.suggestion);
      }
      return;
    }
    await handle(result);
  } finally {busy=false;}
}
function fillCommand(text) {
  closeModal();
  changePage('home');
  run(text,'Voice');
}

function palette() {
  if(!state) return;
  openModal('All commands');
  body.append(el('p','','You can also say “Open” followed by a Start menu app or a website. Connect actions with “then”.'));
  const search=dialogField('Find a command',false,'Search commands…',80);
  const list=el('div','choices');
  const draw=()=>{
    list.replaceChildren();
    for(const s of state.catalog.filter(s=>s.toLowerCase().includes(search.value.toLowerCase()))) {
      const b=button(s,'',()=>fillCommand(s));
      b.append(icon('arrow'));
      list.append(b);
    }
    if(!list.childElementCount) list.append(el('p','','No commands found.'));
  };
  search.oninput=draw;
  draw();
  body.append(list);
  search.focus();
}
$('viewAll').onclick=palette;

function settings() {
  if(!state) return;
  openModal('Settings');
  function select(title,key,options) {
    const label=el('label','',title), control=el('select','field');
    for(const [id,name] of options) control.add(new Option(name,id));
    control.value=state.prefs[key];
    control.onchange=()=>preference(key,control.value);
    label.append(control);
    body.append(label);
  }
  if(state.speech_model) {
    body.append(el('p','',state.speech_model+' · Local recognition. Microphone audio goes only to VoxDesk on this computer.'));
  } else {
    const engines=[['browser','Browser speech']];
    if(state.windows) engines.unshift(['windows','Windows speech · local']);
    select('Microphone engine','engine',engines);
    body.append(el('p','','Browser recognition may use online services. Windows speech uses an installed recognizer.'));
  }
  select('Preferred speech language','language',[['en-IN','English (India)'],['en-US','English (US)'],['en-GB','English (UK)']]);
  body.append(el('p','','Spoken replies use your browser’s voice service. Wait for “Listening…” and say “yes” to approve or “no” to cancel. Press Esc to stop.'));
  body.append(el('p','','Press Ctrl + Space to listen or Ctrl + K to browse commands. Use Esc to cancel listening or dismiss a preview.'));
  body.append(el('p','','Notes and preferences are stored locally. Use a private Windows account on shared computers.'));
  body.append(button('Done','primary',closeModal));
}
$('settings').onclick=settings;
$('theme').onclick=()=>state && preference('theme',state.prefs.theme==='dark'?'light':'dark');
$('voice').onclick=()=>{
  if(!window.speechSynthesis) return problem('Spoken replies are unavailable in this browser.');
  if(state) preference('speak',!state.prefs.speak);
};

function newNote() {
  openModal('New note');
  const value=dialogField('Note',true,'Write something to remember…',2000);
  footer('Save note',async()=>{
    const result=await api('save-note',{body:value.value});
    if(result.error) return problem(result.error);
    $('findNotes').value='';
    renderNotes();
    closeModal();
    toast('Note saved.');
  });
  value.focus();
}
$('newNote').onclick=newNote;
$('newRoutine').onclick=()=>{
  openModal('New routine');
  const name=dialogField('Routine name',false,'Morning review',32);
  const value=dialogField('Commands',true,'Open GitHub then focus for 25 minutes',500);
  body.append(el('p','','Separate steps with “then”. Put a note last because it captures the rest of the sentence.'));
  footer('Save routine',async()=>{
    const result=await api('save-routine',{name:name.value,body:value.value});
    if(result.error) return problem(result.error);
    closeModal();
    toast('Routine saved.');
  });
  name.focus();
};
function removeItem(type,id) {
  const clear=type==='activity';
  openModal((clear?'Clear ':'Delete ')+type+'?');
  body.append(el('p','',clear?'This removes the local activity log. Notes and routines stay saved.':'This entry will be removed from this device.'));
  footer(clear?'Clear activity':'Delete',async()=>{
    const result=await api(clear?'clear':'delete-'+type,{id});
    if(result.error) return problem(result.error);
    closeModal();
    toast(result.reply);
  });
}
$('clear').onclick=()=>removeItem('activity');
function renderNotes() {
  const list=$('noteList');
  list.replaceChildren();
  const search=$('findNotes').value.trim().toLowerCase();
  for(const n of state.notes.filter(n=>n.body.toLowerCase().includes(search))) {
    const card=el('article','panel'), actions=el('div','cardActions');
    actions.append(iconButton('copy','Copy note',async()=>{
      try {await navigator.clipboard.writeText(n.body);toast('Note copied.');}
      catch {toast('Select the note text to copy it.');}
    }),iconButton('trash','Delete note',()=>removeItem('note',n.id)));
    card.append(el('time','',stamp(n.created)),el('p','',n.body),actions);
    list.append(card);
  }
  if(!list.childElementCount) list.append(el('div','panel empty',search?'No matching notes.':'Your first note will appear here.'));
}
$('findNotes').oninput=()=>state && renderNotes();
function renderRoutines() {
  const list=$('routineList');
  list.replaceChildren();
  for(const r of state.routines) {
    const card=el('article','panel'),actions=el('div','cardActions');
    actions.append(button('Review & run','link',()=>run('Run '+r.name),'play'),
      iconButton('trash','Delete '+r.name,()=>removeItem('routine',r.id)));
    card.append(el('h3','',r.name),el('p','muted',r.body),actions);
    list.append(card);
  }
  if(!list.childElementCount) list.append(el('div','panel empty','Create a routine to combine commands.'));
}
function renderHistory(node,limit) {
  node.replaceChildren();
  for(const a of state.activity.slice(0,limit)) {
    const row=el('div','item');
    row.append(icon('check'),el('span','',a.kind),el('small','',a.source),el('time','',stamp(a.created)));
    node.append(row);
  }
  if(!node.childElementCount) node.append(el('div','empty','Your completed actions will appear here.'));
}
function render() {
  $('practice').hidden=!state.practice;
  const prefs=state.prefs, dark=prefs.theme==='dark';
  document.documentElement.dataset.theme=prefs.theme;
  $('theme').replaceChildren(icon(dark?'sun':'moon'));
  $('theme').title=dark?'Switch to light mode':'Switch to dark mode';
  $('theme').setAttribute('aria-label',$('theme').title);
  $('voice').replaceChildren(icon(prefs.speak?'speaker':'mute'),el('span','',prefs.speak?'Voice on':'Voice off'));
  $('voice').setAttribute('aria-label','Spoken replies');
  $('voice').setAttribute('aria-pressed',String(prefs.speak));
  $('clear').disabled=!state.activity.length;
  renderHistory($('history'),50);
  renderHistory($('last'),3);
  renderNotes();
  renderRoutines();
  drawTimer();
  if(reduced.matches) drawWave(0);
}

const quick=[
  ['Open Notepad','notepad','blue'],['Take a screenshot','camera','purple'],
  ['New note','note','gold'],['Open calculator','calc','mint'],
  ['Open GitHub','code','pink'],['Show desktop','monitor','cyan'],
];
for(const [title,symbol,color] of quick) {
  const tile=button('','tile',title==='New note'?newNote:()=>run(title));
  const badge=el('span','badge '+color);
  badge.append(icon(symbol));
  tile.append(badge,el('span','',title),icon('arrow'));
  $('quickGrid').append(tile);
}

for(let i=0;i<12;i++) {
  const tick=document.createElementNS('http://www.w3.org/2000/svg','path');
  tick.setAttribute('d',i%3?'M45 17v4':'M45 16v7');
  tick.setAttribute('transform','rotate('+i*30+' 45 45)');
  $('ticks').append(tick);
}
function drawTimer() {
  if(!state) return;
  const t=state.timer, running=t.state==='running', paused=t.state==='paused';
  let left=selected*60;
  if(running) left=Math.max(0,Math.ceil(t.end-Date.now()/1000-offset));
  if(paused) left=Math.ceil(t.remaining);
  if(t.state==='done' || (running && !left)) left=0;
  const text=String(Math.floor(left/60)).padStart(2,'0')+':'+String(left%60).padStart(2,'0');
  if($('clock').textContent!==text) $('clock').textContent=text;
  $('arc').setAttribute('stroke-dashoffset',String(100*(1-left/(selected*60))));
  const status=left===0?'Complete':running?'Running':paused?'Paused':'Idle';
  if($('timerLabel').textContent!==status || !$('play').dataset.ready) {
    $('timerLabel').textContent=status;
    $('timerLabel').classList.toggle('active',running || left===0);
    $('timerHint').textContent=left===0?'Time for a break':'Focus session';
    $('play').replaceChildren(icon(running && left?'pause':'play'),running && left?'Pause timer':paused?'Resume timer':'Start timer');
    $('play').dataset.ready='yes';
  }
  document.querySelectorAll('[data-min]').forEach(b=>{
    b.setAttribute('aria-pressed',String(Number(b.dataset.min)===selected));
    b.disabled=(running && left>0) || paused;
  });
  if(running && !left && t.end!==lastEnd) {
    lastEnd=t.end;
    toast('Focus session complete. Take a break!');
    speak('Your focus session is complete.');
    refresh();
  }
}
$('play').onclick=()=>{
  if(!state) return;
  const mode=state.timer.state;
  return run(mode==='running'?'Pause timer':mode==='paused'?'Resume timer':'Focus for '+selected+' minutes');
};
$('reset').onclick=()=>run('Reset timer');
document.querySelectorAll('[data-min]').forEach(b=>b.onclick=()=>{
  if(!state) return;
  selected=Number(b.dataset.min);
  if(state.timer.state==='done') state.timer.state='idle';
  drawTimer();
});
setInterval(drawTimer,500);
document.addEventListener('visibilitychange',()=>{if(!document.hidden && !busy) refresh();});

// A user gesture starts a command. Up to two retries and a separate confirmation
// can follow it. Never listen in the background or while the prompt speaks.
let followUp=null;
function cancelFollowUp() {
  if(!followUp) return;
  const previous=followUp;
  followUp=null;
  clearTimeout(previous.timeout);
  window.speechSynthesis?.cancel();
}
function promptThenListen(prompt, confirmation=null, commandAttempt=1) {
  cancelFollowUp();
  if(document.hidden) return;
  const pending={};
  followUp=pending;
  function begin() {
    if(followUp!==pending) return;
    clearTimeout(pending.timeout);
    followUp=null;
    if(document.hidden || activeMic || busy ||
       (confirmation ? !modal.open || ticket!==confirmation.id : modal.open || page!=='home')) return;
    listen(commandAttempt,confirmation);
  }
  const after=()=>{
    if(followUp!==pending) return;
    clearTimeout(pending.timeout);
    pending.timeout=setTimeout(begin,420);
  };
  if(!state.prefs.speak || !window.speechSynthesis) {
    pending.timeout=setTimeout(begin,1550);
    return;
  }
  speechSynthesis.cancel();
  const utterance=new SpeechSynthesisUtterance(prompt);
  utterance.lang=state.prefs.language;
  utterance.onend=after;
  utterance.onerror=after;
  pending.timeout=setTimeout(()=>{
    if(followUp===pending) {speechSynthesis.cancel(); after();}
  },15000);
  speechSynthesis.speak(utterance);
}
function retryVoice(message,attempt,suggestion=null) {
  const retry=attempt<2;
  const detail=message?.startsWith('I couldn’t match')?'I didn’t catch that.':message;
  const next=retry?'I’ll listen once more.':'I couldn’t hear it clearly. Tap the mic to try again.';
  feedback((detail||'I didn’t hear that clearly.')+' '+next,false,suggestion);
  if(retry) {
    const prompt='I didn’t hear that clearly. Please say the command once more.';
    promptThenListen(prompt,null,attempt+1);
  } else {
    speak('I still didn’t catch that. Please tap the microphone and try again.');
  }
}
function micUI(listening,ready=true) {
  $('mic').classList.toggle('listening',listening);
  $('mic').replaceChildren(icon(listening?'stop':'mic'));
  $('mic').setAttribute('aria-label',listening?'Cancel listening':'Start listening');
  $('mic').title=listening?'Cancel listening':'Start listening (Ctrl + Space)';
  $('heading').textContent=listening?(ready?'Listening…':'Starting microphone…'):'How can I help?';
  $('micHint').hidden=listening;
  if(listening) $('transcript').hidden=true;
}
function stopMic() {
  cancelFollowUp();
  const current=activeMic;
  activeMic=null;
  if(!current) return;
  clearTimeout(current.limit);
  clearTimeout(current.poll);
  if(current.engine) current.engine.abort();
  else if(current.session) api('stop-listening',{session:current.session});
  micUI(false);
}
async function listen(attempt=0,confirmation=null) {
  if(activeMic) return stopMic();
  if(!state || busy || document.hidden) return;
  cancelFollowUp();
  const prefs=state.prefs;
  window.speechSynthesis?.cancel();
  if(!attempt) feedback('');
  if(prefs.engine==='browser' && !sessionStorage.getItem('voice-info')) {
    openModal('Use browser speech?');
    body.append(el('p','','Your browser may send audio to its speech service. VoxDesk can listen once more for a retry or confirmation. Press Esc to cancel.'));
    footer('Use microphone',()=>{
      sessionStorage.setItem('voice-info','read');
      closeModal();
      listen();
    });
    return;
  }
  const current={};
  activeMic=current;
  function status(ready) {
    if(current!==activeMic) return;
    micUI(true,ready);
    if(confirmation) confirmation.hint.textContent=ready?
      'Listening… Say “'+confirmation.phrase+'” or “cancel”.':'Starting microphone…';
  }
  status(false);
  function finish(text,error,confidence=null,approval=null) {
    if(activeMic!==current) return;
    activeMic=null;
    clearTimeout(current.limit);
    clearTimeout(current.poll);
    micUI(false);
    if(document.hidden) return;
    if(confirmation) {
      if(ticket!==confirmation.id || !modal.open) return;
      if(error) {
        closeModal();
        feedback(error,true);
        return;
      }
      const heard=(text||'').trim().toLowerCase().replace(/[.!]+$/,'');
      if(heard==='yes' && (confidence===null || confidence>=.65) &&
          (prefs.engine!=='whisper' || approval)) {
        return confirmation.approve({via:'voice',heard,confidence,approval});
      }
      if(['no','cancel','stop','do not proceed'].includes(heard)) {
        closeModal();
        feedback('Cancelled.');
        return;
      }
      if(confirmation.attempt===0) {
        confirmation.attempt++;
        confirmation.hint.textContent='Please say “yes” to approve, or “no” to cancel.';
        return promptThenListen('I didn’t catch your answer. Should I proceed?',confirmation);
      }
      closeModal();
      feedback('I didn’t hear yes. Nothing was done.');
      return;
    }
    if(error) {
      problem(error);
      speak('The microphone is unavailable. Check microphone and speech settings.');
      return;
    }
    if(!text) return retryVoice('I didn’t hear a command.',attempt);
    run(text,'Voice',confidence,attempt);
  }
  if(prefs.engine==='whisper') {
    const controller=new AbortController();
    current.engine=controller;
    try {
      const result=await localTurn({
        signal:controller.signal,nonce:session,ticket:confirmation?.id,ready:()=>status(true),
        processing:()=>{
          if(current!==activeMic) return;
          $('heading').textContent='Recognizing…';
          if(confirmation) confirmation.hint.textContent='Checking your answer…';
        }
      });
      finish(result.text,result.error,result.confidence,result.approval);
    } catch(e) {
      if(!controller.signal.aborted) finish('',e.message||'Microphone error. Try again.');
    }
    return;
  }
  if(prefs.engine==='windows') {
    current.session=crypto.randomUUID();
    const params={session:current.session};
    async function checkReady() {
      if(current!==activeMic) return;
      const response=await api('listen-status',params);
      if(current!==activeMic) return;
      if(response.ready) status(true);
      else if(!response.error) current.poll=setTimeout(checkReady,180);
    }
    current.poll=setTimeout(checkReady,180);
    const result=await api('listen',{...params,language:prefs.language,confirming:!!confirmation});
    finish(result.text,result.error,result.confidence??null);
    return;
  }
  const Speech=window.SpeechRecognition || window.webkitSpeechRecognition;
  if(!Speech) return finish('', 'Speech recognition is unavailable here. Choose another engine in Settings or check microphone permissions.');
  try {
    const recognition=current.engine=new Speech();
    recognition.lang=prefs.language;
    recognition.continuous=false;
    recognition.interimResults=false;
    recognition.onstart=()=>status(true);
    recognition.onresult=e=>{
      const first=e.results[0][0];
      finish(first.transcript.trim(),null,Number.isFinite(first.confidence)?first.confidence:null);
    };
    recognition.onerror=e=>finish('',({
      'not-allowed':'Microphone access is blocked. Allow microphone access in browser settings.',
      'service-not-allowed':'Browser speech is blocked. Check permissions or switch engines.',
      'audio-capture':'No microphone detected. Check your microphone input device.',
      'network':'Browser speech could not connect. Try a different speech engine in Settings.',
      'language-not-supported':'Choose another English speech language in Settings.',
    })[e.error]);
    recognition.onend=()=>finish('');
    current.limit=setTimeout(()=>{
      if(activeMic===current) {finish('');recognition.abort();}
    },18000);
    recognition.start();
  } catch {finish('','Cannot start the microphone. Check your speech settings.');}
}
$('mic').onclick=()=>listen();
document.addEventListener('visibilitychange',()=>{
  if(document.hidden) {
    stopMic();
    if(ticket) closeModal();
  }
});
window.addEventListener('pagehide',stopMic);
document.addEventListener('keydown',e=>{
  if(modal.open || e.repeat) return;
  if(e.key==='Escape') {
    if(activeMic || followUp) feedback('Listening cancelled.');
    return stopMic();
  }
  if(e.ctrlKey && e.code==='Space') {
    e.preventDefault();
    if(page!=='home') changePage('home');
    listen();
  } else if(e.ctrlKey && e.key.toLowerCase()==='k') {
    e.preventDefault();
    palette();
  } else if(e.key==='/' && !['INPUT','TEXTAREA','SELECT'].includes(e.target.tagName)) {
    e.preventDefault();changePage('home');listen();
  }
});

// Two families of translucent curves. This is decorative, never a microphone meter.
const canvas=$('wave'), ctx=canvas.getContext('2d'), reduced=matchMedia('(prefers-reduced-motion: reduce)');
function drawWave(ms) {
  const w=canvas.clientWidth, h=canvas.clientHeight;
  if(!w || !h || !ctx) return;
  const ratio=Math.min(window.devicePixelRatio || 1,2);
  if(canvas.width!==Math.round(w*ratio) || canvas.height!==Math.round(h*ratio)) {
    canvas.width=Math.round(w*ratio);canvas.height=Math.round(h*ratio);
    ctx.setTransform(ratio,0,0,ratio,0,0);
  }
  const light=document.documentElement.dataset.theme==='light';
  const amplitude=h*(activeMic ? .349 : .26), t=ms*.00052;
  ctx.clearRect(0,0,w,h);
  ctx.globalCompositeOperation=light?'source-over':'lighter';
  const palette=light?['#156cc5','#674fff','#9345e7','#6541ea','#048dc4']:['#247add','#6342ff','#b34af8','#5648fb','#1baae7'];
  const g=ctx.createLinearGradient(0,0,w,0);
  for(const [i,c] of palette.entries()) g.addColorStop(i/4,c);
  ctx.strokeStyle=g;
  for(let family=0;family<2;family++) {
    for(let row=0;row<32;row++) {
      const d=row/31, r=d-.5;
      ctx.globalAlpha=(light ? .16 : .145)*(.35+.65*Math.cos(r*Math.PI))*(family ? .78 : 1);
      ctx.lineWidth=(row===15?1.45:.93);
      ctx.beginPath();
      for(let x=0;x<=w+3;x+=3) {
        const u=x/w, coord=(u-.5)*2, env=Math.pow(Math.sin(Math.PI*Math.min(1,u)),.68);
        const f=coord*9.4+t*(family?1:-1)+family*2.7;
        const value=Math.sin(f+r*1.6)*(.7+.21*Math.cos(f*.7+t*.2))+
          Math.cos(5.3*coord+family*3.1-t*.6)*.42+r*.92*Math.sin(6*coord+family*2+t);
        const y=h/2+amplitude*env*value;
        if(x===0)ctx.moveTo(x,y);else ctx.lineTo(x,y);
      }
      ctx.stroke();
    }
  }
  ctx.globalCompositeOperation='source-over';ctx.globalAlpha=1;
}
let lastFrame=-1000;
function animate(ms) {
  if(reduced.matches) return;
  if(page==='home' && ms-lastFrame>(activeMic?32:66)) {
    lastFrame=ms;
    drawWave(ms);
  }
  requestAnimationFrame(animate);
}
function motion() {
  if(reduced.matches) drawWave(0);
  else requestAnimationFrame(animate);
}
reduced.addEventListener('change',motion);
window.addEventListener('resize',()=>drawWave(0));
motion();
refresh();
