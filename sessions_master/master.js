"use strict";
(() => {
  const by = id => document.getElementById(id);
  const modeList = by("mode-list");
  if (!modeList || !by("aneira-session-masters")) return;
  const body = document.body;
  body.dataset.sessionsMaster = "hub";
  const styleButtons = [...modeList.querySelectorAll("[data-mode]")];
  const copy = {
    freestyle:["Freestyle Journaling","Conversational & Interactive","A back-and-forth journaling conversation that follows your lead."],
    guided:["Guided Journaling","Prompted Journaling","Thoughtful prompts focused on specific topics."],
    gratitude:["Gratitude Journaling","Prompted Journaling","A meaningful gratitude prompt, selected for you."]
  };
  // The original hero and gold sweep are decorative sections, not a fixed poster.
  const artUrl="/interactive-journaling/design/hub.jpg";
  const hero=document.createElement("div");
  hero.className="sm-hub-hero";
  const art=document.createElement("img");
  art.src=artUrl; art.alt=""; art.width=864; art.height=1536;
  const headline=document.createElement("h1");
  headline.className="sr"; headline.textContent="Sessions Hub · Interactive Journaling";
  art.addEventListener("error",()=>{art.hidden=true;headline.classList.remove("sr")});
  hero.append(headline,art);
  const intro=document.createElement("h2");
  intro.className="sm-hub-intro"; intro.textContent="Choose your journaling style";
  const cards=document.createElement("div");
  cards.className="sm-hub-cards";
  for (const mode of Object.keys(copy)) {
    const button=styleButtons.find(b=>b.dataset.mode===mode);
    const [name,kind,description]=copy[mode];
    const title=document.createElement("strong");
    title.className="sm-hub-name"; title.textContent=name;
    const tag=document.createElement("span");
    tag.className="sm-hub-kind"; tag.textContent=kind;
    const detail=document.createElement("span");
    detail.className="sm-hub-description"; detail.textContent=description;
    button.replaceChildren(title,tag,detail);
    cards.append(button);
  }
  const finish=document.createElement("div");
  finish.className="sm-hub-finish";finish.setAttribute("aria-hidden","true");
  modeList.append(hero,intro,cards,finish);
  by("session").prepend(by("aneira-session-masters").content.cloneNode(true));
  const free=by("master-free"), prompted=by("master-prompted");
  const buttons=[...prompted.querySelectorAll("[data-sm-action]")];
  const topic=by("topic"), match=by("match"), entry=by("master-entry");
  const options=by("master-prompt-select"), question=by("master-question");
  const settings=document.querySelector(".freestyle-tools-disclosure");
  const thread=by("thread"), replyForm=by("reply-form");
  by("master-free-paper").append(thread,replyForm);
  by("master-free-options").append(settings,by("freestyle-resume"));
  by("master-free-finish").append(by("takeaway-wrap"));
  by("master-topic-slot").append(topic);
  topic.setAttribute("aria-label","Choose a Topic");
  by("master-match-slot").append(match);
  match.setAttribute("aria-label","Consider my latest Daily Check-In");
  topic.removeAttribute("aria-describedby");
  let setDVJournalPane = () => {};
  if (new URLSearchParams(location.search).get("via") === "dv-hub") {
    body.dataset.dvJournal = "";
    const bar = document.createElement("nav");
    bar.className = "dv-journal-panes";
    bar.setAttribute("aria-label","Guided Journaling sections");
    const setup = document.createElement("button"), write = document.createElement("button");
    const exit = document.createElement("a");
    setup.type=write.type="button";
    setup.textContent="Questions"; write.textContent="Write";
    exit.textContent="Quick Exit"; exit.href="https://www.google.com/"; exit.rel="noreferrer";
    exit.title="Leave this website. This does not clear browser history.";
    bar.append(setup,write,exit);
    prompted.querySelector(".sm-guided-top").after(bar);
    setDVJournalPane=(pane)=>{
      prompted.dataset.dvJournalPane=pane;
      setup.setAttribute("aria-pressed",String(pane==="questions"));
      write.setAttribute("aria-pressed",String(pane==="write"));
    };
    setup.addEventListener("click",()=>setDVJournalPane("questions"));
    write.addEventListener("click",()=>setDVJournalPane("write"));
    const top=prompted.querySelector(".sm-guided-top");
    const fields=document.createElement("section");
    fields.className="dv-journal-fields";
    fields.setAttribute("aria-label","Choose a topic and prompt");
    const label=(text,to)=>{
      const node=document.createElement("label");node.textContent=text;node.htmlFor=to;return node;
    };
    by("master-topic-slot").prepend(label("Choose a Topic","topic"));
    const promptWrap=document.createElement("div");
    promptWrap.append(label("Choose a Prompt","master-prompt-select"),options);
    fields.append(by("master-topic-slot"),promptWrap,by("master-match-slot"),top.querySelector(".sm-different"));
    top.append(fields);
    setDVJournalPane("questions");
  }
  const historyClose=by("sm-history-close");
  historyClose?.addEventListener("click",()=>{
    by("history-panel").hidden=true;
    const nativeToggle=by("history-toggle");
    nativeToggle.setAttribute("aria-expanded","false");
    const back=body.dataset.sessionsMaster==="hub" ? nativeToggle :
      document.querySelector("#master-free [data-sm-action='history']");
    (back || document.querySelector("nav.aneira-return-nav a"))?.focus();
  });
  const notice=by("notice");
  let activeMode = "hub", shownId=null, shownPrompt="";
  function syncPrompt(s, prefer="") {
    const guided=s.mode==="guided" && Array.isArray(s.guided_prompt_choices);
    const turns=(s.turns||[]).filter(t=>t.role==="assistant"&&t.text);
    const openers=turns.filter(t=>t.angle==="opening").map(t=>t.text);
    const original=s.mode==="gratitude"&&s.initial_prompt?[s.initial_prompt]
      : (openers.length?openers:[turns[0]?.text].filter(Boolean));
    const choices=[...new Set(guided?s.guided_prompt_choices:original)];
    const selected=s.journal_entry?.prompt || (prefer&&choices.includes(prefer)?prefer:null)
      || (guided?(s.guided_next_prompt||choices[0]):choices.at(-1)) || "";
    const start=document.createElement("option"); start.value="";start.textContent="Select a prompt";
    const items=choices.map(q=>{const o=document.createElement("option");o.value=q;o.textContent=q;return o});
    options.replaceChildren(start,...items);
    options.value=selected;
    shownPrompt=selected;
    question.textContent=selected;
    question.classList.toggle("is-empty",!selected);
  }
  function renderMaster(s) {
    activeMode=modeOf(s);body.dataset.sessionsMaster=activeMode;
    by("setup").hidden=true;by("session").hidden=false;
    free.hidden=activeMode!=="freestyle";prompted.hidden=activeMode==="freestyle";
    if (activeMode==="freestyle") {
      const form=by("reply-form");
      form.hidden=!!s.completed;
      by("reply").placeholder="Write whatever is on your mind...";
      free.classList.toggle("has-turns",(s.turns||[]).length>0);
      return;
    }
    const fresh=shownId!==s.id;
    if (fresh) {
      shownId=s.id;
      entry.value=s.journal_entry?.response||"";
    }
    if (activeMode==="guided") {
      topic.value=s.topic;
      if(typeof s.guided_context_opt_in==="boolean")match.checked=s.guided_context_opt_in;
    }
    syncPrompt(s);
    if(activeMode==="guided"&&s.guided_prompt_unavailable&&!s.completed)
      notice.textContent="More questions are temporarily unavailable. Try Different Question again.";
    entry.readOnly=!!s.completed;
    topic.disabled=!!s.completed;
    match.disabled=!!s.completed;
    options.disabled=!!s.completed||!shownPrompt;
    const old=by("master-old-entry");
    if (s.completed&&!s.journal_entry) {
      const turns=s.turns || [];
      // Preserve readable historical transcripts instead of collapsing old entries.
      const parts=turns.map(t=>{const p=document.createElement("p");p.textContent=t.text;return p});
      if(s.takeaway){const p=document.createElement("p");p.textContent=s.takeaway;parts.push(p)}
      old.replaceChildren(...parts);old.hidden=false;entry.hidden=true;
    } else {old.hidden=true;entry.hidden=false}
    buttons.filter(b=>["different","choose","prompt-save"].includes(b.dataset.smAction)).forEach(b=>b.disabled=!!s.completed);
  }
  function freshGuided() {
    setDVJournalPane("questions");
    current=null;
    activeMode="guided";body.dataset.sessionsMaster="guided";
    by("setup").hidden=true;by("session").hidden=false;
    free.hidden=true;prompted.hidden=false;
    shownId=null;shownPrompt="";
    topic.disabled=false;match.disabled=false;match.checked=false;
    if(![...topic.options].some(o=>o.value==="")){const placeholder=new Option("Choose a topic","");placeholder.disabled=true;topic.prepend(placeholder)}
    topic.value="";
    entry.hidden=false;entry.readOnly=false;entry.value="";
    by("master-old-entry").hidden=true;
    options.replaceChildren(new Option("Select a prompt",""));options.disabled=true;
    buttons.filter(b=>["different","choose","prompt-save"].includes(b.dataset.smAction)).forEach(b=>b.disabled=true);
    question.textContent="";question.classList.add("is-empty");
  }
  async function withGuidedLoading(action) {
    question.setAttribute("aria-busy","true");
    question.classList.remove("is-empty");
    question.textContent="Loading questions…";
    try{return await action()}
    finally{
      question.removeAttribute("aria-busy");
      if(question.textContent==="Loading questions…"){
        question.textContent=shownPrompt;
        question.classList.toggle("is-empty",!shownPrompt);
      }
    }
  }
  async function startPrompt(mode) {
    const payload={mode,prompted:true,checkin_match:mode==="guided"&&match.checked};
    if(mode==="guided"){if(!topic.value)return;payload.topic=topic.value}
    const open=async()=>render(await api("/api/interactive-journaling/sessions",{method:"POST",body:JSON.stringify(payload)}));
    if(mode==="guided")await withGuidedLoading(open);
    else await open();
  }
  async function refreshPrompt(resetChoices=false) {
    if(!current||current.completed)return;
    if(activeMode==="guided"&&!resetChoices&&Array.isArray(current.guided_prompt_choices)){
      const choices=current.guided_prompt_choices;
      const idx=choices.indexOf(shownPrompt);
      if(idx>=0&&idx<choices.length-1){
        shownPrompt=choices[idx+1];
        options.value=shownPrompt;question.textContent=shownPrompt;
        return;
      }
    }
    const path="/api/interactive-journaling/sessions/"+encodeURIComponent(current.id);
    const fetch=async()=>render(await api(path+(activeMode==="guided"?"/new-prompt":"/choose-prompt"),{
      method:"POST",body:JSON.stringify({prompted:true,checkin_match:activeMode==="guided"&&match.checked,reset_choices:resetChoices})
    }));
    if(activeMode==="guided")await withGuidedLoading(fetch);
    else await fetch();
  }
  async function savePrompt() {
    if(!current||current.completed||!shownPrompt)return;
    if(!entry.value.trim()){entry.focus();return}
    const url="/api/interactive-journaling/sessions/"+encodeURIComponent(current.id)+"/complete";
    render(await api(url,{method:"POST",body:JSON.stringify({journal_text:entry.value,selected_prompt:shownPrompt})}));
    await history();
  }
  topic.addEventListener("change",()=>{
    if(busy)return;
    if(entry.value.trim()&&!entry.readOnly&&current&&current.topic!==topic.value&&!confirm("Start a new topic and discard this unsaved draft?")){
      topic.value=current.topic;return;
    }
    run(()=>startPrompt("guided"));
  });
  options.addEventListener("change",()=>{if(options.value){shownPrompt=options.value;question.textContent=shownPrompt}});
  match.addEventListener("change",()=>{if(activeMode==="guided"&&current&&!current.completed)run(()=>refreshPrompt(true))});
  document.addEventListener("aneira:journal-render",e=>renderMaster(e.detail));
  document.addEventListener("aneira:journal-hub",()=>{
    activeMode="hub";body.dataset.sessionsMaster="hub";shownId=null;shownPrompt="";entry.value="";
    prompted.hidden=true;free.hidden=true;
  });
  modeList.addEventListener("click",e=>{
    const control=e.target.closest("[data-mode]");
    if(!control || control.dataset.mode==="freestyle" || busy)return;
    e.stopPropagation();
    if(control.dataset.mode==="guided")freshGuided();
    else run(()=>startPrompt("gratitude"));
  },true);
  function canLeavePromptDraft() {
    return activeMode==="hub" || activeMode==="freestyle" || !entry.value.trim() ||
      entry.readOnly || confirm("Leave this unsaved draft?");
  }
  // The shared return links must keep the same draft protection as the
  // original Sessions Hub button. Quick Exit is not part of this landmark.
  document.querySelector("body > nav.aneira-return-nav")?.addEventListener("click",e=>{
    const link=e.target.closest("a[href]");
    if(!link || e.defaultPrevented || e.button!==0 || e.metaKey || e.ctrlKey ||
      e.shiftKey || e.altKey || (link.target && link.target!=="_self"))return;
    if(!canLeavePromptDraft())e.preventDefault();
  });
  by("session").addEventListener("click",e=>{
    const button=e.target.closest("[data-sm-action]");if(!button||busy)return;
    const action=button.dataset.smAction;
    if((action==="hub"||action==="prompt-new")&&!canLeavePromptDraft())return;
    if(action==="hub"){showModeChoices();return}
    if(action==="history"){showHistoryPanel();return}
    if(action==="settings"){settings.open=!settings.open;button.setAttribute("aria-expanded",String(settings.open));return}
    if(action==="portrait"){by("portrait-open").click();return}
    if(action==="free-new"){by("freestyle-new").click();return}
    if(action==="free-save"){by("complete").click();return}
    if(action==="prompt-new"){if(activeMode==="guided")freshGuided();else run(()=>startPrompt("gratitude"));return}
    if(action==="different"||action==="choose"){run(()=>refreshPrompt());return}
    if(action==="prompt-save"){run(savePrompt)}
  });
  // Direct tool-directory links activate the existing native mode control.
  // This does not change journal logic, prompts, data, or provider behavior.
  const requestedMode=new URLSearchParams(location.search).get("mode");
  if(["freestyle","guided","gratitude"].includes(requestedMode)){
    window.addEventListener("load",()=>{const button=styleButtons.find(b=>b.dataset.mode===requestedMode);if(button&&activeMode==="hub")button.click();},{once:true});
  }
  // Native composer, settings, and saved history remain mounted for Freestyle.
  // Prompted sessions must never send their writing through the chat composer.
  replyForm.addEventListener("submit",e=>{if(activeMode!=="freestyle"){e.preventDefault();e.stopImmediatePropagation()}},true);
})();
