"""ANEIRA Luxury Reflection Diary V2.

Strictly scoped follow-up installer. The original diary installer establishes the
existing record model and the exact 90 engineered questions before this module
runs. This module changes only the diary page, diary JS section, scoped CSS,
and the reflection-box metadata fields within the canonical save API.
"""
from __future__ import annotations
from pathlib import Path
import base64
import io
import zipfile
import hashlib

MARKER = 'ANEIRA_LUXURY_REFLECTION_DIARY_V2'
ASSET_NAMES = (
    'cover.webp', 'index.webp', 'champagne_gold.webp',
    'champagne_gold_thumb.webp', 'rose_champagne_thumb.webp',
    'plum_luxe_thumb.webp', 'emerald_gold_thumb.webp',
    'sapphire_royale_thumb.webp', 'sunset_glow_thumb.webp',
)

def _art_strips(asset: str, breaks: tuple[int, ...]) -> str:
    # A slice is a viewport onto the original JPEG, not a re-encoded bitmap.
    # One image URL is shared by all slices, including the existing name mask.
    url = '/dashboard/aneira-diary-assets/' + asset
    def strip(x: int, top: int, w: int, h: int, edge: str = '') -> str:
        return (
            f'<svg class="diary-art-strip {edge}" viewBox="{x} {top} {w} {h}" '
            'preserveAspectRatio="none" aria-hidden="true" focusable="false">'
            f'<image href="{url}" width="709" height="1536"/></svg>'
        )

    return ''.join(
        '<span>' + strip(0, top, 709, end-top) +
        strip(0, top, 6, end-top, 'diary-art-edge-left') +
        strip(703, top, 6, end-top, 'diary-art-edge-right') + '</span>'
        for top, end in zip(breaks, breaks[1:])
    )


HTML = r'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="robots" content="noindex,nofollow"><meta name="theme-color" content="#28102b">
<title>Daily Reflection Diary | ANEIRA</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Allura&family=Caveat:wght@400;500;600&family=Dancing+Script:wght@400;500&family=Great+Vibes&family=Marck+Script&family=Parisienne&display=swap" rel="stylesheet">
<link rel="stylesheet" href="/dashboard/toolbox.css?v=locked-diary-art-3">
<script src="/dashboard/toolbox.js?v=locked-diary-art-3" defer></script>
</head>
<body data-toolbox="reflections" class="aneira-luxe-diary">
<header class="top"><a href="/dashboard/" class="brand">ANEIRA</a><span>My ANEIRA</span><a href="/dashboard/">Member Home</a></header>
<main class="diary-world">
<nav class="tool-nav" aria-label="Daily Toolbox"><a href="/dashboard/daily-check-in">Daily Check-In</a><a href="/daily-routines">Daily Routines</a><a href="/goals">My Goals &amp; Progress</a></nav>
<dialog id="diary-name-dialog" class="diary-name-dialog" aria-label="Journal personalization"><form id="diary-name-form"><h2>Personalize Your Journal</h2><label for="diary-name-input">First name from your ANEIRA account</label><input id="diary-name-input" name="name" type="text" required maxlength="70" autocomplete="given-name" placeholder="First name"><button type="submit">Continue to My Journal</button><p id="diary-name-error" role="alert" aria-live="polite"></p></form></dialog>
<section id="diary-cover-stage" class="diary-cover-stage" aria-label="Personalized journal cover">
 <button type="button" id="diary-cover" class="diary-cover" aria-label="Open your Reflection Diary">
  <span class="diary-approved-cover-art" aria-hidden="true">''' + _art_strips('approved-cover.jpg', (0,26,200,230,1140,1252,1404,1536)) + r'''</span>
  <span class="diary-cover-name-field" aria-hidden="true"><span id="diary-cover-name" class="diary-cover-name">My</span></span>
 </button>
</section>
<section id="diary-spread" class="diary-spread" aria-label="Choose journal activity" hidden>
 <div id="diary-choice" class="diary-choice" aria-labelledby="diary-open-title">
  <div class="diary-open-plate">
   <h1 id="diary-open-title" class="sr-only">Reflection Diary</h1>
   <div class="diary-approved-open-art" aria-hidden="true">''' + _art_strips('approved-open-book.jpg', (0,192,1256,1536)) + r'''</div>
   <div class="diary-open-controls">
   <a class="diary-open-hit diary-open-home" href="/dashboard/"><span class="sr-only">Home</span></a>
   <a class="diary-open-hit diary-open-account" href="/my-account"><span class="sr-only">My Account</span></a>
   <button type="button" id="diary-choose-read" class="diary-open-hit diary-open-read"><span class="sr-only">Read My Reflections</span></button>
   <button type="button" id="diary-choose-write" class="diary-open-hit diary-open-write"><span class="sr-only">Start My Reflection</span></button>
   </div>
  </div>
 </div>
 <div class="diary-view-bar" id="diary-view-bar" hidden><button type="button" id="diary-back-to-choices">‹ Journal Home</button><span class="diary-bar-lotus" aria-hidden="true"></span><label class="diary-date"><span class="sr-only">Reflection date</span><input type="date" id="ref-date" aria-label="Reflection date"></label><button type="button" id="diary-view-history" hidden>Read Reflections</button><button type="button" id="diary-view-write" hidden>Reflect</button></div>
 <section class="diary-leaf diary-index-leaf" aria-label="Journal index" hidden>
  <div class="diary-index-content"><h2 class="diary-index-owner" id="diary-index-owner">Reflection Diary</h2>
   <h3>JOURNAL INDEX</h3><div id="ref-history" class="diary-history-list"></div>
  </div>
 </section>
 <section class="diary-leaf diary-editor-leaf" aria-label="Reflection writing page" hidden>
  <div class="diary-editor-controls">
   <fieldset class="diary-modes" aria-label="Writing mode">
    <label><input type="radio" name="diary-mode" value="guided" checked><span>Guided Reflection</span></label>
    <label><input type="radio" name="diary-mode" value="free"><span>My Own Entry</span></label>
   </fieldset>
  </div>
  <div class="diary-editor-head"><h1 id="diary-title" class="sr-only">Reflection Diary</h1><label class="diary-visible-title-wrap"><span class="sr-only">Entry title</span><input id="diary-visible-title" type="text" maxlength="120" placeholder="Entry title (optional)" aria-label="Entry title (optional)"></label></div>
  <form id="ref-form" novalidate>
   <div id="ref-entries" class="diary-entries"></div>
   <div class="diary-actions" hidden><button type="button" id="ref-add" class="diary-add" hidden aria-hidden="true" tabindex="-1">+ Add Another Reflection</button><button type="submit" class="diary-save" tabindex="-1">Save Reflection</button></div>
  </form>
  <div class="diary-bottom-controls" aria-label="Page appearance and saving">
    <button type="button" id="page-options-open" class="diary-options-link"><span class="diary-control-glyph" aria-hidden="true">◈</span><span class="diary-control-copy">Page Theme<small id="diary-current-theme">Champagne Gold</small></span><span aria-hidden="true">⌄</span></button>
    <button type="button" id="handwriting-options-open" class="diary-options-link"><span class="diary-control-glyph" aria-hidden="true">Aa</span><span class="diary-control-copy">Handwriting<small id="diary-current-font">Parisienne</small></span><span aria-hidden="true">⌄</span></button>
    <button type="submit" form="ref-form" id="diary-top-save" class="diary-top-save" aria-label="Save Reflection">▣ Save</button>
  </div>
 </section>
</section>
<dialog id="page-options" class="diary-options-dialog" aria-label="Page Options">
 <div class="diary-options-inner"><button type="button" id="page-options-close" class="diary-dialog-close" aria-label="Return to journal">×</button>
 <div class="diary-options-flourish" aria-hidden="true">✦　❀　✦</div><h2>Daily Reflection Diary</h2>
 <section id="diary-theme-pane" class="diary-options-pane" aria-label="Page themes"><h3>Choose Your Page</h3>
 <div id="stationery-grid" class="diary-stationery-grid">
  <label><input type="radio" name="diary-stationery" value="champagne_gold" checked><img src="/dashboard/aneira-diary-paper/aneira_reference_champagne_gold.webp?rev=reference-2" alt="Champagne Gold lined stationery"><span>Champagne Gold</span></label>
  <label><input type="radio" name="diary-stationery" value="rose_champagne"><img src="/dashboard/aneira-diary-paper/aneira_reference_rose_champagne.webp?rev=reference-2" alt="Rose Champagne lined stationery"><span>Rose Champagne</span></label>
  <label><input type="radio" name="diary-stationery" value="plum_luxe"><img src="/dashboard/aneira-diary-paper/aneira_reference_plum_luxe.webp?rev=reference-2" alt="Plum Luxe lined stationery"><span>Plum Luxe</span></label>
  <label><input type="radio" name="diary-stationery" value="emerald_gold"><img src="/dashboard/aneira-diary-paper/aneira_reference_emerald_gold.webp?rev=reference-2" alt="Emerald and Gold lined stationery"><span>Emerald &amp; Gold</span></label>
  <label><input type="radio" name="diary-stationery" value="sapphire_royale"><img src="/dashboard/aneira-diary-paper/aneira_reference_sapphire_royale.webp?rev=reference-2" alt="Sapphire Royale lined stationery"><span>Sapphire Royale</span></label>
  <label><input type="radio" name="diary-stationery" value="sunset_glow"><img src="/dashboard/aneira-diary-paper/aneira_reference_sunset_glow.webp?rev=reference-2" alt="Sunset Glow lined stationery"><span>Sunset Glow</span></label>
 </div>
 </section><section id="diary-font-pane" class="diary-options-pane" aria-label="Handwriting styles" hidden><h3>Choose Your Handwriting</h3>
 <div class="diary-font-list">
  <label><input type="radio" name="diary-handwriting" value="Caveat"><b>Caveat</b><span style="font-family:'AneiraCaveat'">Today I found a little peace.</span></label>
  <label><input type="radio" name="diary-handwriting" value="Dancing Script"><b>Dancing Script</b><span style="font-family:'AneiraDancingScript'">Today I found a little peace.</span></label>
  <label><input type="radio" name="diary-handwriting" value="Allura"><b>Allura</b><span style="font-family:'AneiraAllura'">Today I found a little peace.</span></label>
  <label><input type="radio" name="diary-handwriting" value="Great Vibes"><b>Great Vibes</b><span style="font-family:'AneiraGreatVibes'">Today I found a little peace.</span></label>
  <label><input type="radio" name="diary-handwriting" value="Parisienne" checked><b>Parisienne</b><span style="font-family:'AneiraParisienne'">Today I found a little peace.</span></label>
  <label><input type="radio" name="diary-handwriting" value="Marck Script"><b>Marck Script</b><span style="font-family:'AneiraMarckScript'">Today I found a little peace.</span></label>
 </div>
 </section>
 </div>
</dialog>
<p id="message" role="status" aria-live="polite"></p>
</main>
<template id="ref-entry-template">
<article class="reflection-box diary-entry">
 <label class="diary-entry-title-label"><span>Entry title (optional)</span><input class="diary-entry-title" maxlength="120" placeholder="Title (optional)" aria-label="Entry title (optional)"></label>
 <div class="diary-guided"><div class="diary-selectors">
  <label class="q"><span class="sr-only">Category</span><select class="ref-topic" aria-label="Reflection category"></select></label>
  <label class="q"><span class="sr-only">Question</span><select class="ref-question" aria-label="Reflection question"></select></label>
 </div><label class="ref-custom-wrap" hidden><span>Your question</span><input class="ref-custom" maxlength="500" placeholder="Write your own question"></label><p class="diary-guided-prompt" aria-live="polite"></p></div>
 <div class="diary-pages"><section class="diary-paper" data-stationery="champagne_gold"><div class="diary-paper-head"><span class="diary-paper-date"></span><span class="diary-page-number"></span></div><p class="ref-question-full" aria-live="polite"></p><textarea class="diary-ink" placeholder="Begin writing here..." aria-label="Your reflection" spellcheck="true"></textarea></section></div>
