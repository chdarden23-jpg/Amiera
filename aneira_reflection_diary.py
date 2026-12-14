"""ANEIRA Daily Reflection Diary — isolated installation on extracted application assets.

Original reflection questions JSON, authentication, storage subsystem, and all
other features are untouched. Existing records retain their original key/date
and boxes/answers shape; only their list cardinality becomes flexible.
"""
from pathlib import Path
import hashlib

MARKER = "ANEIRA_DAILY_REFLECTION_DIARY_V1"

DIARY_HTML = r'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="robots" content="noindex,nofollow"><meta name="theme-color" content="#27142F">
<title>Daily Reflection Diary | ANEIRA</title>
<link rel="stylesheet" href="/dashboard/toolbox.css">
<script src="/dashboard/toolbox.js" defer></script>
</head>
<body data-toolbox="reflections">
<header class="top"><a href="/dashboard/" class="brand">ANEIRA</a><span>My ANEIRA</span><a href="/dashboard/">Member Home</a></header>
<main class="shell diary-shell">
<nav class="tool-nav" aria-label="Daily Toolbox"><a href="/dashboard/daily-check-in">Daily Check-In</a><a href="/daily-routines">Daily Routines</a><a href="/goals">My Goals &amp; Progress</a></nav>
<section class="diary-panel" aria-labelledby="diary-title">
<header class="diary-heading"><h1 id="diary-title">Daily Reflection Diary</h1><label class="diary-date">DATE <input type="date" id="ref-date"></label></header>
<fieldset class="diary-modes" aria-label="Writing style">
<legend>CHOOSE YOUR WRITING STYLE</legend>
<label><input type="radio" name="diary-mode" value="guided" checked><span>Guided Reflection</span></label>
<label><input type="radio" name="diary-mode" value="free"><span>My Own Entry</span></label>
</fieldset>
<form id="ref-form" novalidate>
<div id="ref-entries" class="diary-entries"></div>
<div class="diary-actions"><button type="button" id="ref-add" class="diary-add">+ Add Another Reflection</button><button class="gold diary-save" type="submit">Save Reflections</button></div>
</form>
</section>
<details class="diary-history"><summary>Saved History</summary><div id="ref-history"></div></details>
<p id="message" role="status" aria-live="polite"></p>
</main>
<template id="ref-entry-template">
<section class="reflection-box diary-entry">
<div class="diary-entry-label">REFLECTION <span class="diary-entry-number"></span></div>
<div class="diary-guided">
<div class="diary-selectors">
<label class="q">Topic<select class="ref-topic" aria-label="Reflection topic"></select></label>
<label class="q">Question<select class="ref-question" aria-label="Reflection question"></select></label>
</div>
<label class="q ref-custom-wrap" hidden>Your question<input class="ref-custom" maxlength="500" placeholder="Write your own question"></label>
</div>
<div class="diary-paper">
<div class="diary-paper-heading"><span>ANEIRA</span><span class="diary-paper-date"></span></div>
<p class="ref-question-full" aria-live="polite"></p>
<label class="diary-ink-label">Your reflection<textarea class="diary-ink" rows="6" maxlength="8000" placeholder="Begin writing here..." aria-label="Your reflection"></textarea></label>
<div class="diary-paper-footer">PERSONAL REFLECTION</div>
</div>
</section>
</template>
<!-- ANEIRA_DAILY_REFLECTION_DIARY_V1 -->
</body></html>'''

DIARY_JS = r'''
if(mode==='reflections'){
 const dateInput=$('ref-date'),form=$('ref-form'),entryHost=$('ref-entries');
 const addButton=$('ref-add'),template=$('ref-entry-template');
 let entries=[],boxes=[],activeBox=null;
 dateInput.value=localDate();
 const library=ANEIRA_REFLECTION_LIBRARY;
 const topicMap=new Map(library.topics.map(t=>[t.topic_id,t]));
 const ownTopic=topicMap.get('my_own_reflection');
 if(!ownTopic)throw Error('Existing personal reflection category unavailable');
 const option=(value,label)=>{const el=document.createElement('option');el.value=value;el.textContent=label;return el;};
 const radio=()=>document.querySelector('input[name="diary-mode"]:checked');
 const syncMode=()=>{if(activeBox){const input=document.querySelector('input[name="diary-mode"][value="'+activeBox.mode+'"]');if(input)input.checked=true;}};
 const activate=box=>{activeBox=box;syncMode();};
 const selectQuestion=(box,topicId,questionId)=>{
  const topic=topicMap.get(topicId)||library.topics[box.index%library.topics.length];
  box.topic.value=topic.topic_id;
  box.question.replaceChildren(...topic.questions.map(q=>option(q.question_id,q.question_text)));
  if(topic.topic_id==='my_own_reflection')box.question.append(option('custom','Write my own question'));
  if(questionId && [...box.question.options].some(x=>x.value===questionId))box.question.value=questionId;
  box.customWrap.hidden=box.question.value!=='custom';
  box.fullQuestion.textContent=box.question.value==='custom'?'Your own question':(topicMap.get(box.topic.value)?.questions.find(q=>q.question_id===box.question.value)?.question_text||'');
 };
 const setMode=(box,next)=>{
  box.mode=next==='free'?'free':'guided';
  box.guided.hidden=box.mode==='free';
  box.fullQuestion.hidden=box.mode==='free';
  box.element.classList.toggle('is-free',box.mode==='free');
 };
 const makeBox=(index,next='guided')=>{
  const element=template.content.firstElementChild.cloneNode(true);
  element.dataset.reflectionBox=String(index);
  element.querySelector('.diary-entry-number').textContent=String(index+1).padStart(2,'0');
  const box={index,element,
   topic:element.querySelector('.ref-topic'),question:element.querySelector('.ref-question'),
   guided:element.querySelector('.diary-guided'),customWrap:element.querySelector('.ref-custom-wrap'),
   custom:element.querySelector('.ref-custom'),fullQuestion:element.querySelector('.ref-question-full'),
   answer:element.querySelector('.diary-ink'),paperDate:element.querySelector('.diary-paper-date'),mode:'guided'};
  box.answer.name='q'+index;
  box.answer.id='diary-entry-'+index;
  box.topic.setAttribute('aria-label','Reflection '+(index+1)+' topic');
  box.question.setAttribute('aria-label','Reflection '+(index+1)+' question');
  box.answer.setAttribute('aria-label','Reflection '+(index+1)+' writing area');
  box.topic.replaceChildren(...library.topics.map(t=>option(t.topic_id,t.topic_name)));
  box.topic.addEventListener('change',()=>{activate(box);selectQuestion(box,box.topic.value);});
  box.question.addEventListener('change',()=>{activate(box);selectQuestion(box,box.topic.value,box.question.value);});
  box.element.addEventListener('focusin',()=>activate(box));
  box.element.addEventListener('click',()=>activate(box));
  selectQuestion(box,library.topics[index%library.topics.length].topic_id);
  setMode(box,next);
  box.paperDate.textContent=dateInput.value;
  entryHost.appendChild(element);
  boxes.push(box);
  if(!activeBox)activate(box);
  return box;
 };
 const showNext=()=>{
  const hidden=boxes.find(b=>b.element.hidden);
  if(hidden){hidden.element.hidden=false;activate(hidden);hidden.element.scrollIntoView({block:'nearest'});return;}
  const next=makeBox(boxes.length,radio()?.value||'guided');
  next.element.hidden=false;activate(next);
  next.element.scrollIntoView({block:'nearest'});
 };
 const fill=()=>{
  const item=entries.find(x=>x.local_date===dateInput.value);
  entryHost.replaceChildren();boxes=[];activeBox=null;
  const savedBoxes=Array.isArray(item?.boxes)?item.boxes:null;
  const answers=Array.isArray(item?.answers)?item.answers:[];
  const count=Math.max(1,savedBoxes?.length||0,answers.length);
  for(let i=0;i<count;i++){
   const saved=savedBoxes?.[i];
   const oldAnswer=answers[i]||'';
   const free=!!(saved&&saved.topic_id==='my_own_reflection'&&saved.question_id==='custom'&&!saved.question_text);
   const box=makeBox(i,free?'free':'guided');
   if(saved){
    selectQuestion(box,saved.topic_id,saved.question_id);
    box.custom.value=saved.is_predefined===false?(saved.question_text||''):'';
    box.answer.value=saved.response_text||'';
   }else if(oldAnswer){
    // Legacy four-slot records keep their exact written answer and question.
    selectQuestion(box,'my_own_reflection','custom');
    box.custom.value=(item.questions||[])[i]||LEGACY_REFLECTION_QUESTIONS[i]||'';
    box.answer.value=oldAnswer;
   }else{
    box.custom.value='';box.answer.value='';
   }
   box.paperDate.textContent=dateInput.value;
   box.element.hidden=i!==0;
  }
  if(boxes[0])activate(boxes[0]);
  addButton.textContent=boxes.some(b=>b.element.hidden)?'+ View Another Saved Reflection':'+ Add Another Reflection';
 };
 const render=()=>{
  const el=$('ref-history');el.replaceChildren();
  if(!entries.length){el.textContent='No saved reflections.';return;}
  for(const r of [...entries].sort((a,b)=>b.local_date.localeCompare(a.local_date))){
   const row=document.createElement('div');row.className='entry';
   const button=document.createElement('button');button.type='button';button.textContent=r.local_date;
   button.addEventListener('click',()=>{dateInput.value=r.local_date;fill();window.scrollTo({top:0,behavior:'smooth'});});
   row.append(button);
   const info=document.createElement('span');
   const count=(r.answers||[]).filter(v=>typeof v==='string'&&v.trim()).length;
   info.textContent=' '+count+' saved '+(count===1?'reflection':'reflections');
   row.append(info);el.append(row);
  }
 };
 async function load(){const res=await api(refBase);entries=res.entries||[];render();fill();}
 document.querySelectorAll('input[name="diary-mode"]').forEach(control=>control.addEventListener('change',()=>{
  if(!control.checked||!activeBox)return;
  setMode(activeBox,control.value);
 }));
 dateInput.addEventListener('change',fill);
 addButton.addEventListener('click',()=>{showNext();addButton.textContent=boxes.some(b=>b.element.hidden)?'+ View Another Saved Reflection':'+ Add Another Reflection';});
 form.addEventListener('submit',async e=>{
  e.preventDefault();
  const savedBoxes=boxes.map(box=>{
   if(box.mode==='free'){
    return {topic_id:ownTopic.topic_id,topic_name:ownTopic.topic_name,question_id:'custom',
      question_text:'',is_predefined:false,response_text:box.answer.value};
   }
   const topic=topicMap.get(box.topic.value),id=box.question.value;
   const predefined=topic.questions.find(q=>q.question_id===id);
   return {topic_id:topic.topic_id,topic_name:topic.topic_name,question_id:id,
    question_text:predefined?predefined.question_text:box.custom.value.trim(),
    is_predefined:!!predefined,response_text:box.answer.value};
  });
  if(!savedBoxes.some(x=>x.response_text.trim())){say('Write a reflection before saving.');return;}
  try{
   await api(refBase,'POST',{local_date:dateInput.value,answers:savedBoxes.map(x=>x.response_text),boxes:savedBoxes});
   await load();say('Daily Reflection Diary saved.');
  }catch(e){fail(e);}
 });
 load().catch(fail);
}
'''
DIARY_CSS = r'''
/* ANEIRA_DAILY_REFLECTION_DIARY_V1 — scoped exclusively to /daily-reflections */
body[data-toolbox="reflections"]{background:radial-gradient(ellipse at 48% 6%,#51305c 0%,#311a3d 44%,#21132d 100%);color:#f8edda;min-height:100dvh}
body[data-toolbox="reflections"] .top{background:#27142f;border-bottom:1px solid #c9a86a;color:#f8ebcf}
body[data-toolbox="reflections"] .top a,body[data-toolbox="reflections"] .top span{color:#f4e5c5}
body[data-toolbox="reflections"] .diary-shell{max-width:860px;padding:15px clamp(11px,3vw,25px) calc(55px + env(safe-area-inset-bottom,0px))}
body[data-toolbox="reflections"] .tool-nav{gap:7px;margin:0 0 15px}
body[data-toolbox="reflections"] .tool-nav a{background:#3c2149;color:#f4e6cd;border:1px solid #bd9854;border-radius:22px;font:600 12px/1.2 system-ui,-apple-system,sans-serif;padding:9px 6px;flex:1 1 130px}
body[data-toolbox="reflections"] .diary-panel{background:linear-gradient(158deg,#4b2857,#2e193c 65%,#24132f);border:1px solid #c8a363;border-radius:19px;padding:clamp(13px,3vw,27px);box-shadow:0 14px 45px #0e071b66}
body[data-toolbox="reflections"] .diary-heading{display:flex;align-items:center;justify-content:space-between;gap:14px;margin:0 0 14px}
body[data-toolbox="reflections"] h1{font:400 clamp(25px,4.3vw,37px)/1.17 Georgia,serif;letter-spacing:-.02em;color:#f6dcaa;margin:0}
body[data-toolbox="reflections"] .diary-date{display:grid;gap:2px;color:#ead2a4;font:700 10px system-ui,sans-serif;letter-spacing:.1em;min-width:125px}
body[data-toolbox="reflections"] .diary-date input{width:145px;max-width:100%;background:#f8efdd;color:#402848;border:1px solid #cdad79;border-radius:8px;font:500 13px system-ui,sans-serif;min-height:36px;padding:6px}
body[data-toolbox="reflections"] .diary-modes{border:0;margin:0 0 13px;padding:0;display:flex;flex-wrap:wrap;column-gap:19px;row-gap:7px;min-width:0}
body[data-toolbox="reflections"] .diary-modes legend{font:700 10px/1.5 system-ui,sans-serif;letter-spacing:.1em;color:#e2c998;padding:0 0 5px}
body[data-toolbox="reflections"] .diary-modes label{display:flex;align-items:center;gap:7px;color:#f5e8d5;font:500 13px/1.3 system-ui,sans-serif;white-space:nowrap;cursor:pointer}
body[data-toolbox="reflections"] .diary-modes input{appearance:none;width:16px;height:16px;flex:0 0 16px;border:1px solid #e5c47e;border-radius:4px;background:#2f1b3b;margin:0;position:relative}
body[data-toolbox="reflections"] .diary-modes input:checked{background:#e2bf79;border-color:#e2bf79}
body[data-toolbox="reflections"] .diary-modes input:checked:after{content:"✓";color:#311936;position:absolute;left:2px;top:-3px;font:bold 16px system-ui}
body[data-toolbox="reflections"] .reflection-box{border:0;padding:0 0 13px;margin:0 0 10px;display:block}
body[data-toolbox="reflections"] .reflection-box[hidden]{display:none!important}
body[data-toolbox="reflections"] .diary-entry-label{font:700 10px system-ui,sans-serif;color:#e0c18b;letter-spacing:.14em;margin:4px 0 8px}
body[data-toolbox="reflections"] .diary-guided{margin:0 0 10px}
body[data-toolbox="reflections"] .diary-guided[hidden],body[data-toolbox="reflections"] .ref-question-full[hidden]{display:none!important}
body[data-toolbox="reflections"] .diary-selectors{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:8px;align-items:end}
body[data-toolbox="reflections"] .diary-selectors .q,body[data-toolbox="reflections"] .ref-custom-wrap{font:600 11px/1.4 system-ui,sans-serif;color:#f2e5cc;margin:0;display:grid;gap:4px}
body[data-toolbox="reflections"] .reflection-box select,body[data-toolbox="reflections"] .reflection-box input.ref-custom{width:100%;min-width:0;max-width:100%;font:400 14px system-ui,sans-serif;min-height:42px;background:#fff9ef;border:1px solid #d6b576;color:#36223b;border-radius:9px;padding:8px}
body[data-toolbox="reflections"] .ref-custom-wrap{margin-top:8px}
body[data-toolbox="reflections"] .diary-paper{position:relative;isolation:isolate;overflow:hidden;background:linear-gradient(120deg,#fff9ee 0%,#fcf5e7 53%,#f6ecda 100%);border:1px solid #dbb975;border-radius:4px 17px 6px 4px;box-shadow:inset 4px 0 #e5d5b6,0 11px 22px #1a0b2580;color:#40283f;padding:18px clamp(14px,3.5vw,28px) 12px}
body[data-toolbox="reflections"] .diary-paper:before{content:"";position:absolute;inset:0 auto 0 6px;width:1px;background:#d5b67d77;pointer-events:none}
body[data-toolbox="reflections"] .diary-paper-heading{display:flex;align-items:center;justify-content:space-between;gap:6px;padding-bottom:9px;border-bottom:1px solid #cfae75a6;color:#a17b43;font:700 10px/1.5 system-ui,sans-serif;letter-spacing:.13em}
body[data-toolbox="reflections"] .diary-paper-date{font-weight:500;letter-spacing:.06em;color:#796552}
body[data-toolbox="reflections"] .ref-question-full{background:transparent;border:0;border-radius:0;padding:10px 0 5px;margin:0;font:italic 400 clamp(16px,2.4vw,20px)/1.4 Georgia,serif;color:#50364d;white-space:normal;overflow-wrap:anywhere}
body[data-toolbox="reflections"] .diary-ink-label{display:block;margin:0;color:#755e69;font:600 10px/1.4 system-ui,sans-serif;letter-spacing:.06em}
body[data-toolbox="reflections"] textarea.diary-ink{display:block;resize:vertical;width:100%;min-height:192px;max-width:100%;border:0;border-radius:0;outline-offset:0;box-shadow:none;background:repeating-linear-gradient(to bottom,transparent 0,transparent 31px,#d5c6b58c 31px,#d5c6b58c 32px);font:400 17px/32px Georgia,serif;color:#39283d;padding:0 2px;margin:7px 0 0;letter-spacing:0;overflow-y:auto;overflow-wrap:anywhere}
body[data-toolbox="reflections"] textarea.diary-ink:focus{outline:2px solid #b68b53;outline-offset:3px}
body[data-toolbox="reflections"] textarea.diary-ink::placeholder{color:#988b90;opacity:.8}
body[data-toolbox="reflections"] .diary-paper-footer{font:600 9px system-ui,sans-serif;letter-spacing:.15em;color:#a48a6d;text-align:right;margin-top:11px}
body[data-toolbox="reflections"] .diary-actions{display:flex;justify-content:space-between;gap:10px;flex-wrap:wrap;align-items:center;margin-top:4px}
body[data-toolbox="reflections"] .diary-actions button{min-height:43px;padding:10px 15px;border-radius:22px;font:600 13px/1.2 system-ui,-apple-system,sans-serif}
body[data-toolbox="reflections"] .diary-add{border:1px solid #c8a260;color:#f3e3c4;background:transparent}
body[data-toolbox="reflections"] .diary-save{background:#e1bb71;border:1px solid #d7a955;color:#382443}
body[data-toolbox="reflections"] .diary-history{margin:14px 0 0;border:1px solid #a68555;border-radius:13px;background:#35213f;color:#f5e6ca;padding:12px 15px}
body[data-toolbox="reflections"] .diary-history summary{font:600 14px system-ui,sans-serif;cursor:pointer}
body[data-toolbox="reflections"] .diary-history .entry{font:13px system-ui,sans-serif;border-color:#6d5078}
body[data-toolbox="reflections"] .diary-history button{margin:0 8px 0 0;font:500 12px system-ui,sans-serif;color:#36233a;background:#fbf2e3}
body[data-toolbox="reflections"] #message{color:#f4d6a2;font:13px system-ui,sans-serif;padding:0 8px}
@media(max-width:600px){
 body[data-toolbox="reflections"] .top{padding:10px 12px}
 body[data-toolbox="reflections"] .top .brand{font-size:19px}
 body[data-toolbox="reflections"] .diary-shell{padding:9px 8px 35px}
 body[data-toolbox="reflections"] .tool-nav{gap:5px;margin-bottom:9px}
 body[data-toolbox="reflections"] .tool-nav a{flex:1 1 0;min-width:0;font-size:10px;padding:9px 2px}
 body[data-toolbox="reflections"] .diary-panel{padding:12px 11px;border-radius:14px}
 body[data-toolbox="reflections"] .diary-heading{gap:9px;margin-bottom:12px}
 body[data-toolbox="reflections"] h1{font-size:clamp(23px,6.4vw,29px)}
 body[data-toolbox="reflections"] .diary-date{min-width:118px}
 body[data-toolbox="reflections"] .diary-date input{width:125px;font-size:12px}
 body[data-toolbox="reflections"] .diary-modes{gap:8px 15px}
 body[data-toolbox="reflections"] .diary-modes label{font-size:12px}
 body[data-toolbox="reflections"] .diary-selectors{gap:6px}
 body[data-toolbox="reflections"] .diary-selectors .q{font-size:10px}
 body[data-toolbox="reflections"] .reflection-box select{font-size:13px;min-height:41px;padding:7px 5px}
 body[data-toolbox="reflections"] .diary-paper{padding:15px 13px 10px}
 body[data-toolbox="reflections"] textarea.diary-ink{font-size:16px}
 body[data-toolbox="reflections"] .diary-actions{gap:7px}
 body[data-toolbox="reflections"] .diary-actions button{font-size:12px;padding:9px 11px}
}
@media(max-width:375px){
 body[data-toolbox="reflections"] .diary-heading{align-items:flex-start}
 body[data-toolbox="reflections"] h1{font-size:22px}
 body[data-toolbox="reflections"] .diary-date{min-width:110px}
 body[data-toolbox="reflections"] .diary-date input{width:118px}
 body[data-toolbox="reflections"] .diary-actions button{font-size:11px}
}
@media print{
 body[data-toolbox="reflections"]{background:white}
 body[data-toolbox="reflections"] .diary-panel{background:white;border:0;box-shadow:none}
 body[data-toolbox="reflections"] .diary-ink{background:transparent}
}
'''

def install_daily_reflection_diary(root: Path) -> None:
    root=Path(root)
    paths={
      'html':root/'dashboard/toolbox_reflections.html',
      'js':root/'dashboard/toolbox.js',
      'css':root/'dashboard/toolbox.css',
      'backend':root/'dashboard/toolbox.py',
      'home':root/'dashboard/index.html',
      'library':root/'dashboard/reflection_questions.json'
    }
    assert all(p.is_file() for p in paths.values()), "Diary: existing asset missing"
    content={name:p.read_text(encoding='utf-8') for name,p in paths.items()}
    before_library=hashlib.sha256(paths['library'].read_bytes()).hexdigest()
    if all(MARKER in content[n] for n in ('html','js','css','backend','home')):
        return
    if any(MARKER in content[n] for n in ('html','js','css','backend','home')):
        raise RuntimeError('Diary: partial installation refused')

    old_html=content['html']
    assert old_html.count('data-toolbox="reflections"')==1
    assert old_html.count('class="reflection-box"')==4
    assert old_html.count('<h1>Daily Reflections</h1>')==1
    assert old_html.count('id="ref-history"')==1

    old_js=content['js']
    js_start="if(mode==='reflections'){"
    js_end="if(mode==='routines'){"
    assert old_js.count(js_start)==1 and old_js.count(js_end)==1
    start=old_js.index(js_start)
    end=old_js.index(js_end,start)
    old_segment=old_js[start:end]
    assert "ANEIRA_REFLECTION_LIBRARY" in old_js[:start]
    assert "topicMap=new Map" in old_segment
    assert "savedBoxes.map" in old_segment
    assert "LEGACY_REFLECTION_QUESTIONS" in old_segment
    new_js=old_js[:start]+"/* "+MARKER+" */\n"+DIARY_JS+"\n"+old_js[end:]

    old_backend=content['backend']
    before_answers="answers:list[str]=Field(min_length=4,max_length=4)"
    before_boxes="boxes:list[ReflectionBox]|None=Field(default=None,min_length=4,max_length=4)"
    assert old_backend.count(before_answers)==1 and old_backend.count(before_boxes)==1
    new_backend=old_backend.replace(before_answers,"answers:list[str]=Field(min_length=1)",1)
    new_backend=new_backend.replace(before_boxes,"boxes:list[ReflectionBox]|None=Field(default=None,min_length=1)",1)
    new_backend=new_backend.replace("class ReflectionSave(BaseModel):", "# "+MARKER+"\nclass ReflectionSave(BaseModel):",1)
    # Strict cardinality validation prevents malformed variable-size saves from
    # corrupting a date record or returning an internal indexing error.
    size_check="    prior=storage.load(user,'dashboard_daily_reflection',p.local_date) or {}"
    assert new_backend.count(size_check)==1
    new_backend=new_backend.replace(size_check,
        "    if p.boxes is not None and len(p.boxes)!=len(p.answers):\n"
        "        raise HTTPException(422,'Reflection count mismatch')\n"
        +size_check,1)
    legacy_anchor="    elif 'boxes' in prior:\n        # Legacy callers update answers without silently deleting the chosen questions."
    assert new_backend.count(legacy_anchor)==1
    new_backend=new_backend.replace(legacy_anchor,
        "    elif 'boxes' in prior:\n"
        "        if len(prior['boxes'])!=len(p.answers):raise HTTPException(422,'Reflection count mismatch')\n"
        "        # Legacy callers update answers without silently deleting the chosen questions.",1)
    assert "topic=topics.get(box.topic_id)" in new_backend
    assert "storage.save(user,'dashboard_daily_reflection',p.local_date,data)" in new_backend

    old_home=content['home']
    nav='<a href="/daily-reflections">Daily Reflections</a>'
    assert old_home.count(nav)==1
    new_home=old_home.replace(nav,'<a href="/daily-reflections">Daily Reflection Diary</a><!-- '+MARKER+' -->',1)

    updated={'html':DIARY_HTML,'js':new_js,'css':content['css']+'\n'+DIARY_CSS,
             'backend':new_backend,'home':new_home}
    assert DIARY_HTML.count('id="ref-entries"')==1
    assert DIARY_HTML.count('class="diary-ink"')==1
    assert DIARY_JS.count("if(mode==='reflections'){")==1
    assert "library.topics.map" in DIARY_JS
    assert "refBase,'POST'" in DIARY_JS
    assert "const count=Math.max(1," in DIARY_JS
    assert before_library==hashlib.sha256(paths['library'].read_bytes()).hexdigest()
    for key,data in updated.items():
        paths[key].write_text(data,encoding='utf-8')
    assert before_library==hashlib.sha256(paths['library'].read_bytes()).hexdigest()
    assert all(MARKER in paths[n].read_text(encoding='utf-8') for n in updated)