</article>
</template>
<!-- ANEIRA_LUXURY_REFLECTION_DIARY_V2 -->
</body></html>'''

JS = r'''
/* ANEIRA_LUXURY_REFLECTION_DIARY_V2 */
if(mode==='reflections'){
 const dateInput=$('ref-date'), form=$('ref-form'), entryHost=$('ref-entries');
 const addButton=$('ref-add'), template=$('ref-entry-template');
 const history=$('ref-history'), cover=$('diary-cover'),coverStage=$('diary-cover-stage');
 const spread=$('diary-spread'), dialog=$('page-options');
 const choice=$('diary-choice'),viewBar=$('diary-view-bar');
 const indexLeaf=spread.querySelector('.diary-index-leaf'),editorLeaf=spread.querySelector('.diary-editor-leaf');
 let currentView='choice';
 const setJournalView=view=>{
  currentView=view;
  document.body.dataset.diaryView=view;
  choice.hidden=view!=='choice';viewBar.hidden=view==='choice';
  indexLeaf.hidden=view!=='history';editorLeaf.hidden=view!=='write';
  $('diary-view-history').hidden=view!=='write';
  $('diary-view-write').hidden=view!=='history';
  $('diary-top-save').hidden=view!=='write';
  if(view==='write'&&activeBox)requestAnimationFrame(()=>repaginate(activeBox));
 };
 $('diary-choose-read').addEventListener('click',()=>setJournalView('history'));
 $('diary-choose-write').addEventListener('click',()=>{dateInput.value=localDate();loadDay();setJournalView('write');});
 $('diary-back-to-choices').addEventListener('click',()=>setJournalView('choice'));
 $('diary-view-history').addEventListener('click',()=>setJournalView('history'));
 $('diary-view-write').addEventListener('click',()=>{dateInput.value=localDate();loadDay();setJournalView('write');});
 const library=ANEIRA_REFLECTION_LIBRARY;
 const topicMap=new Map(library.topics.map(t=>[t.topic_id,t]));
 const ownTopic=topicMap.get('my_own_reflection');
 if(!ownTopic)throw Error('Existing My Own Reflection category is missing');
 const papers=['champagne_gold','rose_champagne','plum_luxe','emerald_gold','sapphire_royale','sunset_glow'];
 const fonts=['Caveat','Dancing Script','Allura','Great Vibes','Parisienne','Marck Script'];
 let entries=[],boxes=[],activeBox=null;
 const displayTitle=$('diary-visible-title');
 const updateDiaryChrome=box=>{
  if(!box||box!==activeBox)return;
  displayTitle.value=box.title.value;
  $('diary-current-theme').textContent=({'champagne_gold':'Champagne Gold','rose_champagne':'Rose Champagne','plum_luxe':'Plum Luxe','emerald_gold':'Emerald & Gold','sapphire_royale':'Sapphire Royale','sunset_glow':'Sunset Glow'})[box.paper]||'Champagne Gold';
  $('diary-current-font').textContent=box.font;
 };
 displayTitle.addEventListener('input',()=>{if(activeBox)activeBox.title.value=displayTitle.value;});
 dateInput.value=localDate();
 const option=(id,value)=>{const e=document.createElement('option');e.value=id;e.textContent=value;return e;};
 const selectedMode=()=>document.querySelector('input[name="diary-mode"]:checked')?.value||'guided';
 const currentRecord=()=>entries.find(x=>x.local_date===dateInput.value);
 const originalDate=()=>dateInput.value;
 const uuid=()=>window.crypto?.randomUUID?.()||('e'+Date.now().toString(36)+Math.random().toString(36).slice(2));
 const syncMode=()=>{if(activeBox){const el=document.querySelector('input[name="diary-mode"][value="'+activeBox.mode+'"]');if(el)el.checked=true;}};
 const setActive=(box)=>{activeBox=box;syncMode();document.querySelectorAll('input[name="diary-stationery"]').forEach(x=>x.checked=x.value===box.paper);
  document.querySelectorAll('input[name="diary-handwriting"]').forEach(x=>x.checked=x.value===box.font);updateDiaryChrome(box);};
 const setQuestion=(box,topicId,questionId)=>{
  const topic=topicMap.get(topicId)||library.topics[box.index%library.topics.length];
  box.topic.value=topic.topic_id;
  box.question.replaceChildren(...topic.questions.map(q=>option(q.question_id,q.question_text)));
  if(topic.topic_id==='my_own_reflection')box.question.append(option('custom','Write my own question'));
  if(questionId&&Array.from(box.question.options).some(x=>x.value===questionId))box.question.value=questionId;
  box.customWrap.hidden=box.question.value!=='custom';
  box.questionText=box.question.value==='custom'?box.custom.value:(topic.questions.find(q=>q.question_id===box.question.value)?.question_text||'');
  const prompt=box.element.querySelector('.diary-guided-prompt');if(prompt)prompt.textContent=box.questionText;
  for(const page of getPages(box)){const p=page.querySelector('.ref-question-full');p.textContent='';p.hidden=true;}
 };
 const setMode=(box,m)=>{box.mode=m==='free'?'free':'guided';box.guided.hidden=box.mode==='free';
  box.element.classList.toggle('is-free',box.mode==='free');setQuestion(box,box.topic.value,box.question.value);};
 const getPages=box=>Array.from(box.element.querySelectorAll('.diary-paper'));
 const textarea=page=>page.querySelector('.diary-ink');
 const allText=box=>getPages(box).map(p=>textarea(p).value).join('');
 const DIARY_RULE_GEOMETRY={
  champagne_gold:{first:141,step:55,height:906},plum_luxe:{first:144,step:50,height:906},
  rose_champagne:{first:182,step:49,height:910},emerald_gold:{first:176,step:53,height:910},
  sapphire_royale:{first:175,step:53,height:910},sunset_glow:{first:173,step:52,height:910}
 };
 const syncReferenceRule=paper=>{
  const h=paper.getBoundingClientRect().height;
  if(h<40)return;
  const spec=DIARY_RULE_GEOMETRY[paper.dataset.stationery]||DIARY_RULE_GEOMETRY.champagne_gold;
  const step=h*spec.step/spec.height;
  const inkTop=h*spec.first/spec.height-step*.74;
  paper.style.setProperty('--diary-rule-step',step.toFixed(3)+'px');
  paper.style.setProperty('--diary-ink-top',Math.max(0,inkTop).toFixed(3)+'px');
 };
 const applyAppearance=box=>{updateDiaryChrome(box);for(const [i,p] of getPages(box).entries()){
   p.dataset.stationery=box.paper;
   requestAnimationFrame(()=>syncReferenceRule(p));p.style.setProperty('--handwriting',"'Aneira"+box.font.replace(/[^A-Za-z]/g,'')+"', cursive");
   p.querySelector('.diary-paper-date').textContent='';
   p.querySelector('.diary-page-number').textContent=String(i+1).padStart(2,'0');
   const q=p.querySelector('.ref-question-full');q.hidden=box.mode==='free'||i>0;
   q.textContent='';q.hidden=true;
  }};
 const pageFactory=box=>{
  const source=box.element.querySelector('.diary-paper');const p=source.cloneNode(true);
  const t=textarea(p);t.value='';t.placeholder='';t.removeAttribute('id');
  p.querySelector('.ref-question-full').textContent='';p.querySelector('.ref-question-full').hidden=true;
  box.element.querySelector('.diary-pages').append(p);attachPage(box,p);return p;
 };
 const attachPage=(box,p)=>{
  if(typeof ResizeObserver!=='undefined')new ResizeObserver(()=>syncReferenceRule(p)).observe(p);
  const t=textarea(p);t.setAttribute('aria-label','Reflection '+(box.index+1)+' writing continuation');
  t.addEventListener('focus',()=>setActive(box));
  t.addEventListener('input',()=>repaginate(box));
  t.addEventListener('keydown',e=>{
   const pages=getPages(box),idx=pages.indexOf(p),at=t.selectionStart;
   if(e.key==='Backspace'&&idx>0&&at===0&&t.selectionEnd===0){
    e.preventDefault();const offset=pages.slice(0,idx).reduce((n,q)=>n+textarea(q).value.length,0);
    const txt=allText(box);const newText=txt.slice(0,offset-1)+txt.slice(offset);repaginate(box,offset-1,newText);
   }
   if(e.key==='Delete'&&idx<pages.length-1&&at===t.value.length&&t.selectionEnd===at){
    e.preventDefault();const offset=pages.slice(0,idx).reduce((n,q)=>n+textarea(q).value.length,0)+at;
    const txt=allText(box);repaginate(box,offset,txt.slice(0,offset)+txt.slice(offset+1));
   }
  });
 };
 const fits=(t,str)=>{t.value=str;return t.scrollHeight<=t.clientHeight+3;};
 const repaginate=(box,caretOverride=null,textOverride=null)=>{
  const existing=getPages(box),active=document.activeElement;
  let focusOffset=null;
  if(caretOverride!==null)focusOffset=caretOverride;
  else if(existing.some(p=>textarea(p)===active)){
   focusOffset=existing.slice(0,existing.findIndex(p=>textarea(p)===active)).reduce((n,p)=>n+textarea(p).value.length,0)+active.selectionStart;
  }
  let remaining=textOverride!==null?textOverride:allText(box);
  const first=existing[0];existing.slice(1).forEach(p=>p.remove());
  let position=0;let page=first;let safety=0;let focused=null;
  do{
   const t=textarea(page);const current=remaining;
   if(!page.offsetWidth){t.value=current;break;} // hidden historical entry: paginate on reveal.
   if(!fits(t,current)){
    let lo=0,hi=current.length;
    while(lo<hi){const mid=Math.ceil((lo+hi)/2);if(fits(t,current.slice(0,mid)))lo=mid;else hi=mid-1;}
    let cut=Math.max(lo,1);
    // Prefer the natural word boundary, but never discard any character.
    const word=current.lastIndexOf(' ',cut);if(word>cut*0.67)cut=word+1;
    t.value=current.slice(0,cut);remaining=current.slice(cut);
   } else{t.value=current;remaining='';}
   if(focusOffset!==null&&focused===null&&focusOffset<=position+t.value.length){focused=[t,Math.max(0,focusOffset-position)];}
   position+=t.value.length;
   if(remaining){page=pageFactory(box);}else break;
   safety++; // Every continuation consumes input; no arbitrary 50-page truncation.
  }while(true);
  applyAppearance(box);
  if(focusOffset!==null){if(!focused){const last=textarea(getPages(box).at(-1));focused=[last,last.value.length];}
   const [target,at]=focused;target.focus({preventScroll:true});target.setSelectionRange(at,at);}
 };
 const makeBox=(index,modeValue='guided')=>{
  const element=template.content.firstElementChild.cloneNode(true);element.dataset.reflectionBox=String(index);
  entryHost.append(element);
  const box={index,element,mode:'guided',id:uuid(),paper:'champagne_gold',font:'Parisienne',questionText:'',
   title:element.querySelector('.diary-entry-title'),topic:element.querySelector('.ref-topic'),
   question:element.querySelector('.ref-question'),custom:element.querySelector('.ref-custom'),
   guided:element.querySelector('.diary-guided'),customWrap:element.querySelector('.ref-custom-wrap')};
  box.topic.replaceChildren(...library.topics.map(t=>option(t.topic_id,t.topic_name)));
  box.topic.addEventListener('change',()=>{setActive(box);setQuestion(box,box.topic.value);});
  box.question.addEventListener('change',()=>{setActive(box);setQuestion(box,box.topic.value,box.question.value);});
  const prompt=element.querySelector('.diary-guided-prompt');
  if(prompt){prompt.tabIndex=0;prompt.setAttribute('role','button');prompt.setAttribute('aria-label','Choose a different guided reflection question');
   const toggle=()=>{const open=box.guided.classList.toggle('show-question-options');prompt.setAttribute('aria-expanded',String(open));};
   prompt.addEventListener('click',e=>{e.stopPropagation();setActive(box);toggle();});
   prompt.addEventListener('keydown',e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();toggle();}});
  }
  box.custom.addEventListener('input',()=>{setActive(box);setQuestion(box,box.topic.value,'custom');});
  element.addEventListener('click',()=>setActive(box));
  attachPage(box,getPages(box)[0]);
  boxes.push(box);setQuestion(box,library.topics[index%library.topics.length].topic_id);
  setMode(box,modeValue);applyAppearance(box);
  if(!activeBox)setActive(box);
  return box;
 };
 const showBox=i=>{for(const b of boxes)b.element.hidden=b.index!==i;
  const box=boxes[i];if(!box)return;setActive(box);repaginate(box);};
 const loadDay=(index=0)=>{
  const record=currentRecord();entryHost.replaceChildren();boxes=[];activeBox=null;
  const saved=Array.isArray(record?.boxes)?record.boxes:null;
  const answers=Array.isArray(record?.answers)?record.answers:[];
  const length=Math.max(1,saved?.length||0,answers.length);
  for(let i=0;i<length;i++){
   const s=saved?.[i];const free=!!(s&&s.topic_id==='my_own_reflection'&&s.question_id==='custom'&&!s.question_text);
   const box=makeBox(i,free?'free':'guided');
   if(s){setQuestion(box,s.topic_id,s.question_id);box.custom.value=s.is_predefined===false?s.question_text||'':'';
    if(box.question.value==='custom')setQuestion(box,box.topic.value,'custom');
    box.title.value=s.entry_title||'';box.id=s.entry_id||('legacy-'+dateInput.value+'-'+i);
    box.paper=papers.includes(s.stationery)?s.stationery:'champagne_gold';
    box.font=fonts.includes(s.handwriting)?s.handwriting:'Parisienne';
   }else if(answers[i]){
    setQuestion(box,'my_own_reflection','custom');box.custom.value=(record?.questions||[])[i]||LEGACY_REFLECTION_QUESTIONS[i]||'';
    setQuestion(box,'my_own_reflection','custom');box.id='legacy-'+dateInput.value+'-'+i;
   }
   textarea(getPages(box)[0]).value=s?.response_text??answers[i]??'';
   box.element.hidden=true;
  }
  showBox(Math.min(Math.max(0,index),boxes.length-1));
 };
 const renderIndex=()=>{
  history.replaceChildren();
  const bookEntries=$('diary-book-entries');
  if(bookEntries)bookEntries.replaceChildren();
  const records=[...entries].sort((a,b)=>String(b.local_date).localeCompare(String(a.local_date)));
  if(!records.length){const empty=document.createElement('p');empty.className='diary-index-empty';empty.textContent='No saved reflections yet.';history.append(empty);if(bookEntries){const note=empty.cloneNode(true);bookEntries.append(note);}return;}
  for(const rec of records){const saved=Array.isArray(rec.boxes)?rec.boxes:null;const answer=Array.isArray(rec.answers)?rec.answers:[];
   const count=Math.max(saved?.length||0,answer.length);
   for(let i=0;i<count;i++){
    const item=saved?.[i],label=(item?.entry_title||'').trim()||rec.local_date;
    const b=document.createElement('button');b.type='button';b.className='diary-index-item';
    const leaf=document.createElement('span');leaf.className='diary-index-quill';leaf.textContent='✦';
    const col=document.createElement('span');col.className='diary-index-copy';
    const heading=document.createElement('strong');heading.textContent=label;
    const day=document.createElement('small');day.textContent=rec.local_date;
    col.append(heading,day);const arrow=document.createElement('span');arrow.className='diary-index-arrow';arrow.textContent='›';
    b.append(leaf,col,arrow);
    b.addEventListener('click',()=>{dateInput.value=rec.local_date;loadDay(i);setJournalView('write');});history.append(b);
    if(bookEntries){const bookButton=b.cloneNode(true);bookButton.addEventListener('click',()=>{dateInput.value=rec.local_date;loadDay(i);setJournalView('write');});bookEntries.append(bookButton);}
   }
  }
 };
 const load=async()=>{const response=await api(refBase);entries=response.entries||[];renderIndex();loadDay();};
 const save=async(e)=>{e.preventDefault();
  const savedBoxes=boxes.map(box=>{
   const response=allText(box);
   const base={entry_id:box.id,entry_title:box.title.value.trim(),stationery:box.paper,handwriting:box.font};
   if(box.mode==='free')return {...base,topic_id:ownTopic.topic_id,topic_name:ownTopic.topic_name,
    question_id:'custom',question_text:'',is_predefined:false,response_text:response};
   const t=topicMap.get(box.topic.value),id=box.question.value;
   const q=t.questions.find(item=>item.question_id===id);
   return {...base,topic_id:t.topic_id,topic_name:t.topic_name,question_id:id,
    question_text:q?q.question_text:box.custom.value.trim(),is_predefined:!!q,response_text:response};
  });
  if(!savedBoxes.some(x=>x.response_text.trim())){say('Write a reflection before saving.');return;}
  const activeIndex=activeBox?.index||0;
  try{await api(refBase,'POST',{local_date:dateInput.value,answers:savedBoxes.map(x=>x.response_text),boxes:savedBoxes});
   const result=await api(refBase);entries=result.entries||[];renderIndex();loadDay(activeIndex);say('Daily Reflection Diary saved.');
  }catch(e){fail(e);}
 };
 addButton.addEventListener('click',()=>{
  const box=makeBox(boxes.length,selectedMode());boxes.forEach(b=>b.element.hidden=b!==box);
  setActive(box);applyAppearance(box);textarea(getPages(box)[0]).focus();
 });
 document.querySelectorAll('input[name="diary-mode"]').forEach(r=>r.addEventListener('change',()=>{
  if(r.checked&&activeBox){setMode(activeBox,r.value);applyAppearance(activeBox);repaginate(activeBox);}
 }));
 dateInput.addEventListener('change',()=>loadDay());form.addEventListener('submit',save);
 const showDiaryOptions=pane=>{
  if(!activeBox)return;
  setActive(activeBox);
  const themePane=$('diary-theme-pane'),fontPane=$('diary-font-pane');
  themePane.hidden=pane!=='theme';fontPane.hidden=pane!=='font';
  dialog.setAttribute('aria-label',pane==='font'?'Choose Your Handwriting':'Choose Your Page Theme');
  if(!dialog.open)dialog.showModal();
 };
 $('page-options-open').addEventListener('click',()=>showDiaryOptions('theme'));
 $('handwriting-options-open').addEventListener('click',()=>showDiaryOptions('font'));
 $('page-options-close').addEventListener('click',()=>dialog.close());
 dialog.addEventListener('click',e=>{if(e.target===dialog)dialog.close();});
 const selectDiaryOption=(kind,value)=>{
  if(!activeBox)return;
  const choices=kind==='theme'?papers:fonts;
  if(!choices.includes(value))return;
  const property=kind==='theme'?'paper':'font';
  const changed=activeBox[property]!==value;
  activeBox[property]=value;
  if(changed){applyAppearance(activeBox);repaginate(activeBox);}
  if(dialog.open)dialog.close();
 };
 document.querySelectorAll('input[name="diary-stationery"]').forEach(r=>{
  r.addEventListener('click',()=>{if(r.checked)selectDiaryOption('theme',r.value);});
  r.addEventListener('change',()=>{if(r.checked&&activeBox?.paper!==r.value)selectDiaryOption('theme',r.value);});
 });
 document.querySelectorAll('input[name="diary-handwriting"]').forEach(r=>{
  r.addEventListener('click',()=>{if(r.checked)selectDiaryOption('font',r.value);});
  r.addEventListener('change',()=>{if(r.checked&&activeBox?.font!==r.value)selectDiaryOption('font',r.value);});
 });
 const setMemberName=(name)=>{
  const clean=typeof name==='string'?name.trim():'';
  if(!clean)return;
  const possessive=clean.endsWith('s')?clean+"'":clean+"'s";
  const coverName=$('diary-cover-name');
  coverName.textContent=possessive;
  coverName.style.setProperty('--diary-name-chars',String(Array.from(possessive).length));
  cover.toggleAttribute('data-original-name',clean.toLocaleLowerCase()==='chrissie');
  $('diary-index-owner').textContent=possessive+' Reflection Diary';
  const bookOwner=$('diary-book-owner');if(bookOwner)bookOwner.textContent=possessive;
 };
 const openBook=()=>{
  if(coverStage.hidden||cover.classList.contains('diary-opening'))return;
  cover.classList.add('diary-opening');
  const finish=()=>{coverStage.hidden=true;spread.hidden=false;document.body.classList.add('diary-opened');setJournalView('choice');};
  if(window.matchMedia?.('(prefers-reduced-motion: reduce)').matches){finish();}
  else setTimeout(finish,1100);
 };
 const nameDialog=$('diary-name-dialog'),nameForm=$('diary-name-form');
 let openingStarted=false;
 let diaryOpenTimer=null;
 const openOnce=()=>{if(openingStarted)return;openingStarted=true;cover.classList.add('diary-cover-pulse');diaryOpenTimer=setTimeout(openBook,1350);};
 cover.addEventListener('click',()=>{clearTimeout(diaryOpenTimer);openBook();});
 nameForm.addEventListener('submit',async event=>{
  event.preventDefault();
  const name=$('diary-name-input').value.trim();
  if(!name||name.length>70){$('diary-name-error').textContent='Enter your first name to personalize this diary.';return;}
  const submit=nameForm.querySelector('button[type="submit"]');submit.disabled=true;
  try{
   const result=await api('/api/private-dashboard/diary-member-name','POST',{name});
   if(result.name!==name)throw Error('Journal name was not saved');
   setMemberName(result.name);
   nameDialog.close();
   openOnce();
  }catch(error){$('diary-name-error').textContent=error.message||'Name could not be saved.';}
  finally{submit.disabled=false;}
 });
 (async()=>{
  try{
   const result=await api('/api/private-dashboard/diary-member-name');
   if(result.name){setMemberName(result.name);openOnce();}
   else{nameDialog.showModal();$('diary-name-input').focus();}
  }catch(error){fail(error);nameDialog.showModal();}
 })();
 load().catch(fail);
}
'''

CSS = r'''
/* ANEIRA_LUXURY_REFLECTION_DIARY_V2 — /daily-reflections ONLY */
body.aneira-luxe-diary{margin:0;min-height:100dvh;background:radial-gradient(ellipse at 50% 43%,#743f69 0,#3b163c 58%,#210d29 100%);color:#f8edcf}
body.aneira-luxe-diary .top{background:#2d102b;color:#f7e8cf;border-bottom:1px solid #e4b65e;display:flex;align-items:center;justify-content:space-between;padding:11px clamp(10px,3vw,28px);gap:7px}
body.aneira-luxe-diary .top a,body.aneira-luxe-diary .top span{color:#f8eccf}
body.aneira-luxe-diary .top .brand{font:400 clamp(18px,2.8vw,27px) Georgia,serif;letter-spacing:.11em}
body.aneira-luxe-diary .top span,body.aneira-luxe-diary .top a:not(.brand){font:400 clamp(10px,2vw,17px) Georgia,serif}
body.aneira-luxe-diary [hidden]{display:none!important}
body.aneira-luxe-diary .sr-only{position:absolute;width:1px;height:1px;padding:0;margin:-1px;overflow:hidden;clip:rect(0,0,0,0);white-space:nowrap;border:0}
body.aneira-luxe-diary .diary-world{width:min(100%,1120px);margin:0 auto;padding:4px clamp(5px,1vw,15px) 14px;box-sizing:border-box}
body.aneira-luxe-diary .tool-nav{display:flex;gap:7px;margin:0 auto 9px;max-width:660px;justify-content:center}
body.aneira-luxe-diary .tool-nav a{font:400 clamp(8px,1.5vw,12px) Georgia,serif;text-decoration:none;border:1px solid #9a6e53;border-radius:15px;padding:4px 7px;background:#341b3a;color:#fbe8c3}
body.aneira-luxe-diary .diary-cover-stage{display:flex;justify-content:center;align-items:center;height:min(84dvh,780px);perspective:1200px;overflow:hidden}
body.aneira-luxe-diary .diary-cover{height:100%;aspect-ratio:550/825;position:relative;background:center/100% 100% no-repeat url('/dashboard/aneira-diary-assets/cover.webp');filter:drop-shadow(0 0 13px #e3b65b)}
body.aneira-luxe-diary .diary-cover-name{position:absolute;left:22%;right:9%;top:27%;height:17%;display:flex;justify-content:center;align-items:center;text-align:center;white-space:nowrap;font:400 clamp(24px,5vw,66px)/1 'Great Vibes',serif;color:#ffe0a0;text-shadow:0 2px 2px #2c0f25,0 0 12px #dba858}
body.aneira-luxe-diary .diary-cover.diary-opening{transform-origin:8% 50%;animation:aneira-open-book 1.1s cubic-bezier(.3,.05,.2,1) forwards}
@keyframes aneira-open-book{0%{transform:rotateY(0) scale(1);opacity:1}70%{transform:rotateY(-66deg) scale(.92);opacity:.9}100%{transform:rotateY(-97deg) scale(.9);opacity:0}}
body.aneira-luxe-diary .diary-spread:not([hidden]){display:grid!important;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:0;max-width:1100px;margin:0 auto;isolation:isolate;min-height:min(82dvh,840px);filter:drop-shadow(0 0 12px #eab75e6a)}
body.aneira-luxe-diary .diary-spread[hidden]{display:none!important}
body.aneira-luxe-diary .diary-leaf{min-width:0;max-height:82dvh;min-height:min(76dvh,760px);position:relative;overflow:hidden;border:2px solid #daa452;box-sizing:border-box;box-shadow:inset 0 0 20px #b47b43,inset 0 0 3px #fff8cf;}
body.aneira-luxe-diary .diary-index-leaf{border-radius:25px 2px 2px 25px;background:center/100% 100% no-repeat url('/dashboard/aneira-diary-assets/index.webp');border-right:4px solid #d9a75d}
body.aneira-luxe-diary .diary-index-content{position:absolute;inset:2.5% 10% 7% 12%;display:flex;flex-direction:column;align-items:stretch;background:radial-gradient(ellipse at 45% 45%,#fff1d9 0%,#f4d8b9 100%);border:1px solid #ebc47f;border-radius:10px;padding:clamp(3px,1.5vw,16px);box-shadow:0 0 12px #e6bc76;overflow:hidden}
body.aneira-luxe-diary .diary-index-owner{font:italic 400 clamp(10px,1.9vw,26px)/1.2 Georgia,serif;text-align:center;color:#4e2041;margin:0 0 10px;overflow-wrap:anywhere}
body.aneira-luxe-diary .diary-index-content h3{font:600 clamp(9px,1.5vw,16px) Georgia,serif;letter-spacing:.15em;color:#532b45;text-align:center;margin:0 0 8px}
body.aneira-luxe-diary .diary-history-list{overflow:auto;overscroll-behavior:contain;flex:1;min-height:0;scrollbar-width:thin}
body.aneira-luxe-diary .diary-index-item{width:100%;display:flex;align-items:center;gap:clamp(2px,.6vw,7px);min-width:0;margin:0 0 6px;padding:clamp(5px,.8vw,10px);background:#fff6e3d6;border:1px solid #daa855;border-radius:9px;color:#4b2140;text-align:left;cursor:pointer;box-shadow:0 1px 3px #c8955433}
body.aneira-luxe-diary .diary-index-item:focus-visible{outline:2px solid #752a68}
body.aneira-luxe-diary .diary-index-quill{font-size:clamp(9px,1.8vw,20px);color:#aa7327}
body.aneira-luxe-diary .diary-index-copy{display:flex;flex:1;flex-direction:column;min-width:0;gap:2px}
body.aneira-luxe-diary .diary-index-copy strong{font:italic 600 clamp(9px,1.55vw,17px)/1.22 Georgia,serif;overflow-wrap:anywhere}
body.aneira-luxe-diary .diary-index-copy small{font:400 clamp(8px,1.15vw,13px) Georgia,serif}
body.aneira-luxe-diary .diary-index-arrow{font-size:clamp(12px,2.2vw,27px);font-weight:300}
body.aneira-luxe-diary .diary-index-empty{font:italic 14px Georgia,serif;color:#744e5b}
body.aneira-luxe-diary .diary-editor-leaf{border-radius:2px 25px 25px 2px;background:radial-gradient(ellipse at 48% 22%,#e3bba6 0,#7f4569 73%,#341437 100%);display:flex;flex-direction:column;padding:clamp(5px,1.35vw,15px);overflow:hidden}
body.aneira-luxe-diary .diary-editor-head{flex-shrink:0;display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:5px}
body.aneira-luxe-diary .diary-editor-head h1{margin:1px 0 3px;font:italic 400 clamp(14px,2.9vw,33px)/1.12 Georgia,serif;color:#fff0c5;letter-spacing:-.015em}
body.aneira-luxe-diary .diary-date{display:flex;min-width:0}
body.aneira-luxe-diary .diary-date input{width:clamp(88px,10vw,135px);min-height:27px;max-width:100%;padding:1px 2px;background:#fff3dc;border:1px solid #dcb36f;border-radius:7px;color:#4a2a42;font:400 clamp(9px,1.3vw,12px) Georgia,serif}
body.aneira-luxe-diary .diary-editor-controls{display:flex;flex-wrap:wrap;justify-content:flex-start;gap:4px 9px;align-items:center;margin-bottom:6px}
body.aneira-luxe-diary .diary-modes{display:flex;align-items:center;flex-wrap:wrap;gap:3px 10px;margin:0;padding:0;border:0;min-width:0}
body.aneira-luxe-diary .diary-modes label{display:flex;align-items:center;gap:3px;font:600 clamp(9px,1.4vw,14px) Georgia,serif;color:#4b2141;white-space:normal;cursor:pointer}
body.aneira-luxe-diary .diary-modes input{appearance:none;width:clamp(12px,1.6vw,17px);height:clamp(12px,1.6vw,17px);margin:0;border:1px solid #b57b34;border-radius:4px;background:#ffe8bf;flex-shrink:0}
body.aneira-luxe-diary .diary-modes input:checked{background:#e5b755;box-shadow:inset 0 0 0 3px #f8e8c2}
body.aneira-luxe-diary .diary-options-link{margin:0;border:0;background:none;padding:0;color:#4a1d3f;text-decoration:underline;font:600 clamp(9px,1.4vw,14px) Georgia,serif;cursor:pointer}
body.aneira-luxe-diary #ref-form{flex:1;min-height:0;display:flex;flex-direction:column;overflow:hidden;margin:0}
body.aneira-luxe-diary .diary-entries{flex:1;min-height:0;overflow:auto;scrollbar-width:thin;overscroll-behavior:contain}
body.aneira-luxe-diary .diary-entry{display:block;margin:0;padding:0;min-width:0}
body.aneira-luxe-diary .diary-entry-title-label{display:flex;align-items:center;gap:5px;margin:0 0 6px;color:#482544;font:400 clamp(9px,1.1vw,12px) Georgia,serif}
body.aneira-luxe-diary .diary-entry-title-label span{display:none}
body.aneira-luxe-diary .diary-entry-title{min-width:0;width:100%;background:#fff5ddeb;border:1px solid #cfa565;border-radius:8px;padding:5px;color:#4c2542;font:italic 400 clamp(10px,1.4vw,14px) Georgia,serif}
body.aneira-luxe-diary .diary-guided{margin:0 0 6px}
body.aneira-luxe-diary .diary-selectors{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:5px}
body.aneira-luxe-diary .diary-selectors .q{min-width:0}
body.aneira-luxe-diary .diary-selectors select{width:100%;min-width:0;min-height:30px;border:1px solid #d7ac6a;border-radius:10px;background:#fff5e5;color:#43223f;padding:3px;font:500 clamp(9px,1.25vw,13px) Georgia,serif}
body.aneira-luxe-diary .ref-custom-wrap{display:flex;flex-direction:column;color:#f8e9d3}
body.aneira-luxe-diary .ref-custom-wrap input{width:100%;background:#fff7eb;border:1px solid #c9a36a;border-radius:6px}
body.aneira-luxe-diary .diary-pages{display:flex;flex-direction:column;gap:8px}
body.aneira-luxe-diary .diary-paper{position:relative;min-width:0;display:flex;flex-direction:column;overflow:hidden;height:clamp(310px,52dvh,570px);box-sizing:border-box;border:2px solid #e1ad4f;border-radius:clamp(8px,2vw,23px);box-shadow:0 0 8px #ffd98e,inset 0 0 11px #f6db9e;background:url('/dashboard/aneira-diary-assets/champagne_gold.webp') center/100% 100% no-repeat;color:#3f2341;padding:clamp(9px,2.2vw,27px)}
body.aneira-luxe-diary .diary-paper[data-stationery='rose_champagne']{background-image:url('/dashboard/aneira-diary-assets/rose_champagne_thumb.webp')}
body.aneira-luxe-diary .diary-paper[data-stationery='plum_luxe']{background-image:url('/dashboard/aneira-diary-assets/plum_luxe_thumb.webp')}
body.aneira-luxe-diary .diary-paper[data-stationery='emerald_gold']{background-image:url('/dashboard/aneira-diary-assets/emerald_gold_thumb.webp')}
body.aneira-luxe-diary .diary-paper[data-stationery='sapphire_royale']{background-image:url('/dashboard/aneira-diary-assets/sapphire_royale_thumb.webp')}
body.aneira-luxe-diary .diary-paper[data-stationery='sunset_glow']{background-image:url('/dashboard/aneira-diary-assets/sunset_glow_thumb.webp')}
body.aneira-luxe-diary .diary-paper::before{content:'';position:absolute;inset:9% 7% 6%;pointer-events:none;background:linear-gradient(100deg,#fff3cf99,#fdf0d68c),repeating-linear-gradient(to bottom,transparent 0,transparent 29px,#976e5a54 29px,#976e5a54 30px);border-radius:6px}
body.aneira-luxe-diary .diary-paper-head{position:relative;z-index:1;display:flex;justify-content:space-between;color:#6f4d3d;font:italic 400 clamp(9px,1.4vw,13px) Georgia,serif;min-height:15px}
body.aneira-luxe-diary .ref-question-full{position:relative;z-index:1;white-space:normal;overflow-wrap:anywhere;font:italic 400 clamp(11px,1.8vw,21px)/1.25 Georgia,serif;text-align:center;margin:clamp(5px,1vw,12px) 3% 8px;color:#472142}
body.aneira-luxe-diary .diary-ink{position:relative;z-index:1;display:block;flex:1;min-height:0;width:100%;max-width:100%;resize:none;background:transparent;border:0;border-radius:0;outline-offset:2px;box-shadow:none;color:#40243c;font:400 clamp(12px,1.8vw,20px)/30px var(--handwriting,'Caveat'),cursive;overflow:hidden;overflow-wrap:anywhere;white-space:pre-wrap;padding:0 5%;margin:0}
body.aneira-luxe-diary .diary-ink:focus{outline:1px dotted #9f6c41}
body.aneira-luxe-diary .diary-ink::placeholder{color:#764e62;opacity:.92}
body.aneira-luxe-diary .diary-paper[data-stationery='plum_luxe'] .diary-ink,body.aneira-luxe-diary .diary-paper[data-stationery='emerald_gold'] .diary-ink{color:#351d39}
body.aneira-luxe-diary .diary-actions{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:5px;margin:7px 0 0;flex-shrink:0}
body.aneira-luxe-diary .diary-actions button{padding:clamp(5px,1vw,11px);min-height:35px;border-radius:24px;font:600 clamp(9px,1.45vw,15px) Georgia,serif;cursor:pointer}
body.aneira-luxe-diary .diary-actions{position:relative;z-index:9;isolation:isolate}
body.aneira-luxe-diary .diary-add{background:#37183a;color:#ffefcf;border:1px solid #edc075}
body.aneira-luxe-diary .diary-save{background:linear-gradient(#ffe49e,#db9d37);color:#482140;border:1px solid #e3ad57}
body.aneira-luxe-diary #message{color:#ffe0a4;padding:5px 10px;font:400 13px Georgia,serif}
body.aneira-luxe-diary .diary-options-dialog{box-sizing:border-box;width:min(97vw,810px);max-height:94dvh;overflow:auto;border:2px solid #e1b457;border-radius:35px;padding:clamp(10px,3vw,32px);color:#491d41;background:radial-gradient(ellipse at 50% 35%,#fff3d6 0,#f3c2ad 70%,#5b2c52 100%);box-shadow:0 0 28px #eeb95e}
body.aneira-luxe-diary .diary-options-dialog::backdrop,body.aneira-luxe-diary .diary-name-dialog::backdrop{background:#18091ac9}
body.aneira-luxe-diary .diary-name-dialog{max-width:min(90vw,430px);color:#4b2043;border:2px solid #deb166;border-radius:20px;padding:24px;background:linear-gradient(145deg,#fbe9c7,#f3c7ad);box-shadow:0 0 28px #e5b96d}
body.aneira-luxe-diary .diary-name-dialog form{display:grid;gap:13px}
body.aneira-luxe-diary .diary-name-dialog h2{margin:0;font:italic 28px Georgia,serif;text-align:center}
body.aneira-luxe-diary .diary-name-dialog label{font:16px Georgia,serif}
body.aneira-luxe-diary .diary-name-dialog input{height:43px;border:1px solid #c19550;border-radius:9px;padding:8px;color:#4b2043;background:#fff8e9}
body.aneira-luxe-diary .diary-name-dialog button{border:1px solid #a67832;border-radius:20px;padding:10px;background:linear-gradient(#ffe6ab,#dba94d);color:#4c2042;font:600 16px Georgia,serif}
body.aneira-luxe-diary .diary-name-dialog p{margin:0;min-height:18px;font:13px Georgia,serif;color:#62253c}
body.aneira-luxe-diary .diary-options-inner{position:relative}
body.aneira-luxe-diary .diary-dialog-close{position:absolute;right:0;top:0;border:1px solid #a87635;border-radius:50%;background:#fff0d1;color:#421b3c;font-size:22px;width:35px;height:35px;cursor:pointer}
body.aneira-luxe-diary .diary-options-flourish{text-align:center;color:#bc843c;font:24px Georgia,serif}
body.aneira-luxe-diary .diary-options-dialog h2{font:italic 400 clamp(26px,4vw,42px) Georgia,serif;text-align:center;color:#4d1c40;margin:0 0 7px}
body.aneira-luxe-diary .diary-options-dialog h3{font:italic 400 clamp(23px,3vw,35px) Georgia,serif;text-align:center;color:#4d1c40;margin:10px 0 16px}
body.aneira-luxe-diary .diary-stationery-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:clamp(6px,2vw,22px)}
body.aneira-luxe-diary .diary-stationery-grid label{display:flex;flex-direction:column;align-items:center;min-width:0;cursor:pointer;position:relative}
body.aneira-luxe-diary .diary-stationery-grid input{position:absolute;opacity:0}
body.aneira-luxe-diary .diary-stationery-grid img{width:100%;aspect-ratio:280/264;object-fit:fill;border-radius:18px;border:2px solid #d8a352;box-shadow:0 3px 9px #7a3b60}
body.aneira-luxe-diary .diary-stationery-grid span{position:relative;max-width:100%;transform:translateY(-6px);background:linear-gradient(#fff8e7,#f6dfbd);border:1px solid #bd8b4d;border-radius:20px;padding:4px 9px;text-align:center;font:600 clamp(9px,1.45vw,15px) Georgia,serif;white-space:normal}
body.aneira-luxe-diary .diary-stationery-grid input:checked+img{outline:3px solid #622e6f;outline-offset:1px}
body.aneira-luxe-diary .diary-font-list{display:flex;flex-direction:column;gap:3px}
body.aneira-luxe-diary .diary-font-list label{display:grid;grid-template-columns:24px minmax(80px,1fr) minmax(0,2fr);gap:clamp(5px,2vw,20px);align-items:center;min-height:42px;background:#fff4df;border:1px solid #d1aa6f;border-radius:10px;padding:5px 9px;color:#4b2440;cursor:pointer}
body.aneira-luxe-diary .diary-font-list input{accent-color:#a87827}
body.aneira-luxe-diary .diary-font-list b{font:600 clamp(11px,1.6vw,16px) Georgia,serif}
body.aneira-luxe-diary .diary-font-list span{font-size:clamp(13px,2.5vw,25px);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
@media(max-width:600px){
 body.aneira-luxe-diary .diary-world{padding:3px 3px 9px}
 body.aneira-luxe-diary .diary-spread{min-height:78dvh}
 body.aneira-luxe-diary .diary-leaf{max-height:78dvh;min-height:78dvh;border-width:1px}
 body.aneira-luxe-diary .diary-index-content{inset:5% 5% 5% 7%;padding:3px}
 body.aneira-luxe-diary .diary-editor-leaf{padding:5px}
 body.aneira-luxe-diary .diary-editor-head h1{font-size:clamp(13px,3.4vw,17px)}
 body.aneira-luxe-diary .diary-modes label,body.aneira-luxe-diary .diary-options-link{font-size:10px}
 body.aneira-luxe-diary .diary-selectors select{min-height:28px;font-size:9px;padding:2px}
 body.aneira-luxe-diary .diary-paper{height:53dvh;padding:11px 7px 12px;border-radius:10px}
 body.aneira-luxe-diary .diary-ink{font-size:13px;line-height:26px;padding:0 3%}
 body.aneira-luxe-diary .diary-actions button{font-size:9px;min-height:29px;padding:5px}
 body.aneira-luxe-diary .diary-index-copy small{font-size:8px}
 body.aneira-luxe-diary .diary-stationery-grid span{font-size:9px}
 body.aneira-luxe-diary .diary-options-dialog{border-radius:18px}
}

/* ANEIRA_DIARY_FULLPAGE_FLOW_V3 — owner-approved navigation correction */
body.aneira-luxe-diary .diary-world{max-width:1120px}
body.aneira-luxe-diary .diary-spread:not([hidden]){display:flex!important;flex-direction:column;align-items:stretch;max-width:920px;min-height:0;filter:none;gap:10px}
body.aneira-luxe-diary .diary-choice{width:100%;min-height:min(73dvh,690px);box-sizing:border-box;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;gap:clamp(15px,3vw,29px);padding:clamp(18px,4vw,45px);border:3px double #e5b45c;border-radius:clamp(15px,4vw,35px);background:radial-gradient(ellipse at 50% 30%,#ffeacc 0%,#f3cba9 67%,#6b3151 100%);box-shadow:inset 0 0 36px #e9ad59,0 0 20px #eec7719c;color:#521e40;position:relative;overflow:hidden}
body.aneira-luxe-diary .diary-choice:before{content:'';position:absolute;pointer-events:none;inset:4%;border:1px solid #c99247;border-radius:24px;background:url('/dashboard/aneira-diary-assets/index.webp') center/100% 100% no-repeat;opacity:.20}
body.aneira-luxe-diary .diary-choice>*{position:relative;z-index:1}
body.aneira-luxe-diary .diary-choice h1{font:italic 400 clamp(30px,5vw,62px)/1.12 Georgia,serif;color:#50193d;margin:0;text-shadow:0 1px #fff4d0}
body.aneira-luxe-diary .diary-choice p{font:italic clamp(18px,3vw,30px) Georgia,serif;color:#682d4c;margin:0}
body.aneira-luxe-diary .diary-choice-buttons{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:clamp(12px,2vw,22px);width:min(100%,620px)}
body.aneira-luxe-diary .diary-choice-buttons button{min-height:65px;border:2px solid #e4af52;border-radius:20px;background:linear-gradient(140deg,#641b49,#371331);color:#fff0c9;font:italic 500 clamp(18px,2.7vw,29px) Georgia,serif;cursor:pointer;box-shadow:inset 0 1px 6px #ffc9707a,0 4px 12px #4f173b75}
body.aneira-luxe-diary .diary-view-bar{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:10px}
body.aneira-luxe-diary .diary-view-bar button{border:1px solid #e7be75;border-radius:25px;background:linear-gradient(#ffedc9,#e4b561);color:#4c1b40;font:600 clamp(13px,2vw,17px) Georgia,serif;padding:9px 18px;min-height:38px;cursor:pointer}
body.aneira-luxe-diary .diary-spread .diary-leaf:not([hidden]){display:flex!important;flex-direction:column;width:100%;max-width:none;min-height:min(76dvh,850px);max-height:none;border:3px solid #e5b458;border-radius:clamp(19px,3vw,34px);box-shadow:0 0 21px #eec06d8c,inset 0 0 26px #f9d8a0b0;overflow:hidden}
body.aneira-luxe-diary .diary-spread .diary-index-leaf{background:url('/dashboard/aneira-diary-assets/index.webp') center/100% 100% no-repeat}
body.aneira-luxe-diary .diary-spread .diary-index-content{inset:8% 10% 10%;background:linear-gradient(120deg,#fff8e7d5,#ffedcccb);border:1px solid #d9aa62;box-shadow:0 0 11px #efd8a2a0;padding:clamp(12px,3vw,24px)}
body.aneira-luxe-diary .diary-spread .diary-index-item{background:linear-gradient(135deg,#fff5e7f1,#f8dfbff0);border:1px solid #d8a45b;box-shadow:0 3px 8px #93623c4d}
body.aneira-luxe-diary .diary-spread .diary-editor-leaf{background:radial-gradient(ellipse at 46% 26%,#f9dbbd 0%,#b87581 58%,#542047 100%);padding:clamp(11px,2.8vw,24px)}
body.aneira-luxe-diary .diary-spread .diary-editor-head h1{color:#541c3f;text-shadow:0 1px 0 #fff0c8;font-size:clamp(26px,4vw,45px)}
body.aneira-luxe-diary .diary-spread .diary-modes label{color:#481a3b;font-size:clamp(12px,1.8vw,18px)}
body.aneira-luxe-diary .diary-spread .diary-options-link{font-size:clamp(12px,1.8vw,18px)}
body.aneira-luxe-diary .diary-spread .diary-paper{height:clamp(390px,62dvh,780px);box-shadow:0 0 15px #ffdb82,inset 0 0 15px #f6db9e;border-width:3px;padding:clamp(18px,3vw,37px)}
body.aneira-luxe-diary .diary-spread .diary-ink{font-size:clamp(16px,2.7vw,25px);line-height:clamp(26px,4vw,37px)}
body.aneira-luxe-diary .diary-spread .diary-actions button{font-size:clamp(13px,1.9vw,20px);min-height:43px}
body.aneira-luxe-diary .diary-spread .diary-entries{overflow:auto}
@media(max-width:600px){
 body.aneira-luxe-diary .diary-spread:not([hidden]){max-width:100%;gap:8px}
 body.aneira-luxe-diary .diary-choice{min-height:69dvh;padding:15px;gap:20px}
 body.aneira-luxe-diary .diary-choice-buttons{grid-template-columns:1fr;max-width:310px}
 body.aneira-luxe-diary .diary-spread .diary-leaf:not([hidden]){min-height:75dvh;max-height:none;border-width:2px}
 body.aneira-luxe-diary .diary-spread .diary-index-content{inset:7% 7% 9%;padding:13px}
 body.aneira-luxe-diary .diary-index-owner{font-size:clamp(22px,5vw,31px)}
 body.aneira-luxe-diary .diary-index-content h3{font-size:16px}
 body.aneira-luxe-diary .diary-index-copy strong{font-size:15px}
 body.aneira-luxe-diary .diary-index-copy small{font-size:12px}
 body.aneira-luxe-diary .diary-spread .diary-editor-leaf{padding:12px 10px}
 body.aneira-luxe-diary .diary-spread .diary-editor-head h1{font-size:clamp(24px,5.5vw,32px)}
 body.aneira-luxe-diary .diary-spread .diary-modes label{font-size:13px}
 body.aneira-luxe-diary .diary-spread .diary-selectors select{font-size:13px;min-height:36px}
 body.aneira-luxe-diary .diary-spread .diary-paper{height:clamp(360px,58dvh,650px);padding:20px 16px}
 body.aneira-luxe-diary .diary-spread .diary-ink{font-size:18px;line-height:30px}
 body.aneira-luxe-diary .diary-spread .diary-actions button{font-size:13px;min-height:39px;padding:8px}
}

/* ANEIRA_DIARY_FACING_CHOICE_V3 — genuine two-page transitional spread */
body.aneira-luxe-diary .diary-choice{width:100%;min-height:0;display:flex;flex-direction:column;justify-content:flex-start;align-items:center;gap:8px;padding:clamp(6px,1.6vw,13px);background:radial-gradient(ellipse at center,#894965 0%,#46193a 74%,#2d112d 100%);border:3px solid #e5b45c;border-radius:24px;box-shadow:inset 0 0 19px #ffc7798c,0 0 23px #eebd638a;overflow:visible}
body.aneira-luxe-diary .diary-choice:before{display:none}
body.aneira-luxe-diary .diary-choice h1{font:italic 400 clamp(18px,3.1vw,36px)/1.1 Georgia,serif;color:#fff0bf;text-shadow:0 1px 5px #241122;margin:2px 0 0}
body.aneira-luxe-diary .diary-choice p{font:italic clamp(12px,1.8vw,19px) Georgia,serif;color:#ffe1af;margin:0 0 3px}
body.aneira-luxe-diary .diary-choice-buttons{position:relative;display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:3px;width:100%;max-width:none;height:clamp(420px,68dvh,720px);padding:0;background:linear-gradient(90deg,#4b1b3e,#eac477 49.7%,#5d2d4d 50.3%,#421437);border:2px solid #efc371;border-radius:18px;box-shadow:0 4px 18px #2b0b25,0 0 14px #ffd77d8c;box-sizing:border-box}
body.aneira-luxe-diary .diary-choice-buttons button{display:flex;justify-content:center;align-items:center;text-align:center;min-width:0;width:100%;height:100%;padding:clamp(6px,2vw,22px);border:1px solid #e2ae5c;color:#4c1740;background:linear-gradient(#fff4e966,#ffe8cc52),url('/dashboard/aneira-diary-assets/index.webp') center/100% 100% no-repeat;border-radius:16px 3px 3px 16px;font:italic 600 clamp(18px,3.3vw,34px)/1.1 Georgia,serif;text-shadow:0 1px 0 #fff9dd,0 0 12px #fff7e9;box-shadow:inset 0 0 13px #f5d17c;cursor:pointer}
body.aneira-luxe-diary .diary-choice-buttons button+button{background:linear-gradient(#fff5e97a,#fff0cf55),url('/dashboard/aneira-diary-assets/champagne_gold.webp') center/100% 100% no-repeat;border-radius:3px 16px 16px 3px}
body.aneira-luxe-diary .diary-choice-buttons button:focus-visible{outline:3px solid #fff0bd;outline-offset:-7px}
@media(max-width:600px){
 body.aneira-luxe-diary .diary-choice{min-height:0;padding:6px 4px;gap:6px;border-radius:15px}
 body.aneira-luxe-diary .diary-choice h1{font-size:clamp(17px,5.4vw,24px)}
 body.aneira-luxe-diary .diary-choice p{font-size:13px}
 body.aneira-luxe-diary .diary-choice-buttons{grid-template-columns:minmax(0,1fr) minmax(0,1fr);width:100%;height:min(69dvh,630px);min-height:390px;gap:2px;border-radius:10px}
 body.aneira-luxe-diary .diary-choice-buttons button{font-size:clamp(18px,5vw,24px);padding:5px;border-radius:9px 2px 2px 9px}
 body.aneira-luxe-diary .diary-choice-buttons button+button{border-radius:2px 9px 9px 2px}
}
@media(prefers-reduced-motion:reduce){body.aneira-luxe-diary .diary-cover.diary-opening{animation:none}}

/* ANEIRA IRONCLAD DIARY */
@font-face{font-family:'AneiraCaveat';src:url('/dashboard/aneira-diary-fonts/caveat-regular.woff2') format('woff2');font-weight:400;font-display:swap}
body.aneira-luxe-diary .diary-font-list label:has(input[value="Caveat"]) b,body.aneira-luxe-diary .diary-font-list label:has(input[value="Caveat"]) span{font-family:'AneiraCaveat',cursive;font-weight:400}
@font-face{font-family:'AneiraDancingScript';src:url('/dashboard/aneira-diary-fonts/dancing-script-regular.woff2') format('woff2');font-weight:400;font-display:swap}
body.aneira-luxe-diary .diary-font-list label:has(input[value="Dancing Script"]) b,body.aneira-luxe-diary .diary-font-list label:has(input[value="Dancing Script"]) span{font-family:'AneiraDancingScript',cursive;font-weight:400}
@font-face{font-family:'AneiraAllura';src:url('/dashboard/aneira-diary-fonts/allura-regular.woff2') format('woff2');font-weight:400;font-display:swap}
body.aneira-luxe-diary .diary-font-list label:has(input[value="Allura"]) b,body.aneira-luxe-diary .diary-font-list label:has(input[value="Allura"]) span{font-family:'AneiraAllura',cursive;font-weight:400}
@font-face{font-family:'AneiraGreatVibes';src:url('/dashboard/aneira-diary-fonts/great-vibes-regular.woff2') format('woff2');font-weight:400;font-display:swap}
body.aneira-luxe-diary .diary-font-list label:has(input[value="Great Vibes"]) b,body.aneira-luxe-diary .diary-font-list label:has(input[value="Great Vibes"]) span{font-family:'AneiraGreatVibes',cursive;font-weight:400}
@font-face{font-family:'AneiraParisienne';src:url('/dashboard/aneira-diary-fonts/parisienne-regular.woff2') format('woff2');font-weight:400;font-display:swap}
body.aneira-luxe-diary .diary-font-list label:has(input[value="Parisienne"]) b,body.aneira-luxe-diary .diary-font-list label:has(input[value="Parisienne"]) span{font-family:'AneiraParisienne',cursive;font-weight:400}
@font-face{font-family:'AneiraMarckScript';src:url('/dashboard/aneira-diary-fonts/marck-script-regular.woff2') format('woff2');font-weight:400;font-display:swap}
body.aneira-luxe-diary .diary-font-list label:has(input[value="Marck Script"]) b,body.aneira-luxe-diary .diary-font-list label:has(input[value="Marck Script"]) span{font-family:'AneiraMarckScript',cursive;font-weight:400}
body.aneira-luxe-diary .diary-cover{cursor:pointer;will-change:transform,opacity}
body.aneira-luxe-diary .diary-cover.diary-cover-pulse:not(.diary-opening){animation:diaryPulse 1350ms ease-in-out}
@keyframes diaryPulse{50%{filter:brightness(1.18) drop-shadow(0 0 12px #e8b65e)}}
body.aneira-luxe-diary .diary-choice-buttons button{display:flex;align-items:flex-end;justify-content:center;padding:0 5px 22px;font-size:inherit;filter:brightness(1.12);text-shadow:none}
body.aneira-luxe-diary .diary-choice-pill{display:inline-flex;align-items:center;justify-content:center;padding:9px 12px;border-radius:999px;border:1px solid #bc914a;background:linear-gradient(#fff6db,#e4b35e);box-shadow:0 3px 8px #4b1b3866;color:#4b1c3b;font:600 clamp(10px,2.8vw,17px)/1.2 Georgia,serif;white-space:nowrap;pointer-events:none}
body.aneira-luxe-diary .diary-paper{--diary-line-height:30px;--diary-ink:#1e1318;--diary-prompt-ink:#2b0e24;--diary-placeholder:#654557}
body.aneira-luxe-diary .diary-paper::before{display:none!important}
body.aneira-luxe-diary .diary-paper-head{position:absolute;top:9px;right:12px;left:auto;z-index:2}
body.aneira-luxe-diary .diary-paper-date{display:none!important}
body.aneira-luxe-diary .ref-question-full{font-style:normal!important;font-weight:700!important;font-size:clamp(12px,2vw,17px)!important;line-height:var(--diary-line-height)!important;text-align:left!important;color:var(--diary-prompt-ink)!important;margin:0!important;padding:0!important;min-height:var(--diary-line-height)}
body.aneira-luxe-diary .ref-question-full[hidden]{display:none!important}
body.aneira-luxe-diary .diary-ink{font-family:var(--handwriting)!important;line-height:var(--diary-line-height)!important;color:var(--diary-ink)!important;padding:0!important;margin:0!important}
body.aneira-luxe-diary .diary-ink::placeholder{color:var(--diary-placeholder)!important}
body.aneira-luxe-diary .diary-font-list span{white-space:normal;overflow:visible;text-overflow:clip;line-height:1.25}
body.aneira-luxe-diary .diary-modes label{display:inline-flex!important;align-items:center!important;white-space:nowrap!important;flex-shrink:0}
body.aneira-luxe-diary .diary-modes input{display:inline-grid;place-content:center;flex:0 0 16px;width:16px;height:16px}
body.aneira-luxe-diary .diary-modes input:checked::after{content:'✓';font:700 12px Arial;color:#482140}
body.aneira-luxe-diary .diary-spread .diary-editor-leaf{padding-bottom:calc(96px + env(safe-area-inset-bottom,0px))!important}
body.aneira-luxe-diary .diary-actions{padding-bottom:env(safe-area-inset-bottom,0px)}
body.aneira-luxe-diary .diary-paper[data-stationery="champagne_gold"]{--diary-ink:#1E1318;--diary-prompt-ink:#2B0E24}
body.aneira-luxe-diary .diary-paper[data-stationery="rose_champagne"]{--diary-ink:#1D1016;--diary-prompt-ink:#2A0B1F}
body.aneira-luxe-diary .diary-paper[data-stationery="plum_luxe"]{--diary-ink:#120712;--diary-prompt-ink:#1A051D}
body.aneira-luxe-diary .diary-paper[data-stationery="emerald_gold"]{--diary-ink:#0C1913;--diary-prompt-ink:#091D14}
body.aneira-luxe-diary .diary-paper[data-stationery="sapphire_royale"]{--diary-ink:#0A1222;--diary-prompt-ink:#071026}
body.aneira-luxe-diary .diary-paper[data-stationery="sunset_glow"]{--diary-ink:#1A0B11;--diary-prompt-ink:#260814}

/* ANEIRA FULL-PAGE DIARY DESIGN: isolated visual changes */
body.aneira-luxe-diary #diary-title{position:absolute!important;width:1px;height:1px;overflow:hidden;clip:rect(0,0,0,0)}
body.aneira-luxe-diary .diary-editor-leaf{padding:clamp(6px,1.5vw,12px)!important}
body.aneira-luxe-diary .diary-editor-head{justify-content:flex-end;min-height:28px;margin-bottom:4px}
body.aneira-luxe-diary .diary-editor-controls{display:flex;align-items:center;justify-content:space-between;gap:7px;margin-bottom:5px}
body.aneira-luxe-diary .diary-modes{flex-wrap:nowrap;gap:8px}
body.aneira-luxe-diary .diary-modes label{display:inline-flex;align-items:center;white-space:nowrap;font-size:clamp(10px,2.6vw,14px)}
body.aneira-luxe-diary .diary-options-link{color:#f9dcaa;background:#522440;border:1px solid #d5a761;border-radius:999px;padding:6px 9px;font-size:clamp(9px,2.3vw,13px);text-decoration:none;white-space:nowrap}
body.aneira-luxe-diary .diary-entry-title-label{margin:0 0 6px}
body.aneira-luxe-diary .diary-entry-title{font-size:clamp(13px,3.4vw,18px);min-height:37px;padding:7px 11px;border-radius:18px}
body.aneira-luxe-diary .diary-guided{margin-bottom:8px}
body.aneira-luxe-diary .diary-selectors{margin-bottom:6px}
body.aneira-luxe-diary .diary-guided-prompt{margin:0;min-height:42px;display:flex;align-items:center;justify-content:center;padding:7px 12px;border:1px solid #e5b963;border-radius:14px;background:linear-gradient(135deg,#51213e,#6b2a49,#471b39);color:#fff0c8;font:italic 600 clamp(12px,3vw,16px)/1.3 Georgia,serif;text-align:center}
body.aneira-luxe-diary .ref-question-full{display:none!important}
body.aneira-luxe-diary .diary-paper{height:clamp(510px,70dvh,980px)!important;min-height:510px;flex:none;padding:clamp(49px,8%,72px) clamp(34px,8%,68px) clamp(46px,8%,70px)!important;background-size:100% 100%}
body.aneira-luxe-diary .diary-paper::before{display:none!important}
body.aneira-luxe-diary .diary-paper-head{position:absolute;top:10px;right:5%;left:auto;min-height:0}
body.aneira-luxe-diary .diary-ink{box-sizing:border-box;padding:0!important;margin:0!important;font-size:clamp(17px,4.4vw,23px)!important;line-height:30px!important;color:var(--diary-ink,#28112c)!important;text-shadow:none!important}
body.aneira-luxe-diary .diary-ink::placeholder{color:var(--diary-placeholder,#72536b)!important}
body.aneira-luxe-diary .diary-paper[data-stationery="champagne_gold"]{--diary-ink:#28112c;--diary-placeholder:#72536b}
body.aneira-luxe-diary .diary-paper[data-stationery="rose_champagne"]{--diary-ink:#28112c;--diary-placeholder:#72536b}
body.aneira-luxe-diary .diary-paper[data-stationery="plum_luxe"]{--diary-ink:#fff0c4;--diary-placeholder:#f5d49c}
body.aneira-luxe-diary .diary-paper[data-stationery="emerald_gold"]{--diary-ink:#fff0c4;--diary-placeholder:#f5d49c}
body.aneira-luxe-diary .diary-paper[data-stationery="sapphire_royale"]{--diary-ink:#fff1d5;--diary-placeholder:#f5d49c}
body.aneira-luxe-diary .diary-paper[data-stationery="sunset_glow"]{--diary-ink:#311327;--diary-placeholder:#755063}
body.aneira-luxe-diary #ref-add{display:none!important}
body.aneira-luxe-diary .diary-actions{justify-content:flex-end!important;margin-top:7px!important;padding-bottom:env(safe-area-inset-bottom,0px)!important}
body.aneira-luxe-diary .diary-save{min-height:38px!important;padding:8px 18px!important;border-radius:999px!important;font-size:clamp(12px,3vw,16px)!important}
body.aneira-luxe-diary .diary-spread .diary-editor-leaf{padding-bottom:calc(16px + env(safe-area-inset-bottom,0px))!important}
@media(max-width:430px){body.aneira-luxe-diary .diary-editor-controls{flex-wrap:wrap}body.aneira-luxe-diary .diary-modes{flex:1;justify-content:space-between}body.aneira-luxe-diary .diary-options-link{margin-left:auto}body.aneira-luxe-diary .diary-paper{height:clamp(500px,69dvh,850px)!important;padding:49px 35px 47px!important}body.aneira-luxe-diary .diary-ink{font-size:clamp(16px,4.4vw,20px)!important}}

/* IRONCLAD — journal control separation and antique-gold guided question */
body.aneira-luxe-diary .diary-editor-controls{
 display:grid!important;grid-template-columns:minmax(0,1fr)!important;
 grid-template-rows:auto auto!important;gap:8px!important;
 align-items:stretch!important;justify-content:stretch!important;
}
body.aneira-luxe-diary .diary-modes{
 grid-column:1!important;grid-row:1!important;
 display:flex!important;width:100%!important;min-width:0!important;
 flex-wrap:nowrap!important;align-items:center!important;
 justify-content:space-around!important;gap:8px!important;
}
body.aneira-luxe-diary .diary-modes label{
 flex:0 1 auto!important;min-width:0!important;white-space:nowrap!important;
 font-size:clamp(11px,3.1vw,15px)!important;gap:5px!important;
}
body.aneira-luxe-diary .diary-options-link{
 grid-column:1!important;grid-row:2!important;justify-self:end!important;
 align-self:center!important;margin:0!important;
 max-width:100%!important;padding:6px 14px!important;
 color:#ffe5b4!important;background:linear-gradient(135deg,#53243f,#35152f)!important;
 border:1px solid #dfb36e!important;box-shadow:0 1px 4px #e5b35a55!important;
}
body.aneira-luxe-diary .diary-guided-prompt{
 box-sizing:border-box!important;display:block!important;
 margin:0 0 3px!important;padding:12px 16px!important;
 min-height:48px!important;border:2px solid #bb873b!important;
 border-radius:14px!important;
 background:linear-gradient(135deg,#fff6e4 0%,#f8e6c5 52%,#f6ddb0 100%)!important;
 color:#49233e!important;font:italic 600 clamp(13px,3.2vw,17px)/1.35 Georgia,serif!important;
 text-align:center!important;
 box-shadow:inset 0 0 0 2px #fff4d8,inset 0 0 0 4px #e1b565,0 2px 7px #6c2d3655!important;
}
body.aneira-luxe-diary .diary-guided-prompt::before,
body.aneira-luxe-diary .diary-guided-prompt::after{
 content:'❧';display:inline;color:#a36b2c;font-style:normal;padding:0 5px;
}
@media(max-width:430px){
 body.aneira-luxe-diary .diary-editor-controls{gap:6px!important}
 body.aneira-luxe-diary .diary-modes{justify-content:space-between!important}
 body.aneira-luxe-diary .diary-modes label{font-size:clamp(10px,3.1vw,13px)!important}
 body.aneira-luxe-diary .diary-options-link{font-size:12px!important}
}

/* IRONCLAD — immersive diary writing mode: remove redundant navigation chrome */
body.aneira-luxe-diary[data-diary-view="write"] header.top,
body.aneira-luxe-diary[data-diary-view="write"] nav.tool-nav{display:none!important}
body.aneira-luxe-diary[data-diary-view="write"] .diary-world{padding-top:5px!important}
body.aneira-luxe-diary[data-diary-view="write"] .diary-view-bar{
 display:flex!important;align-items:center!important;justify-content:space-between!important;
 flex-wrap:nowrap!important;gap:8px!important;margin:0 0 7px!important;padding:0 4px!important;
}
body.aneira-luxe-diary[data-diary-view="write"] #diary-back-to-choices{
 background:transparent!important;color:#f6d797!important;border:0!important;
 box-shadow:none!important;font:500 clamp(13px,3.6vw,18px) Georgia,serif!important;
 padding:8px 3px!important;min-height:36px!important;white-space:nowrap!important;
}
body.aneira-luxe-diary[data-diary-view="write"] #diary-top-save{
 display:inline-flex!important;align-items:center!important;justify-content:center!important;
 border:1px solid #d7a353!important;border-radius:999px!important;
 background:linear-gradient(180deg,#fff0c8,#e8bd70)!important;
 color:#4c1b40!important;font:600 clamp(12px,3.4vw,17px) Georgia,serif!important;
 padding:8px 15px!important;min-height:36px!important;white-space:nowrap!important;
}
body.aneira-luxe-diary[data-diary-view="write"] #diary-view-history,
body.aneira-luxe-diary[data-diary-view="write"] #diary-view-write,
body.aneira-luxe-diary[data-diary-view="write"] .diary-actions{display:none!important}
body.aneira-luxe-diary[data-diary-view="write"] .diary-editor-controls{
 display:flex!important;flex-direction:row!important;align-items:center!important;
 flex-wrap:wrap!important;justify-content:space-between!important;
 gap:5px 9px!important;margin-bottom:6px!important;
}
body.aneira-luxe-diary[data-diary-view="write"] .diary-modes{
 display:flex!important;flex:1 1 auto!important;min-width:0!important;
 align-items:center!important;justify-content:space-between!important;gap:7px!important;
}
body.aneira-luxe-diary[data-diary-view="write"] .diary-options-link{
 flex:0 0 auto!important;margin:0 0 0 auto!important;justify-self:auto!important;
 font:500 clamp(10px,2.8vw,13px) Georgia,serif!important;padding:6px 11px!important;
}
@media(max-width:430px){
 body.aneira-luxe-diary[data-diary-view="write"] .diary-modes{flex-basis:100%!important}
 body.aneira-luxe-diary[data-diary-view="write"] .diary-options-link{margin-left:auto!important}
}

/* IRONCLAD — preserve full-page writing and keep top ornament clear.
   Restore original full-width page geometry; only shift first writing line
   below the decorative top corner without introducing an inset text box. */
body.aneira-luxe-diary .diary-paper{
 padding:clamp(9px,2.2vw,27px)!important;
}
body.aneira-luxe-diary .diary-paper .diary-ink{
 box-sizing:border-box!important;
 width:100%!important;max-width:100%!important;
 padding:clamp(35px,5.5vw,52px) 5% 0!important;
 margin:0!important;
 color:var(--diary-ink,#28142b)!important;
 text-shadow:none!important;
}
body.aneira-luxe-diary .diary-paper[data-stationery="champagne_gold"]{--diary-ink:#28112c}
body.aneira-luxe-diary .diary-paper[data-stationery="rose_champagne"]{--diary-ink:#28112c}
body.aneira-luxe-diary .diary-paper[data-stationery="plum_luxe"]{--diary-ink:#26122b}
body.aneira-luxe-diary .diary-paper[data-stationery="emerald_gold"]{--diary-ink:#172b23}
body.aneira-luxe-diary .diary-paper[data-stationery="sapphire_royale"]{--diary-ink:#152441}
body.aneira-luxe-diary .diary-paper[data-stationery="sunset_glow"]{--diary-ink:#311327}


/* ANEIRA IRONCLAD FULL-PAGE STATIONERY: ornament-free writing and one CSS ruling grid */
body.aneira-luxe-diary .diary-paper{
 --diary-line-height:30px;
 --diary-paper-inset:clamp(9px,2.2vw,27px);
 --diary-writing-top:clamp(35px,5.5vw,52px);
 --diary-ink:#28112c;
 --diary-placeholder:#775773;
 --diary-rule:rgba(87,62,58,.29);
 background-repeat:no-repeat!important;
 background-size:100% 100%!important;
 background-position:center!important;
}
body.aneira-luxe-diary .diary-paper::before{
 content:''!important;
 display:block!important;
 position:absolute!important;
 z-index:0!important;
 left:7.3%!important;
 right:7.3%!important;
 top:calc(var(--diary-paper-inset) + var(--diary-writing-top) - 7px)!important;
 bottom:6.5%!important;
 inset:auto!important;
 left:7.3%!important;
 right:7.3%!important;
 top:calc(var(--diary-paper-inset) + var(--diary-writing-top) - 7px)!important;
 bottom:6.5%!important;
 border:0!important;
 border-radius:0!important;
 box-shadow:none!important;
 background:repeating-linear-gradient(to bottom,transparent 0px,transparent 28.9px,var(--diary-rule) 29px,var(--diary-rule) 30px)!important;
 pointer-events:none!important;
}
body.aneira-luxe-diary .diary-paper .diary-ink{
 position:relative!important;
 z-index:1!important;
 line-height:var(--diary-line-height)!important;
 color:var(--diary-ink)!important;
 background:transparent!important;
 text-shadow:none!important;
}
body.aneira-luxe-diary .diary-paper .diary-ink::placeholder{color:var(--diary-placeholder)!important}
body.aneira-luxe-diary .diary-paper[data-stationery="champagne_gold"]{background-image:url('/dashboard/aneira-diary-paper/aneira_reference_champagne_gold.webp?rev=reference-2')!important;--diary-ink:#28112c;--diary-placeholder:#775773;--diary-rule:rgba(87,62,58,.29)}
body.aneira-luxe-diary .diary-paper[data-stationery="rose_champagne"]{background-image:url('/dashboard/aneira-diary-paper/aneira_reference_rose_champagne.webp?rev=reference-2')!important;--diary-ink:#28112c;--diary-placeholder:#775773;--diary-rule:rgba(110,65,78,.30)}
body.aneira-luxe-diary .diary-paper[data-stationery="plum_luxe"]{background-image:url('/dashboard/aneira-diary-paper/aneira_reference_plum_luxe.webp?rev=reference-2')!important;--diary-ink:#ffe5b0;--diary-placeholder:#e7c29a;--diary-rule:rgba(255,210,181,.36)}
body.aneira-luxe-diary .diary-paper[data-stationery="emerald_gold"]{background-image:url('/dashboard/aneira-diary-paper/aneira_reference_emerald_gold.webp?rev=reference-2')!important;--diary-ink:#21382f;--diary-placeholder:#58675a;--diary-rule:rgba(87,101,78,.31)}
body.aneira-luxe-diary .diary-paper[data-stationery="sapphire_royale"]{background-image:url('/dashboard/aneira-diary-paper/aneira_reference_sapphire_royale.webp?rev=reference-2')!important;--diary-ink:#24354b;--diary-placeholder:#5c697a;--diary-rule:rgba(73,88,103,.30)}
body.aneira-luxe-diary .diary-paper[data-stationery="sunset_glow"]{background-image:url('/dashboard/aneira-diary-paper/aneira_reference_sunset_glow.webp?rev=reference-2')!important;--diary-ink:#35172a;--diary-placeholder:#79566a;--diary-rule:rgba(117,75,76,.30)}


/* ANEIRA IRONCLAD VISUAL SURGERY — ONLY the reflection diary */
body.aneira-luxe-diary[data-diary-view="choice"] header.top,
body.aneira-luxe-diary[data-diary-view="choice"] nav.tool-nav{display:none!important}
body.aneira-luxe-diary[data-diary-view="choice"] .diary-world{padding:4px 4px 12px!important}
body.aneira-luxe-diary[data-diary-view="choice"] .diary-choice h1,
body.aneira-luxe-diary[data-diary-view="choice"] .diary-choice>p{display:none!important}
body.aneira-luxe-diary[data-diary-view="choice"] .diary-choice{min-height:0!important;gap:0!important;padding:5px!important}
body.aneira-luxe-diary[data-diary-view="choice"] .diary-choice-buttons{height:clamp(480px,79dvh,900px)!important;max-width:100%!important}
body.aneira-luxe-diary[data-diary-view="choice"] .diary-choice-buttons button{align-items:flex-end!important;justify-content:center!important;padding:0 4px 23px!important}
body.aneira-luxe-diary[data-diary-view="write"] .diary-world{width:min(100%,1100px)!important;padding:4px clamp(4px,1.1vw,12px) 25px!important}
body.aneira-luxe-diary[data-diary-view="write"] .diary-spread:not([hidden]){width:100%!important;max-width:1100px!important;min-height:0!important;gap:5px!important}
body.aneira-luxe-diary[data-diary-view="write"] .diary-view-bar{
 display:grid!important;grid-template-columns:auto minmax(25px,1fr) auto!important;
 align-items:center!important;gap:6px!important;padding:0 2px!important;margin:0 0 8px!important
}
body.aneira-luxe-diary[data-diary-view="write"] #diary-back-to-choices{
 background:transparent!important;min-height:36px!important;padding:4px!important;
 color:#f5d996!important;border:0!important;box-shadow:none!important;
 text-decoration:underline!important;font:500 clamp(12px,3.4vw,18px) Georgia,serif!important
}
body.aneira-luxe-diary[data-diary-view="write"] .diary-bar-lotus{
 display:block!important;justify-self:center!important;
 width:clamp(37px,10vw,65px)!important;height:clamp(37px,10vw,65px)!important;
 background:url('/dashboard/aneira_header_lotus.png') center/contain no-repeat!important;
 filter:drop-shadow(0 0 4px #d5a252)!important
}
body.aneira-luxe-diary[data-diary-view="write"] .diary-date{display:flex!important;justify-content:flex-end!important;margin:0!important}
body.aneira-luxe-diary[data-diary-view="write"] .diary-date input{
 box-sizing:border-box!important;width:clamp(126px,37vw,215px)!important;min-height:36px!important;
 padding:6px 8px!important;border:1px solid #d1a154!important;border-radius:999px!important;
 background:linear-gradient(125deg,#fff2d6,#f3d9a7)!important;
 color:#421f3a!important;font:600 clamp(11px,3vw,17px) Georgia,serif!important
}
body.aneira-luxe-diary[data-diary-view="write"] .diary-spread .diary-editor-leaf{
 box-sizing:border-box!important;display:flex!important;flex-direction:column!important;
 width:100%!important;min-height:0!important;max-height:none!important;
 padding:0 0 calc(8px + env(safe-area-inset-bottom,0px))!important;
 margin:0!important;border:none!important;border-radius:0!important;
 background:transparent!important;box-shadow:none!important;overflow:visible!important
}
body.aneira-luxe-diary[data-diary-view="write"] .diary-editor-head{display:block!important;min-height:0!important;margin:0 0 8px!important}
body.aneira-luxe-diary[data-diary-view="write"] .diary-visible-title-wrap{display:block!important}
body.aneira-luxe-diary[data-diary-view="write"] #diary-visible-title{
 box-sizing:border-box!important;width:100%!important;min-height:43px!important;
 border:1.5px solid #ddb16d!important;border-radius:14px!important;
 background:linear-gradient(120deg,#fff1d7,#f9ddb3)!important;
 color:#4e2042!important;font:italic 400 clamp(15px,4vw,22px) Georgia,serif!important;
 padding:7px 14px!important
}
body.aneira-luxe-diary[data-diary-view="write"] .diary-editor-controls{
 display:flex!important;flex-flow:row nowrap!important;justify-content:space-around!important;
 margin:0 0 9px!important;gap:5px!important
}
body.aneira-luxe-diary[data-diary-view="write"] .diary-modes{
 display:flex!important;flex:1!important;width:100%!important;
 justify-content:space-around!important;gap:6px!important;align-items:center!important
}
body.aneira-luxe-diary[data-diary-view="write"] .diary-modes label{
 display:inline-flex!important;align-items:center!important;
 color:#ffe7ba!important;text-shadow:0 1px 4px #1b0717!important;
 font:600 clamp(11px,3.25vw,18px) Georgia,serif!important;white-space:nowrap!important;gap:5px!important
}
body.aneira-luxe-diary[data-diary-view="write"] .diary-modes input{
 width:19px!important;height:19px!important;flex:0 0 19px!important;
 border:2px solid #e0ab5e!important;border-radius:5px!important;
 background:#4a1c39!important;box-shadow:none!important
}
body.aneira-luxe-diary[data-diary-view="write"] .diary-modes input:checked{
 background:#f7d892!important;box-shadow:0 0 7px #f0bf6c!important
}
body.aneira-luxe-diary[data-diary-view="write"] #ref-form,
body.aneira-luxe-diary[data-diary-view="write"] .diary-entries{
 display:block!important;flex:none!important;overflow:visible!important;min-height:0!important
}
body.aneira-luxe-diary .diary-entry-title-label{display:none!important}
body.aneira-luxe-diary[data-diary-view="write"] .diary-guided{margin:0 0 7px!important}
body.aneira-luxe-diary[data-diary-view="write"] .diary-selectors select{
 background:#fff0d6!important;border:1px solid #d5a354!important;
 color:#532e43!important;border-radius:10px!important;
 min-height:30px!important;font-size:clamp(10px,2.7vw,14px)!important
}
body.aneira-luxe-diary[data-diary-view="write"] .diary-guided-prompt{
 box-sizing:border-box!important;display:flex!important;align-items:center!important;
 justify-content:center!important;min-height:55px!important;margin:0 0 6px!important;
 padding:9px 12px!important;
 border:1.5px solid #dfaa57!important;border-radius:15px!important;
 background:linear-gradient(110deg,#5b183e,#37102e,#601b43)!important;
 color:#fbe5bd!important;box-shadow:0 0 8px #e7b15f88!important;
 font:italic 500 clamp(12px,3.4vw,19px)/1.25 Georgia,serif!important;text-align:center!important
}
body.aneira-luxe-diary[data-diary-view="write"] .diary-guided-prompt::before{
 content:'❀'!important;color:#e5b568!important;font-size:22px!important
}
body.aneira-luxe-diary[data-diary-view="write"] .diary-guided-prompt::after{content:none!important}
body.aneira-luxe-diary[data-diary-view="write"] .diary-paper{
 box-sizing:border-box!important;width:100%!important;
 height:clamp(550px,73dvh,960px)!important;min-height:550px!important;flex:0 0 auto!important;
 border:2px solid #e1ae5d!important;border-radius:clamp(14px,3vw,24px)!important;
 padding:clamp(9px,2vw,19px)!important;
 box-shadow:0 0 0 2px #64384b,0 0 15px #e6ac67bb,inset 0 0 8px #ffe5b2!important
}
body.aneira-luxe-diary[data-diary-view="write"] .diary-paper::before{
 content:''!important;display:block!important;position:absolute!important;z-index:0!important;
 inset:calc(var(--diary-paper-inset) + var(--diary-writing-top) - 7px) 7.3% 6.5% 7.3%!important;
 width:auto!important;height:auto!important;padding:0!important;margin:0!important;
 border:0!important;border-radius:0!important;box-shadow:none!important;
 background:repeating-linear-gradient(to bottom,transparent 0px,transparent 28.8px,var(--diary-rule) 29px,var(--diary-rule) 30px)!important;
 pointer-events:none!important
}
body.aneira-luxe-diary[data-diary-view="write"] .diary-paper .diary-ink{
 box-sizing:border-box!important;z-index:1!important;position:relative!important;
 flex:1 1 auto!important;width:100%!important;max-width:100%!important;
 padding:var(--diary-writing-top) 5% 0!important;margin:0!important;
 font-family:var(--handwriting)!important;font-size:clamp(18px,4.5vw,26px)!important;
 line-height:var(--diary-line-height)!important;
 color:var(--diary-ink)!important;background:transparent!important;
 border:0!important;overflow:hidden!important;resize:none!important
}
body.aneira-luxe-diary[data-diary-view="write"] .diary-paper[data-stationery="champagne_gold"]{--diary-rule:rgba(91,59,46,.53)}
body.aneira-luxe-diary[data-diary-view="write"] .diary-paper[data-stationery="plum_luxe"]{--diary-rule:rgba(255,201,161,.45)}
body.aneira-luxe-diary[data-diary-view="write"] .diary-bottom-controls{
 box-sizing:border-box!important;display:grid!important;
 grid-template-columns:minmax(0,1fr) minmax(0,1fr) minmax(0,1.17fr)!important;
 width:100%!important;gap:5px!important;padding:12px 2px 5px!important
}
body.aneira-luxe-diary[data-diary-view="write"] .diary-bottom-controls>button{
 display:flex!important;box-sizing:border-box!important;min-width:0!important;
 min-height:48px!important;margin:0!important;padding:6px 5px!important;
 align-items:center!important;justify-content:center!important;
 border-radius:999px!important;text-decoration:none!important;cursor:pointer!important
}
body.aneira-luxe-diary[data-diary-view="write"] .diary-bottom-controls .diary-options-link{
 background:linear-gradient(125deg,#5b1c42,#38102d)!important;color:#f7d69b!important;
 border:1px solid #d7a75a!important;box-shadow:0 0 4px #c99d5d6e!important
}
body.aneira-luxe-diary[data-diary-view="write"] .diary-control-glyph{
 margin-right:4px!important;font:600 clamp(12px,3.7vw,19px) Georgia,serif!important
}
body.aneira-luxe-diary[data-diary-view="write"] .diary-control-copy{
 min-width:0!important;display:flex!important;align-items:flex-start!important;
 flex-direction:column!important;text-align:left!important;
 font:600 clamp(10px,2.7vw,15px)/1.1 Georgia,serif!important
}
body.aneira-luxe-diary[data-diary-view="write"] .diary-control-copy small{
 display:block!important;max-width:100%!important;overflow:hidden!important;
 text-overflow:ellipsis!important;white-space:nowrap!important;
 font:400 clamp(9px,2.3vw,12px) Georgia,serif!important;color:#f6d997!important
}
body.aneira-luxe-diary[data-diary-view="write"] #diary-top-save{
 display:inline-flex!important;align-items:center!important;justify-content:center!important;
 background:linear-gradient(180deg,#fff5d6,#e9b95f)!important;
 color:#421e37!important;border:2px solid #c99843!important;box-shadow:0 2px 7px #945b4785!important;
 font:700 clamp(10px,2.65vw,17px) Georgia,serif!important;white-space:normal!important
}
body.aneira-luxe-diary[data-diary-view="write"] #ref-add,
body.aneira-luxe-diary[data-diary-view="write"] .diary-actions{display:none!important}
@media(max-width:430px){
 body.aneira-luxe-diary[data-diary-view="write"] .diary-paper{height:clamp(540px,72dvh,820px)!important;min-height:540px!important}
 body.aneira-luxe-diary[data-diary-view="write"] .diary-bottom-controls>button{min-height:46px!important;padding:5px 3px!important}
}



/* Final specific footer-grid correction: older diary-options-link rules
   explicitly forced grid-column:1/grid-row:2 and collapsed the controls. */
body.aneira-luxe-diary[data-diary-view="write"] .diary-bottom-controls{
 display:grid!important;
 grid-template-columns:minmax(0,1fr) minmax(0,1fr) minmax(0,1.12fr)!important;
 grid-template-rows:minmax(46px,auto)!important;
 grid-auto-flow:row!important;gap:5px!important
}
body.aneira-luxe-diary[data-diary-view="write"] .diary-bottom-controls>button{
 margin:0!important;justify-self:stretch!important;align-self:stretch!important;
 order:0!important;width:100%!important;min-width:0!important
}
body.aneira-luxe-diary[data-diary-view="write"] .diary-bottom-controls>#page-options-open{
 grid-column:1!important;grid-row:1!important;padding:6px 4px!important
}
body.aneira-luxe-diary[data-diary-view="write"] .diary-bottom-controls>#handwriting-options-open{
 grid-column:2!important;grid-row:1!important;padding:6px 4px!important
}
body.aneira-luxe-diary[data-diary-view="write"] .diary-bottom-controls>#diary-top-save{
 grid-column:3!important;grid-row:1!important;min-height:46px!important
}
body.aneira-luxe-diary[data-diary-view="write"] .diary-bar-lotus{
 background:url("data:image/svg+xml,%3Csvg%20xmlns%3D%22http%3A%2F%2Fwww.w3.org%2F2000%2Fsvg%22%20viewBox%3D%220%200%20100%2085%22%3E%3Cg%20fill%3D%22none%22%20stroke%3D%22%23EBC16C%22%20stroke-width%3D%222.8%22%20stroke-linejoin%3D%22round%22%20stroke-linecap%3D%22round%22%3E%3Cpath%20d%3D%22M50%2064C35%2047%2031%2026%2050%207C69%2026%2065%2047%2050%2064Z%22%2F%3E%3Cpath%20d%3D%22M49%2065C29%2059%2015%2045%2016%2024C35%2029%2048%2042%2049%2065Z%22%2F%3E%3Cpath%20d%3D%22M51%2065C71%2059%2085%2045%2084%2024C65%2029%2052%2042%2051%2065Z%22%2F%3E%3Cpath%20d%3D%22M50%2067C29%2075%2010%2064%205%2048C24%2043%2041%2054%2050%2067Z%22%2F%3E%3Cpath%20d%3D%22M50%2067C71%2075%2090%2064%2095%2048C76%2043%2059%2054%2050%2067Z%22%2F%3E%3Cpath%20d%3D%22M25%2077Q50%2083%2075%2077%22%2F%3E%3C%2Fg%3E%3C%2Fsvg%3E") center/contain no-repeat!important;
 filter:drop-shadow(0 0 4px #e1ad5a)!important
}
/* Keep the two-page choice book fully extended to the lower mobile edge. */
body.aneira-luxe-diary[data-diary-view="choice"] .diary-choice-buttons{
 height:clamp(570px,97dvh,1100px)!important
}



/* IRONCLAD — OPEN JOURNAL SCREEN ONLY.
   No editor, data, navigation destinations, or journal functions altered. */
body.aneira-luxe-diary:has(#diary-choice:not([hidden])) header.top,
body.aneira-luxe-diary:has(#diary-choice:not([hidden])) nav.tool-nav,
body.aneira-luxe-diary:has(#diary-choice:not([hidden])) #diary-choice>h1,
body.aneira-luxe-diary:has(#diary-choice:not([hidden])) #diary-choice>p{
 display:none!important;
}
body.aneira-luxe-diary:has(#diary-choice:not([hidden])) .diary-world{
 padding:5px 4px 12px!important;
}
body.aneira-luxe-diary:has(#diary-choice:not([hidden])) #diary-choice{
 margin:0!important;padding:0!important;gap:0!important;
 border:0!important;background:transparent!important;
 box-shadow:none!important;min-height:0!important;
}
body.aneira-luxe-diary:has(#diary-choice:not([hidden])) .diary-choice-buttons{
 margin:0 auto!important;width:100%!important;max-width:100%!important;
 height:clamp(590px,97dvh,1100px)!important;
 border:3px solid #f5ca79!important;border-radius:22px!important;
 box-shadow:0 0 0 3px #643451,0 0 24px #ffdb8bb8,0 9px 23px #25051c!important;
 background:linear-gradient(90deg,#6a274c,#ffdf95 49.8%,#6a274c 50.2%,#602143)!important;
 overflow:hidden!important;gap:2px!important;
}
body.aneira-luxe-diary:has(#diary-choice:not([hidden])) .diary-choice-buttons button{
 box-sizing:border-box!important;
 align-items:flex-end!important;justify-content:center!important;
 padding:0 4px clamp(26px,5.5dvh,57px)!important;
 filter:brightness(1.27) saturate(1.12)!important;
 background-blend-mode:normal!important;
 border-color:#eec378!important;
 box-shadow:inset 0 0 22px #ffe6a799!important;
}
body.aneira-luxe-diary:has(#diary-choice:not([hidden])) .diary-choice-pill{
 box-sizing:border-box!important;min-height:clamp(53px,7dvh,75px)!important;
 min-width:min(94%,235px)!important;
 display:inline-flex!important;align-items:center!important;justify-content:center!important;
 padding:12px clamp(7px,2vw,22px)!important;
 border:2px solid #d69c43!important;border-radius:999px!important;
 background:linear-gradient(180deg,#fffce5 0%,#fff0b5 39%,#ffd66c 80%,#f1b74b 100%)!important;
 box-shadow:inset 0 2px 4px #ffffffdb,0 4px 9px #8b4d4877,0 0 12px #ffe2a9aa!important;
 color:#54203e!important;
 font:700 clamp(12px,3.4vw,20px)/1.15 Georgia,serif!important;
 white-space:normal!important;text-align:center!important;
 text-shadow:0 1px #fff5d9!important;
}
@media(max-width:430px){
 body.aneira-luxe-diary:has(#diary-choice:not([hidden])) .diary-choice-pill{
  min-height:clamp(51px,6.5dvh,68px)!important;
  font-size:clamp(12px,3.35vw,16px)!important;
 }
}


/* ANEIRA MOBILE JOURNAL RESTORATION — proportional cover and clean lower edge.
   Undo the forced full-width/full-height background stretch. Retain the
   original portrait artwork geometry, cover click target and opening animation. */
@media(max-width:600px){
 body.aneira-luxe-diary:not(.diary-opened) .diary-world:has(#diary-cover-stage:not([hidden])){
  width:100%!important;max-width:100%!important;
  height:auto!important;min-height:0!important;max-height:none!important;
  display:block!important;overflow:visible!important;
  padding:3px 4px 9px!important;margin:0 auto!important;
 }
 body.aneira-luxe-diary:not(.diary-opened) .diary-cover-stage:not([hidden]){
  display:flex!important;align-items:center!important;justify-content:center!important;
  box-sizing:border-box!important;width:100%!important;
  height:100dvh!important;max-height:100dvh!important;
  min-height:0!important;overflow:hidden!important
 }
 body.aneira-luxe-diary:not(.diary-opened) .diary-cover-stage:not([hidden]) .diary-cover{
  box-sizing:border-box!important;display:block!important;
  flex:none!important;aspect-ratio:550/825!important;
  width:auto!important;height:min(96dvh,calc((100vw - 8px)*1.5),780px)!important;max-width:100%!important;
  background-size:100% 100%!important;
 }
 body.aneira-luxe-diary:not(.diary-opened) .diary-world:has(#diary-cover-stage:not([hidden]))>#message:empty{
  display:none!important;height:0!important;margin:0!important;padding:0!important
 }
 /* The choice spread previously used a 97dvh height PLUS its gold frame,
    which left a hard horizontal stroke at the viewport's lower edge. */
 body.aneira-luxe-diary:has(#diary-choice:not([hidden])) .diary-choice-buttons{
  height:min(94dvh,1000px)!important;
  border-bottom:0!important;
  box-shadow:0 0 12px #ffdb8b7a!important;
 }
}


/* ANEIRA DIARY UNIFIED EDITOR V4 — the sole owner of final diary/choice geometry.
   Reference assets and APIs unchanged. No translating interactive hit targets. */
body.aneira-luxe-diary .diary-options-dialog .diary-options-pane[hidden]{display:none!important}
body.aneira-luxe-diary .diary-options-dialog{box-sizing:border-box;width:min(96vw,680px)!important;max-height:87dvh!important;overflow:auto!important;background:linear-gradient(150deg,#48152f,#2d0b28)!important;color:#ffeac1!important;border:2px solid #dfb36c!important;border-radius:20px!important;padding:15px!important}
body.aneira-luxe-diary .diary-options-dialog h2,body.aneira-luxe-diary .diary-options-dialog h3{color:#ffe3ac!important;font:italic 500 clamp(22px,5vw,29px) Georgia,serif!important;text-align:center!important;margin:5px 0 12px!important}
body.aneira-luxe-diary .diary-options-dialog .diary-options-pane{margin-top:12px!important}
body.aneira-luxe-diary .diary-stationery-grid{display:grid!important;grid-template-columns:repeat(3,minmax(0,1fr))!important;gap:9px 7px!important}
body.aneira-luxe-diary .diary-stationery-grid label{display:flex!important;flex-direction:column!important;align-items:center!important;min-width:0!important;cursor:pointer!important;position:relative!important}
body.aneira-luxe-diary .diary-stationery-grid img{display:block!important;box-sizing:border-box!important;width:100%!important;height:auto!important;aspect-ratio:720/835!important;object-fit:fill!important;border:2px solid #ca9c51!important;border-radius:11px!important}
body.aneira-luxe-diary .diary-stationery-grid label:after{display:none!important;content:none!important}
body.aneira-luxe-diary .diary-stationery-grid span{position:relative!important;transform:none!important;margin-top:3px!important;border-radius:9px!important;padding:3px!important;font:600 clamp(10px,2.6vw,14px) Georgia,serif!important;text-align:center!important;color:#421a30!important;background:#ffedc9!important}
body.aneira-luxe-diary .diary-font-list{display:flex!important;flex-direction:column!important;gap:8px!important}
body.aneira-luxe-diary .diary-font-list label{display:grid!important;grid-template-columns:22px minmax(80px,1fr) minmax(0,1.5fr)!important;align-items:center!important;gap:6px!important;background:#fff3d8!important;color:#42172d!important;padding:8px!important;border:1px solid #d0a366!important;border-radius:12px!important;min-height:48px!important;cursor:pointer!important}
body.aneira-luxe-diary .diary-font-list input{width:19px!important;height:19px!important;accent-color:#8b3055!important}
body.aneira-luxe-diary .diary-font-list span{font-size:clamp(15px,4vw,25px)!important;white-space:nowrap!important;text-overflow:ellipsis!important;overflow:hidden!important}
body.aneira-luxe-diary .diary-options-dialog .diary-dialog-close{z-index:9!important;position:absolute!important;top:0!important;right:0!important;cursor:pointer!important}
body.aneira-luxe-diary[data-diary-view="write"]{height:100dvh!important;min-height:100dvh!important;overflow:hidden!important;background:#300a26!important}
body.aneira-luxe-diary[data-diary-view="write"] .top,body.aneira-luxe-diary[data-diary-view="write"] .tool-nav{display:none!important}
body.aneira-luxe-diary[data-diary-view="write"] .diary-world{display:flex!important;flex-direction:column!important;width:100%!important;max-width:980px!important;height:100dvh!important;min-height:0!important;overflow:hidden!important;box-sizing:border-box!important;padding:calc(env(safe-area-inset-top,0px) + 3px) 7px calc(env(safe-area-inset-bottom,0px) + 5px)!important;margin:0 auto!important;gap:4px!important}
body.aneira-luxe-diary[data-diary-view="write"] .diary-spread:not([hidden]){display:flex!important;flex:1 1 auto!important;flex-direction:column!important;min-height:0!important;width:100%!important;max-width:none!important;gap:0!important;overflow:hidden!important;filter:none!important}
body.aneira-luxe-diary[data-diary-view="write"] .diary-view-bar{display:grid!important;grid-template-columns:minmax(0,1fr) 55px minmax(0,1fr)!important;align-items:center!important;flex:0 0 39px!important;min-height:39px!important;width:100%!important;padding:0 4px!important;gap:4px!important;margin:0!important}
body.aneira-luxe-diary[data-diary-view="write"] #diary-back-to-choices{display:inline-block!important;min-width:0!important;padding:0!important;color:#ffe2ac!important;font:600 clamp(13px,3.8vw,18px) Georgia,serif!important;text-align:left!important;background:none!important;border:0!important;box-shadow:none!important}
body.aneira-luxe-diary[data-diary-view="write"] #diary-view-history,body.aneira-luxe-diary[data-diary-view="write"] #diary-view-write{display:none!important}
body.aneira-luxe-diary[data-diary-view="write"] .diary-bar-lotus{width:45px!important;height:37px!important;background-size:contain!important}
body.aneira-luxe-diary[data-diary-view="write"] .diary-date{justify-content:flex-end!important}
body.aneira-luxe-diary[data-diary-view="write"] .diary-date input{box-sizing:border-box!important;max-width:160px!important;width:100%!important;min-width:0!important;min-height:32px!important;background:#ffefd1!important;color:#39152d!important;border:1px solid #c99750!important;border-radius:999px!important;padding:2px 5px!important;font:600 clamp(10px,2.9vw,13px) Georgia,serif!important;text-align:center!important}
body.aneira-luxe-diary[data-diary-view="write"] .diary-editor-leaf:not([hidden]){box-sizing:border-box!important;display:flex!important;flex-direction:column!important;flex:1 1 auto!important;min-width:0!important;min-height:0!important;max-height:none!important;width:100%!important;overflow:hidden!important;padding:0!important;margin:0!important;gap:4px!important;border:0!important;border-radius:0!important;background:transparent!important;box-shadow:none!important}
body.aneira-luxe-diary[data-diary-view="write"] .diary-editor-controls{display:flex!important;box-sizing:border-box!important;order:0!important;flex:0 0 35px!important;min-height:35px!important;margin:0!important;padding:0 3px!important;align-items:center!important}
body.aneira-luxe-diary[data-diary-view="write"] .diary-modes{box-sizing:border-box!important;display:grid!important;grid-template-columns:1fr 1fr!important;width:100%!important;gap:4px!important;margin:0!important;padding:0!important;align-items:center!important}
body.aneira-luxe-diary[data-diary-view="write"] .diary-modes label{display:flex!important;justify-content:center!important;align-items:center!important;min-width:0!important;gap:6px!important;color:#ffe7bb!important;white-space:nowrap!important;font:600 clamp(11px,3.1vw,16px) Georgia,serif!important}
body.aneira-luxe-diary[data-diary-view="write"] .diary-modes input{box-sizing:border-box!important;appearance:none!important;width:21px!important;height:21px!important;margin:0!important;flex:none!important;border:2px solid #d9aa5c!important;border-radius:6px!important;background:transparent!important;cursor:pointer!important}
body.aneira-luxe-diary[data-diary-view="write"] .diary-modes input:checked{background:linear-gradient(#ffedc4,#e4b966)!important;box-shadow:0 0 6px #e9b45b80!important}
body.aneira-luxe-diary[data-diary-view="write"] .diary-modes input:checked:after{content:'✓'!important;display:block!important;line-height:18px!important;text-align:center!important;color:#57203f!important;font-size:19px!important;font-weight:700!important}
body.aneira-luxe-diary[data-diary-view="write"] .diary-editor-head{box-sizing:border-box!important;display:flex!important;order:1!important;flex:0 0 39px!important;height:39px!important;min-height:0!important;margin:0!important;padding:0 2px!important}
body.aneira-luxe-diary[data-diary-view="write"] .diary-visible-title-wrap{display:block!important;width:100%!important;min-width:0!important}
body.aneira-luxe-diary[data-diary-view="write"] #diary-visible-title{box-sizing:border-box!important;display:block!important;width:100%!important;height:39px!important;min-height:39px!important;max-height:39px!important;border:1px solid #d5a054!important;border-radius:999px!important;background:#ffebc8!important;color:#491b3c!important;padding:5px 17px!important;font:italic 500 clamp(15px,4.4vw,21px) Georgia,serif!important}
body.aneira-luxe-diary[data-diary-view="write"] #ref-form{box-sizing:border-box!important;display:flex!important;flex-direction:column!important;flex:1 1 auto!important;order:2!important;min-height:0!important;min-width:0!important;margin:0!important;padding:0!important;overflow:hidden!important}
body.aneira-luxe-diary[data-diary-view="write"] .diary-entries{display:flex!important;flex-direction:column!important;flex:1 1 auto!important;min-width:0!important;min-height:0!important;overflow:auto!important}
body.aneira-luxe-diary[data-diary-view="write"] .diary-entry:not([hidden]){display:flex!important;flex-direction:column!important;flex:1 1 auto!important;min-height:0!important;min-width:0!important;width:100%!important;margin:0!important;padding:0!important}
body.aneira-luxe-diary[data-diary-view="write"] .diary-entry-title-label{display:none!important}
body.aneira-luxe-diary[data-diary-view="write"] .diary-guided{display:flex!important;flex-direction:column!important;flex:0 0 auto!important;gap:3px!important;margin:0 0 4px!important}
body.aneira-luxe-diary[data-diary-view="write"] .diary-entry.is-free .diary-guided{display:none!important}
body.aneira-luxe-diary[data-diary-view="write"] .diary-selectors{display:none!important;grid-template-columns:repeat(2,minmax(0,1fr))!important;gap:5px!important}
body.aneira-luxe-diary[data-diary-view="write"] .diary-guided.show-question-options .diary-selectors{display:grid!important}
body.aneira-luxe-diary[data-diary-view="write"] .diary-guided .diary-selectors select{box-sizing:border-box!important;width:100%!important;min-width:0!important;min-height:36px!important;background:#fff0d4!important;color:#471a36!important;border:1px solid #d5a257!important;border-radius:9px!important;font:12px Georgia,serif!important}
body.aneira-luxe-diary[data-diary-view="write"] .diary-guided-prompt{display:flex!important;align-items:center!important;min-height:50px!important;padding:7px 10px!important;margin:0!important;background:#59183e!important;color:#ffe9c9!important;border:1px solid #d2a354!important;border-radius:14px!important;font:italic 500 clamp(12px,3.3vw,18px)/1.25 Georgia,serif!important;text-align:center!important;cursor:pointer!important}
body.aneira-luxe-diary[data-diary-view="write"] .diary-guided-prompt:before{content:'❁'!important;margin-right:8px!important;color:#dfb265!important;font-size:19px!important;flex:none!important}
body.aneira-luxe-diary[data-diary-view="write"] .diary-guided-prompt:after{content:none!important}
body.aneira-luxe-diary[data-diary-view="write"] .diary-pages{box-sizing:border-box!important;display:flex!important;flex-direction:column!important;flex:1 1 auto!important;min-height:0!important;min-width:0!important;width:100%!important;gap:7px!important;overflow:auto!important;padding:0!important;margin:0!important}
body.aneira-luxe-diary[data-diary-view="write"] .diary-pages>.diary-paper{box-sizing:border-box!important;position:relative!important;display:block!important;flex:0 0 100%!important;align-self:stretch!important;width:100%!important;min-width:100%!important;max-width:100%!important;height:100%!important;min-height:0!important;max-height:none!important;overflow:hidden!important;margin:0!important;padding:0!important;border:0!important;border-radius:14px!important;background-position:center!important;background-repeat:no-repeat!important;background-size:100% 100%!important;box-shadow:0 0 6px #be9048!important;container-type:normal!important}
body.aneira-luxe-diary[data-diary-view="write"] .diary-paper{--ink-color:#471d38;--placeholder-color:#825873;background-image:url('/dashboard/aneira-diary-paper/aneira_reference_champagne_gold.webp?rev=reference-2')!important}
body.aneira-luxe-diary[data-diary-view="write"] .diary-paper[data-stationery="rose_champagne"]{--ink-color:#421a39;--placeholder-color:#936979;background-image:url('/dashboard/aneira-diary-paper/aneira_reference_rose_champagne.webp?rev=reference-2')!important}
body.aneira-luxe-diary[data-diary-view="write"] .diary-paper[data-stationery="plum_luxe"]{--ink-color:#ffe8bf;--placeholder-color:#eccd9f;background-image:url('/dashboard/aneira-diary-paper/aneira_reference_plum_luxe.webp?rev=reference-2')!important}
body.aneira-luxe-diary[data-diary-view="write"] .diary-paper[data-stationery="emerald_gold"]{--ink-color:#ffe9c5;--placeholder-color:#e8cda2;background-image:url('/dashboard/aneira-diary-paper/aneira_reference_emerald_gold.webp?rev=reference-2')!important}
body.aneira-luxe-diary[data-diary-view="write"] .diary-paper[data-stationery="sapphire_royale"]{--ink-color:#ffedc6;--placeholder-color:#d9c29c;background-image:url('/dashboard/aneira-diary-paper/aneira_reference_sapphire_royale.webp?rev=reference-2')!important}
body.aneira-luxe-diary[data-diary-view="write"] .diary-paper[data-stationery="sunset_glow"]{--ink-color:#fff3df;--placeholder-color:#f7d8a7;background-image:url('/dashboard/aneira-diary-paper/aneira_reference_sunset_glow.webp?rev=reference-2')!important}
body.aneira-luxe-diary[data-diary-view="write"] .diary-paper[data-stationery="sunset_glow"] .diary-ink{text-shadow:0 1px 2px #21071c,0 -1px 1px #21071c!important}
body.aneira-luxe-diary[data-diary-view="write"] .diary-paper:before,body.aneira-luxe-diary[data-diary-view="write"] .diary-paper:after{display:none!important;content:none!important}
body.aneira-luxe-diary[data-diary-view="write"] .diary-paper-head,body.aneira-luxe-diary[data-diary-view="write"] .ref-question-full{display:none!important}
body.aneira-luxe-diary[data-diary-view="write"] .diary-paper .diary-ink{box-sizing:border-box!important;display:block!important;position:absolute!important;z-index:2!important;left:6%!important;right:5%!important;top:var(--diary-ink-top,75px)!important;bottom:5.2%!important;width:89%!important;max-width:none!important;height:auto!important;min-height:0!important;margin:0!important;padding:0!important;overflow:auto!important;resize:none!important;background:transparent!important;border:0!important;outline:none!important;caret-color:#d5a04f!important;color:var(--ink-color)!important;font-family:var(--handwriting)!important;font-size:clamp(22px,5.8vw,29px)!important;line-height:var(--diary-rule-step,40px)!important;letter-spacing:0!important;white-space:pre-wrap!important;overflow-wrap:anywhere!important}
body.aneira-luxe-diary[data-diary-view="write"] .diary-paper .diary-ink::placeholder{color:var(--placeholder-color)!important}
body.aneira-luxe-diary[data-diary-view="write"] .diary-bottom-controls{box-sizing:border-box!important;display:grid!important;grid-template-columns:minmax(0,1fr) minmax(0,1fr) minmax(0,1.08fr)!important;order:3!important;flex:0 0 43px!important;width:100%!important;height:43px!important;min-height:43px!important;gap:5px!important;margin:0!important;padding:0!important;background:none!important;border:0!important}
body.aneira-luxe-diary[data-diary-view="write"] .diary-bottom-controls>button{box-sizing:border-box!important;display:flex!important;align-items:center!important;justify-content:center!important;gap:3px!important;min-width:0!important;min-height:40px!important;max-height:40px!important;height:40px!important;margin:0!important;padding:3px!important;border:1px solid #d1a45e!important;border-radius:999px!important;background:#471535!important;color:#ffe5b3!important;cursor:pointer!important}
body.aneira-luxe-diary[data-diary-view="write"] .diary-bottom-controls>button#diary-top-save{background:#ffe0a1!important;color:#411b38!important;font:600 clamp(11px,3.1vw,16px) Georgia,serif!important}
body.aneira-luxe-diary[data-diary-view="write"] .diary-control-glyph{font-size:clamp(13px,3.9vw,19px)!important}
body.aneira-luxe-diary[data-diary-view="write"] .diary-control-copy{display:flex!important;flex-direction:column!important;gap:0!important;font:600 clamp(10px,2.7vw,14px)/1.05 Georgia,serif!important}
body.aneira-luxe-diary[data-diary-view="write"] .diary-control-copy small{color:#f9d49b!important;font:400 clamp(9px,2.4vw,12px)/1.05 Georgia,serif!important}
body.aneira-luxe-diary[data-diary-view="write"] .diary-world>#message:empty{display:none!important}
/* REBUILT JOURNAL OPENING: native book spread with real saved index.
   The book is intentionally top-aligned; no translated click targets or screenshot text. */
body.aneira-luxe-diary[data-diary-view="choice"]{margin:0!important;min-height:100dvh!important;overflow-x:hidden!important;background:radial-gradient(ellipse at 50% 40%,#6c325a 0%,#35132d 68%,#250e27 100%)!important}
body.aneira-luxe-diary[data-diary-view="choice"] .top,body.aneira-luxe-diary[data-diary-view="choice"] .tool-nav{display:none!important}
body.aneira-luxe-diary[data-diary-view="choice"] .diary-world{box-sizing:border-box!important;display:block!important;width:100%!important;max-width:850px!important;min-height:0!important;height:auto!important;margin:0 auto!important;padding:calc(env(safe-area-inset-top,0px) + 2px) 7px 8px!important}
body.aneira-luxe-diary[data-diary-view="choice"] #diary-spread:not([hidden]){box-sizing:border-box!important;display:block!important;width:100%!important;max-width:none!important;min-height:0!important;height:auto!important;margin:0!important;padding:0!important;filter:none!important}
body.aneira-luxe-diary[data-diary-view="choice"] #diary-choice:not([hidden]){box-sizing:border-box!important;display:flex!important;flex-direction:column!important;gap:5px!important;width:100%!important;max-width:none!important;margin:0!important;padding:0!important;border:0!important;border-radius:0!important;background:transparent!important;box-shadow:none!important;overflow:visible!important}
body.aneira-luxe-diary[data-diary-view="choice"] .diary-choice-home{display:flex!important;align-items:center!important;justify-content:center!important;box-sizing:border-box!important;flex:0 0 37px!important;min-height:37px!important;margin:0!important;padding:0!important}
body.aneira-luxe-diary[data-diary-view="choice"] .diary-choice-home a{display:inline-flex!important;align-items:center!important;justify-content:center!important;gap:5px!important;min-height:37px!important;min-width:125px!important;padding:0 14px!important;border:1px solid #caa05f!important;border-radius:999px!important;background:#39122fb8!important;color:#ffe5b4!important;font:600 15px Georgia,serif!important;letter-spacing:2px!important;text-decoration:none!important;touch-action:manipulation!important}
body.aneira-luxe-diary[data-diary-view="choice"] .diary-choice-home-lotus{display:inline-flex!important;align-items:center!important;justify-content:center!important;width:26px!important;height:26px!important;color:#f2c675!important;font-size:27px!important}
body.aneira-luxe-diary[data-diary-view="choice"] .diary-choice-buttons{box-sizing:border-box!important;display:grid!important;position:relative!important;grid-template-columns:repeat(2,minmax(0,1fr))!important;grid-template-rows:minmax(0,1fr) 56px!important;column-gap:4px!important;row-gap:7px!important;width:100%!important;max-width:none!important;height:min(calc(100dvh - 124px),1020px)!important;min-height:450px!important;margin:0!important;padding:5px!important;border:2px solid #dbb168!important;border-radius:20px!important;background:linear-gradient(90deg,#693451 0%,#b67b6c 46%,#f8d99b 49.5%,#d6a15f 50.5%,#8b4265 54%,#63304e 100%)!important;box-shadow:0 8px 30px #1706188c!important;overflow:hidden!important}
body.aneira-luxe-diary[data-diary-view="choice"] .diary-choice-buttons>button{box-sizing:border-box!important;position:relative!important;display:flex!important;align-items:end!important;justify-content:center!important;grid-row:2!important;min-width:0!important;width:100%!important;height:56px!important;min-height:56px!important;margin:0!important;padding:0!important;border:0!important;background:none!important;box-shadow:none!important;transform:none!important;overflow:visible!important;cursor:pointer!important;touch-action:manipulation!important;pointer-events:auto!important;isolation:isolate!important;z-index:30!important}
body.aneira-luxe-diary[data-diary-view="choice"] #diary-choose-read{grid-column:1!important}
body.aneira-luxe-diary[data-diary-view="choice"] #diary-choose-write{grid-column:2!important}
body.aneira-luxe-diary[data-diary-view="choice"] .diary-choice-buttons>button:before,body.aneira-luxe-diary[data-diary-view="choice"] .diary-choice-buttons>button:after{display:none!important;content:none!important}
body.aneira-luxe-diary[data-diary-view="choice"] .diary-choice-pill{box-sizing:border-box!important;display:flex!important;position:static!important;align-items:center!important;justify-content:center!important;width:100%!important;min-width:0!important;height:52px!important;min-height:52px!important;max-height:52px!important;margin:0!important;padding:5px!important;border:1px solid #c59752!important;border-radius:999px!important;background:linear-gradient(180deg,#fff2d0,#e6b96d)!important;color:#4b1c39!important;font:700 clamp(12px,3.5vw,19px) Georgia,serif!important;text-align:center!important;transform:none!important;pointer-events:auto!important;box-shadow:0 3px 5px #270d2266!important}
body.aneira-luxe-diary[data-diary-view="choice"] .diary-book-index,body.aneira-luxe-diary[data-diary-view="choice"] .diary-book-right-lines{box-sizing:border-box!important;position:relative!important;display:flex!important;flex-direction:column!important;grid-row:1!important;min-height:0!important;min-width:0!important;height:100%!important;margin:0!important;overflow:hidden!important;background:radial-gradient(ellipse at 50% 35%,#fff5da 0%,#f4dfb1 67%,#dbb878 100%)!important;border:2px solid #d8ad64!important;box-shadow:inset 0 0 19px #9c5d3b73,0 2px 5px #2c0e2766!important}
body.aneira-luxe-diary[data-diary-view="choice"] .diary-book-index{grid-column:1!important;border-radius:14px 4px 5px 14px!important;padding:clamp(13px,4vw,28px) clamp(8px,2.5vw,23px) 12px!important}
body.aneira-luxe-diary[data-diary-view="choice"] .diary-book-index:before{content:'❦'!important;position:absolute!important;right:8px!important;top:1px!important;color:#b78043!important;font-size:31px!important;opacity:.65!important}
body.aneira-luxe-diary[data-diary-view="choice"] .diary-book-title{display:flex!important;flex-direction:column!important;align-items:center!important;gap:0!important;min-width:0!important;margin:0!important;color:#4d2040!important;font:italic 500 clamp(18px,5.2vw,38px)/1.15 Georgia,serif!important;text-align:center!important}
body.aneira-luxe-diary[data-diary-view="choice"] .diary-book-title span:first-child{font-size:1.15em!important}
body.aneira-luxe-diary[data-diary-view="choice"] .diary-book-flourish{margin:clamp(9px,2vh,19px) 0!important;text-align:center!important;color:#a16e3a!important;font:17px Georgia,serif!important}
body.aneira-luxe-diary[data-diary-view="choice"] .diary-book-index h2{margin:0 0 clamp(8px,2vh,18px)!important;color:#54243e!important;text-align:center!important;font:600 clamp(10px,2.8vw,17px) Georgia,serif!important;letter-spacing:clamp(1px,.65vw,3px)!important}
body.aneira-luxe-diary[data-diary-view="choice"] .diary-book-entries{display:flex!important;flex-direction:column!important;gap:5px!important;min-height:0!important;overflow-y:auto!important;overscroll-behavior:contain!important;padding:2px 1px 12px!important;scrollbar-width:thin!important}
body.aneira-luxe-diary[data-diary-view="choice"] .diary-book-entries .diary-index-item{box-sizing:border-box!important;display:grid!important;grid-template-columns:14px minmax(0,1fr) 14px!important;align-items:center!important;gap:5px!important;min-height:53px!important;width:100%!important;margin:0!important;padding:5px 6px!important;border:1px solid #d5b17b!important;border-radius:10px!important;background:#fff3d9a6!important;color:#4b213d!important;box-shadow:0 1px 3px #ae814544!important;cursor:pointer!important;touch-action:manipulation!important}
body.aneira-luxe-diary[data-diary-view="choice"] .diary-book-entries .diary-index-quill{color:#ae793a!important;font-size:16px!important}
body.aneira-luxe-diary[data-diary-view="choice"] .diary-book-entries .diary-index-copy{display:flex!important;flex-direction:column!important;min-width:0!important;align-items:flex-start!important;text-align:left!important}
body.aneira-luxe-diary[data-diary-view="choice"] .diary-book-entries .diary-index-copy strong{font:italic 600 clamp(11px,3vw,17px)/1.12 Georgia,serif!important;overflow-wrap:anywhere!important;color:#4b213d!important}
body.aneira-luxe-diary[data-diary-view="choice"] .diary-book-entries .diary-index-copy small{font:400 clamp(9px,2.5vw,13px) Georgia,serif!important;color:#633a4d!important}
body.aneira-luxe-diary[data-diary-view="choice"] .diary-book-entries .diary-index-arrow{font:25px Georgia,serif!important;color:#54243d!important}
body.aneira-luxe-diary[data-diary-view="choice"] .diary-book-entries .diary-index-empty{margin:15px 2px!important;text-align:center!important;color:#6a4155!important;font:italic 13px Georgia,serif!important}
body.aneira-luxe-diary[data-diary-view="choice"] .diary-book-right-lines{grid-column:2!important;border-radius:4px 14px 14px 5px!important;padding:0!important}
body.aneira-luxe-diary[data-diary-view="choice"] .diary-book-right-lines:before{content:''!important;position:absolute!important;inset:13% 8% 6%!important;background:repeating-linear-gradient(to bottom,transparent 0,transparent calc(7.5% - 1px),#9d815d 7.5%,transparent calc(7.5% + 1px))!important;opacity:.8!important}
body.aneira-luxe-diary[data-diary-view="choice"] .diary-book-right-lines:after{content:'❦'!important;position:absolute!important;right:10px!important;bottom:5px!important;font:34px Georgia,serif!important;color:#b78342!important}
/* Final book finish: remove inherited grid pseudo-items and neon legacy button styles. */
body.aneira-luxe-diary[data-diary-view="choice"] .diary-choice-buttons:before,
body.aneira-luxe-diary[data-diary-view="choice"] .diary-choice-buttons:after{content:none!important;display:none!important}
body.aneira-luxe-diary[data-diary-view="choice"] .diary-choice-buttons>button{align-self:stretch!important;justify-self:stretch!important}
body.aneira-luxe-diary[data-diary-view="choice"] .diary-choice-buttons .diary-choice-pill{background:#f0d29a!important;background-image:linear-gradient(180deg,#ffefc7 0%,#e8bb75 100%)!important;filter:none!important;color:#54253f!important;border:1px solid #bf8e4c!important;box-shadow:0 3px 6px #38132b55!important}
body.aneira-luxe-diary[data-diary-view="choice"] .diary-book-index:after{content:'❦'!important;position:absolute!important;left:8px!important;bottom:9px!important;color:#a16d3c!important;font:35px Georgia,serif!important;opacity:.8!important;pointer-events:none!important}
body.aneira-luxe-diary[data-diary-view="choice"] .diary-book-right-lines{background:radial-gradient(ellipse at 45% 40%,#fff6de,#f4deb0 72%,#d8ac71)!important}
body.aneira-luxe-diary[data-diary-view="choice"] .diary-book-right-lines:before{inset:10% 8% 6%!important}
body.aneira-luxe-diary[data-diary-view="choice"] .diary-book-title{font-family:Georgia,serif!important;font-size:clamp(19px,5vw,34px)!important}
/* Luxury book proportions and original gold-ornament stationery on the right. */
body.aneira-luxe-diary[data-diary-view="choice"] .diary-choice-buttons{height:min(79dvh,680px)!important;min-height:440px!important}
body.aneira-luxe-diary[data-diary-view="choice"] .diary-book-right-lines{background-image:url('/dashboard/aneira-diary-assets/champagne_gold.webp')!important;background-position:center!important;background-repeat:no-repeat!important;background-size:100% 100%!important}
body.aneira-luxe-diary[data-diary-view="choice"] .diary-book-right-lines:before,
body.aneira-luxe-diary[data-diary-view="choice"] .diary-book-right-lines:after{display:none!important;content:none!important}
body.aneira-luxe-diary[data-diary-view="choice"] .diary-book-index{background:radial-gradient(ellipse at 50% 35%,#fff3d7,#f1d8a5 76%,#d6ac6c)!important}
body.aneira-luxe-diary[data-diary-view="choice"] .diary-book-index:after{content:'❀　✧　❀'!important;position:absolute!important;bottom:8px!important;left:0!important;right:0!important;text-align:center!important;font:23px Georgia,serif!important;color:#b47c3b!important}
body.aneira-luxe-diary[data-diary-view="choice"] .diary-choice-buttons>button{filter:none!important;opacity:1!important}
body.aneira-luxe-diary[data-diary-view="choice"] .diary-choice-buttons .diary-choice-pill{background:#e8bb75!important;background-image:linear-gradient(to bottom,#f9e5b5 0%,#e1b46c 100%)!important;filter:none!important;opacity:1!important;text-shadow:none!important}
@media(max-width:420px){body.aneira-luxe-diary[data-diary-view="choice"] .diary-choice-buttons{height:min(78dvh,640px)!important;min-height:420px!important}}
/* Win over the older :has() choice overrides without changing writer rules. */
body.aneira-luxe-diary[data-diary-view="choice"]:has(#diary-choice:not([hidden])) .diary-choice-buttons{height:min(78dvh,650px)!important;max-height:650px!important;min-height:420px!important;grid-template-rows:minmax(0,1fr) 56px!important}
body.aneira-luxe-diary[data-diary-view="choice"]:has(#diary-choice:not([hidden])) .diary-choice-buttons>button .diary-choice-pill{background:#e8c080!important;background-image:linear-gradient(180deg,#f9e8c0,#ddb16b)!important;filter:none!important;box-shadow:0 2px 5px #3c1a2b70!important;border:1px solid #bd9251!important;transform:none!important}



@media(max-width:420px){body.aneira-luxe-diary[data-diary-view="choice"] .diary-choice-buttons{height:calc(100dvh - 118px)!important;min-height:430px!important}body.aneira-luxe-diary[data-diary-view="choice"] .diary-book-index{padding:15px 7px 9px!important}}

/* Keep the heading and brighter canvas confined to the open book. */
body.aneira-luxe-diary[data-toolbox="reflections"][data-diary-view="choice"]{
 background:
  radial-gradient(ellipse at 52% 18%,#9d5ccc8c,transparent 59%),
  radial-gradient(ellipse at 17% 69%,#7e39b682,transparent 57%),
  radial-gradient(ellipse at 89% 81%,#67289b85,transparent 55%),
  linear-gradient(145deg,#260b39 0%,#512575 51%,#2a103e 100%)!important;
}
body.aneira-luxe-diary[data-diary-view="choice"]:has(#diary-choice:not([hidden])) .diary-world{
 --diary-heading-space:clamp(112px,17dvh,178px);
 padding:calc(env(safe-area-inset-top,0px) + 8px) 7px calc(env(safe-area-inset-bottom,0px) + 12px)!important;
}
body.aneira-luxe-diary[data-diary-view="choice"] .diary-choice-heading{
 box-sizing:border-box;display:flex;flex-direction:column;justify-content:center;align-items:center;
 width:100%;align-self:stretch;margin:0 0 clamp(8px,1.4dvh,16px);
 min-height:var(--diary-heading-space);gap:clamp(6px,1.3dvh,13px);padding:10px 12px 15px;
 color:#49234f;text-align:center;
 background:radial-gradient(ellipse at 50% 22%,#fff9eb,transparent 74%),linear-gradient(105deg,#f5e0bb,#fff2d7 48%,#e9c89b);
 border-bottom:1px solid #c99b57;border-radius:16px 16px 8px 8px;
 box-shadow:inset 0 1px #fff9e8,0 5px 20px #28113650;
}
body.aneira-luxe-diary[data-diary-view="choice"] .diary-choice-heading h1{
 position:static;display:block!important;margin:0;color:#49234f;
 font:italic 600 clamp(27px,5vw,48px)/1.08 Georgia,serif;text-shadow:0 1px #fff9e9;
}
body.aneira-luxe-diary[data-diary-view="choice"]:has(#diary-choice:not([hidden])) .diary-choice-buttons{
 height:clamp(290px,calc(100dvh - var(--diary-heading-space) - 38px - env(safe-area-inset-top,0px) - env(safe-area-inset-bottom,0px)),780px)!important;
 min-height:290px!important;max-height:780px!important;
}
@media(max-height:480px){
 body.aneira-luxe-diary[data-diary-view="choice"]:has(#diary-choice:not([hidden])) .diary-world{--diary-heading-space:88px}
}
/* Full-viewport choice and cover. Keep the art and controls out of the
   legacy spread's two-column grid; its editor and history are untouched. */
body.aneira-luxe-diary:is(:not(.diary-opened):has(#diary-cover-stage:not([hidden])),[data-diary-view="choice"]:has(#diary-choice:not([hidden]))) .diary-world{
 width:100%!important;max-width:none!important;min-height:0!important;padding:0!important;margin:0!important;
}
body.aneira-luxe-diary:has(#diary-cover-stage:not([hidden])) :is(.top,.tool-nav),
body.aneira-luxe-diary:has(#diary-cover-stage:not([hidden])) .diary-world>#message:empty,
body.aneira-luxe-diary[data-diary-view="choice"] .diary-world>#message:empty{display:none!important}
body.aneira-luxe-diary #diary-cover-stage:not([hidden]),
body.aneira-luxe-diary[data-diary-view="choice"] #diary-spread:not([hidden]) #diary-choice:not([hidden]){
 position:fixed!important;inset:0!important;display:grid!important;place-items:center!important;
 grid-template:minmax(0,1fr) / minmax(0,1fr)!important;place-content:stretch!important;
 width:auto!important;height:100dvh!important;max-width:none!important;min-height:0!important;max-height:none!important;
 margin:0!important;padding:0!important;border:0!important;border-radius:0!important;box-shadow:none!important;
 overflow:hidden!important;box-sizing:border-box;background:#311037!important;isolation:isolate;
 --safe-top:env(safe-area-inset-top,0px);
 --safe-bottom:env(safe-area-inset-bottom,0px);
 --safe-side:max(env(safe-area-inset-left,0px),env(safe-area-inset-right,0px));
 --available-h:calc(100dvh - var(--safe-top) - var(--safe-bottom));
}
body.aneira-luxe-diary[data-diary-view="choice"]:has(#diary-choice:not([hidden])) #diary-spread{
 filter:none!important;transform:none!important;perspective:none!important;contain:none!important;
}
body.aneira-luxe-diary #diary-cover-stage{--art-image:url('/dashboard/aneira-diary-assets/approved-cover.jpg')}
body.aneira-luxe-diary #diary-choice{--art-image:url('/dashboard/aneira-diary-assets/approved-open-book.jpg')}
/* Use the same image for the bleed only where a landscape/wide viewport
   cannot be covered by the portrait plate itself. */
body.aneira-luxe-diary #diary-cover-stage:not([hidden])::before,
body.aneira-luxe-diary[data-diary-view="choice"] #diary-choice:not([hidden])::before{
 content:"";position:absolute;inset:-32px;z-index:-1;pointer-events:none;
 background:var(--art-image) center/cover no-repeat;filter:blur(32px) brightness(.52);
}
body.aneira-luxe-diary #diary-cover-stage:not([hidden]) #diary-cover,
body.aneira-luxe-diary[data-diary-view="choice"] .diary-open-plate{
 position:relative;display:block!important;isolation:isolate;container-type:inline-size;
 width:var(--plate-w)!important;height:100%!important;max-width:none!important;min-height:0!important;max-height:none!important;
 aspect-ratio:auto!important;padding:0!important;margin:0!important;border:0!important;border-radius:0!important;
 appearance:none;background:none!important;box-shadow:none!important;filter:none;--u:calc(var(--plate-w) / 709);
}
body.aneira-luxe-diary #diary-cover-stage:not([hidden]) #diary-cover{
 --plate-w:min(calc(100vw - 2 * var(--safe-side)),calc(var(--available-h) * 709 / 1260));
 --cover-rest:calc(var(--available-h) - 1236 * var(--u));
}
body.aneira-luxe-diary[data-diary-view="choice"] .diary-open-plate{
 --plate-w:min(calc(100vw - 2 * var(--safe-side)),calc(var(--available-h) * 709 / 1128));
}
@media (orientation:landscape), (min-width:700px){
 body.aneira-luxe-diary #diary-cover-stage:not([hidden]) #diary-cover,
 body.aneira-luxe-diary[data-diary-view="choice"] .diary-open-plate{
  --plate-w:min(calc(100vw - 2 * var(--safe-side)),calc(var(--available-h) * 709 / 1536));
 }
}
body.aneira-luxe-diary :is(.diary-approved-cover-art,.diary-approved-open-art){
 position:absolute;inset:0;display:grid;pointer-events:none;
}
body.aneira-luxe-diary :is(.diary-approved-cover-art,.diary-approved-open-art)>span{
 position:relative;display:block;min-width:0;min-height:0;
}
body.aneira-luxe-diary :is(.diary-approved-cover-art,.diary-approved-open-art) svg{
 position:absolute;inset:0;display:block;width:100%;height:100%;overflow:hidden;
}
/* On compact portrait screens extend only the outer six source pixels
   into any shortfall; the illustration and its hit regions never stretch. */
body.aneira-luxe-diary .diary-art-strip:is(.diary-art-edge-left,.diary-art-edge-right){display:none}
@media (orientation:portrait) and (max-width:699px){
 body.aneira-luxe-diary :is(.diary-approved-cover-art,.diary-approved-open-art) .diary-art-strip:is(.diary-art-edge-left,.diary-art-edge-right){
  display:block;width:max(0px,calc((100vw - var(--plate-w)) / 2));transform:scaleX(-1);
 }
 body.aneira-luxe-diary :is(.diary-approved-cover-art,.diary-approved-open-art) .diary-art-edge-left{left:auto;right:100%}
 body.aneira-luxe-diary :is(.diary-approved-cover-art,.diary-approved-open-art) .diary-art-edge-right{left:100%;right:auto}
}
/* Keep cover, top lotus, and bottom ornament at their original scale.
   Only the background strips between them and the edge padding flex. */
body.aneira-luxe-diary .diary-approved-cover-art{
 grid-template-rows:
  calc(var(--safe-top) + var(--cover-rest) * 26 / 300)
  calc(174 * var(--u)) minmax(0,30fr) calc(910 * var(--u)) minmax(0,112fr)
  calc(152 * var(--u)) calc(var(--safe-bottom) + var(--cover-rest) * 132 / 300);
}
body.aneira-luxe-diary .diary-cover-name-field{
 position:absolute;inset:calc(var(--safe-top) + var(--cover-rest) * 56 / 300 + 474.688 * var(--u)) 21.1% auto 31.4%;
 height:calc(64.512 * var(--u));
 display:grid;place-items:center;isolation:isolate;pointer-events:none;
}
body.aneira-luxe-diary .diary-cover-name-field::before{
 content:"";position:absolute;inset:0;z-index:-1;
 background:#5c103a url('/dashboard/aneira-diary-assets/approved-cover.jpg') 59.8% 32.2% / 210.526% 2380.952% no-repeat;
 -webkit-mask-image:linear-gradient(transparent,#000 16% 84%,transparent);
 mask-image:linear-gradient(transparent,#000 16% 84%,transparent);
}
body.aneira-luxe-diary #diary-cover:not([data-original-name]) .diary-cover-name{
 position:static;width:100%;height:100%;inset:auto;
 font:500 min(6.55cqw,calc(85cqw / var(--diary-name-chars,2)))/1.08 Georgia,serif;
 letter-spacing:0;color:#fff0c7;text-shadow:0 1px 8px #d68558;
}
body.aneira-luxe-diary #diary-cover[data-original-name] .diary-cover-name-field{display:none}

/* Keep the entire illustrated spread/controls together as one proportional
   region. The purple background above and below it absorbs viewport changes. */
body.aneira-luxe-diary[data-diary-view="choice"] .diary-open-plate{
 --open-extra:calc(var(--available-h) - 1064 * var(--u));
 --open-top:calc(var(--safe-top) + var(--open-extra) * 192 / 472);
}
body.aneira-luxe-diary .diary-approved-open-art{
 grid-template-rows:var(--open-top) calc(1064 * var(--u)) minmax(0,1fr);
}
body.aneira-luxe-diary .diary-open-controls{
 position:absolute;inset:calc(var(--open-top) - 192 * var(--u)) 0 auto;height:calc(1536 * var(--u));
 pointer-events:none;
}
body.aneira-luxe-diary .diary-open-controls .diary-open-hit{pointer-events:auto}
body.aneira-luxe-diary[data-diary-view="choice"] .diary-open-hit{
 position:absolute;display:block;z-index:1;box-sizing:border-box;
 margin:0!important;padding:0!important;border:0!important;outline-offset:-3px;
 appearance:none;background:transparent!important;box-shadow:none!important;
 border-radius:14px;cursor:pointer;touch-action:manipulation;
 transform:none!important;opacity:1!important;
}
body.aneira-luxe-diary[data-diary-view="choice"] .diary-open-hit:focus-visible{
 outline:3px solid #ffecad!important;outline-offset:-3px;
}
body.aneira-luxe-diary[data-diary-view="choice"] :is(.diary-open-home,.diary-open-account){
 top:24.2%;min-height:44px;height:3.1%;width:21%;transform:translateY(-50%)!important;
}
body.aneira-luxe-diary[data-diary-view="choice"] .diary-open-home{left:12%}
body.aneira-luxe-diary[data-diary-view="choice"] .diary-open-account{left:67%}
body.aneira-luxe-diary[data-diary-view="choice"] :is(.diary-open-read,.diary-open-write){top:33.05%;height:26%;width:43%}
body.aneira-luxe-diary[data-diary-view="choice"] .diary-open-read{left:6.5%}
body.aneira-luxe-diary[data-diary-view="choice"] .diary-open-write{left:50.5%}

'''


def install_luxury_reflection_diary(root: Path) -> None:
    root=Path(root)
    dashboard=root/'dashboard'
    html=dashboard/'toolbox_reflections.html'
    js=dashboard/'toolbox.js'
    css=dashboard/'toolbox.css'
    backend=dashboard/'toolbox.py'
    assert all(p.is_file() for p in (html,js,css,backend))
    original={p:p.read_text(encoding='utf-8') for p in (html,js,css,backend)}
    if MARKER in original[html]:
        assert MARKER in original[js] and MARKER in original[css] and MARKER in original[backend]
        return
    if any(MARKER in original[p] for p in (js,css,backend)):
        raise RuntimeError('ANEIRA luxury diary partial installation refused')
    assert 'ANEIRA_DAILY_REFLECTION_DIARY_V1' in original[html]
    start='/* ANEIRA_DAILY_REFLECTION_DIARY_V1 */'
    end="if(mode==='routines'){"
    assert original[js].count(start)==1 and original[js].count(end)==1
    a=original[js].index(start)
    b=original[js].index(end,a)
    js_new=original[js][:a]+JS+'\n'+original[js][b:]
    backend_new=original[backend]
    metadata_anchor='    response_text: str = Field(max_length=8000)\n'
    assert backend_new.count(metadata_anchor)==1
    metadata_fields=(
        '    # '+MARKER+' — metadata on the canonical encrypted reflection box\n'
        '    entry_id: str = Field(default="",max_length=80)\n'
        '    entry_title: str = Field(default="",max_length=120)\n'
        '    stationery: str = Field(default="champagne_gold",pattern=r"^(champagne_gold|rose_champagne|plum_luxe|emerald_gold|sapphire_royale|sunset_glow)$")\n'
        '    handwriting: str = Field(default="Caveat",pattern=r"^(Caveat|Dancing Script|Allura|Great Vibes|Parisienne|Marck Script)$")\n'
    )
    backend_new=backend_new.replace(metadata_anchor,metadata_anchor+metadata_fields,1)
    # Reflections can extend over as many physical pages as necessary.
    # Preserve the canonical date-keyed save API, removing only its previous
    # artificial 8000-character limit (not the original writing/questions).
    limit_anchor="    if any(len(x)>8000 for x in p.answers):raise HTTPException(422,'Answer exceeds 8000 characters')\n"
    assert backend_new.count(limit_anchor)==1, 'Unexpected canonical reflection length guard'
    backend_new=backend_new.replace(limit_anchor,'',1)
    backend_new=backend_new.replace(metadata_anchor,'    response_text: str\n',1)
    route_anchor="@router.get('/dashboard/toolbox.css')\n"
    assert backend_new.count(route_anchor)==1
    routes=(
        "# "+MARKER+" — authenticated owner name and existing assets only\n"
        "@router.get('/api/private-dashboard/diary-member-name')\n"
        "def aneira_diary_member_name(req:Request):\n"
        "    uid=user_id(req)\n"
        "    with storage.connect() as db:\n"
        "        row=db.execute('SELECT * FROM users WHERE id=?',(uid,)).fetchone()\n"
        "    if row is None:raise HTTPException(404,'Member not found')\n"
        "    values=dict(row)\n"
        "    actual=''\n"
        "    preference=storage.load(uid,'aneira_account_profile','first_name') or {}\n"
        "    return {'name':str(preference.get('first_name') or '').strip()}\n\n"
        "class AneiraDiaryNamePayload(BaseModel):\n"
        "    name: str = Field(min_length=1,max_length=70)\n\n"
        "@router.post('/api/private-dashboard/diary-member-name')\n"
        "def aneira_diary_member_name_save(p:AneiraDiaryNamePayload,req:Request):\n"
        "    uid=user_id(req);protect(req)\n"
        "    name=p.name.strip()\n"
        "    if not name or len(name)>70:raise HTTPException(422,'Invalid journal name')\n"
        "    storage.save(uid,'aneira_account_profile','first_name',{'first_name':name})\n"
        "    return {'name':name}\n\n"
        "@router.get('/dashboard/aneira-diary-fonts/{font_name}')\n"
        "def aneira_diary_font(font_name:str,req:Request):\n"
        "    user_id(req)\n"
        "    allowed={'caveat-regular.woff2','dancing-script-regular.woff2','allura-regular.woff2','great-vibes-regular.woff2','parisienne-regular.woff2','marck-script-regular.woff2'}\n"
        "    if font_name not in allowed:raise HTTPException(404,'Font not found')\n"
        "    from aneira_reflection_luxe import __file__ as diary_source\n"
        "    return FileResponse(Path(diary_source).resolve().parent/'static'/'fonts'/'diary'/font_name,media_type='font/woff2')\n"
        "@router.get('/dashboard/aneira-diary-paper/{paper_name}')\n"
        "def aneira_diary_paper(paper_name:str,req:Request):\n"
        "    user_id(req)\n"
        "    allowed={'champagne_gold.svg','rose_champagne.svg','plum_luxe.svg','emerald_gold.svg','sapphire_royale.svg','sunset_glow.svg','aneira_reference_champagne_gold.webp','aneira_reference_rose_champagne.webp','aneira_reference_plum_luxe.webp','aneira_reference_emerald_gold.webp','aneira_reference_sapphire_royale.webp','aneira_reference_sunset_glow.webp'}\n"
        "    if paper_name not in allowed:raise HTTPException(404,'Paper not found')\n"
        "    from pathlib import Path as _AneiraPaperPath\n"
        "    from aneira_reflection_luxe import __file__ as _aneira_paper_module\n"
        "    return FileResponse(_AneiraPaperPath(_aneira_paper_module).resolve().parent/'static'/'diary'/'papers'/paper_name,media_type=('image/webp' if paper_name.endswith('.webp') else 'image/svg+xml'),headers={'Cache-Control':'private, no-cache, must-revalidate'})\n"
        "\n"
        "\n"
        "@router.get('/dashboard/aneira-diary-assets/{asset_name}')\n"
        "def aneira_diary_asset(asset_name:str,req:Request):\n"
        "    user_id(req)\n"
        "    if asset_name in {'approved-cover.jpg','approved-open-book.jpg'}:return FileResponse(HERE/'aneira_luxe_assets'/asset_name,media_type='image/jpeg',headers={'Cache-Control':'private, max-age=86400'})\n"
        "    allowed={'cover.webp','index.webp','champagne_gold.webp','champagne_gold_thumb.webp','rose_champagne_thumb.webp','plum_luxe_thumb.webp','emerald_gold_thumb.webp','sapphire_royale_thumb.webp','sunset_glow_thumb.webp'}\n"
        "    if asset_name not in allowed:raise HTTPException(404,'Asset not found')\n"
        "    return FileResponse(HERE/'aneira_luxe_assets'/asset_name,media_type='image/webp',headers={'Cache-Control':'public, max-age=86400'})\n\n"
    )
    backend_new=backend_new.replace(route_anchor,routes+route_anchor,1)
    css_new=original[css]+'\n'+CSS
    # Validate all conditions before touching a single extracted file.
    assert 'reflection_questions.json' in original[backend]
    assert "storage.save(user,'dashboard_daily_reflection',p.local_date,data)" in backend_new
    assert all(x in HTML for x in ('id="ref-history"','id="ref-form"','id="page-options"','id="diary-spread"'))
    assert JS.count("if(mode==='reflections'){")==1
    assert len(ASSET_NAMES)==9
    encoded_path=Path(__file__).resolve().with_name('aneira_luxe_assets_b64.txt')
    assert encoded_path.is_file(), 'Locked reference artwork payload missing'
    packed=base64.b64decode(encoded_path.read_text(encoding='ascii'),validate=True)
    assert hashlib.sha256(packed).hexdigest()=='37a812f170e97cedec67d6091df78f8ed3113a331df2682cbce09742210e0535', 'Approved image archive integrity failure'
    with zipfile.ZipFile(io.BytesIO(packed)) as archive:
        assert set(archive.namelist())==set(ASSET_NAMES), 'Unexpected or missing approved reference assets'
        assets={name:archive.read(name) for name in ASSET_NAMES}
    approved_art={
        'approved-cover.jpg':'a491377029d24cd008f203bbcafc27e1c145fdeb5b3d5146135c8dba67166c9b',
        'approved-open-book.jpg':'8ccc3b17cf87569404ee604195d76b175a90efcf640a89b6afb9ab09e034e4ca',
    }
    for name,digest in approved_art.items():
        data=(Path(__file__).resolve().parent/'static'/'diary'/name).read_bytes()
        assert hashlib.sha256(data).hexdigest()==digest, 'Approved diary art integrity failure: '+name
        assets[name]=data
    target=dashboard/'aneira_luxe_assets'
    target.mkdir(exist_ok=True)
    for name,data in assets.items():
        (target/name).write_bytes(data)
    for path,value in ((html,HTML),(js,js_new),(css,css_new),(backend,backend_new)):
        path.write_text(value,encoding='utf-8')
    assert all(MARKER in p.read_text(encoding='utf-8') for p in (html,js,css,backend))