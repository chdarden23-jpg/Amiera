/* Presentation adapter for RCDI and IPSD. It never sets response values,
   invokes scoring, clones controls or changes where Quick Exit leads. */
(() => {
  'use strict';
  const rc = document.documentElement.dataset.aneiraLayout === 'rcdi-index';
  const root = document.getElementById(rc ? 'main' : 'app');
  if (!root) return;
  const mq = matchMedia('(max-width:650px) and (orientation:portrait)');
  const usable = () => mq.matches && (window.visualViewport?.scale ?? 1) <= 1.05;
  const fits = () => {
    // With the universal frame, the usable workspace ends at its footer,
    // not the bottom of the physical/document viewport. Existing pages
    // and controls retain their own original pagination behavior.
    const body=document.body;
    if(document.documentElement.dataset.anReady==="1"){
      return body.scrollHeight<=body.clientHeight+1 && body.scrollWidth<=body.clientWidth+1;
    }
    return document.documentElement.scrollHeight<=window.innerHeight;
  };
  function make(tag, text, cls) {
    const e = document.createElement(tag);
    if (text) e.textContent = text;
    if (cls) e.className = cls;
    if (tag === 'button') e.type = 'button';
    return e;
  }
  let intro = null, key = null, choicePage = 0, focusChoice = null;
  root.addEventListener('change', event => {
    if (event.target.matches('.choice-list input[type=radio], .options input[type=radio]')
        && document.activeElement === event.target) focusChoice = event.target.value;
  }, true);

  function visibility(node, show) {
    node.hidden = !show;
    node.classList.toggle('dp-hidden', !show);
  }
  function restore(node) {
    if (node?.classList.contains('dp-hidden')) visibility(node,true);
  }

  function buildGuide(anchor) {
    const lead = root.querySelector(':scope > .intro');
    const inner = anchor.querySelector(':scope > div');
    const aside = anchor.querySelector(':scope > aside');
    const last = anchor.nextElementSibling;
    if (!lead || !inner || !aside || !last) return null;
    const children = [...inner.children];
    const action = children.find(n=>n.classList.contains('actions'));
    const toolbar = rc ? root.querySelector(':scope > .toolbar') : null;
    if (!action || rc && !toolbar) return null;
    // Safety instructions on IPSD stay on its overview, before Begin.
    const safety = rc ? [] : children.filter(x=>x.matches('p'));
    const definitions = {
      overview: [action, ...safety],
      guide: children.filter(e=>e!==action && !safety.includes(e)),
      context: [...aside.children],
      summary: [...last.children].flatMap(e =>
        e.matches('.grid,.grid-two') ? [...e.children] : [e])
    };
    const groups = [
      {title: rc ? 'Instructions' : 'Optional scoring consent', items: definitions.guide},
      {title: rc ? 'At a glance' : 'About this safety assessment', items: definitions.context},
      {title: rc ? 'Scoring and dimensions' : 'What it covers', items: definitions.summary}
    ];
    let section = 0, page = 0;
    const nav = make('nav','', 'dp-guide-nav');
    nav.setAttribute('aria-label','Assessment information');
    anchor.before(nav);
    const title = make('p','', 'dp-guide-title');
    title.tabIndex=-1;
    const previous = make('button','Previous page','dp-button');
    const next = make('button','Next page','dp-button');
    const back = make('button','Back to overview','dp-button');
    let pages = [], status;
    const rootParts = [lead,anchor,inner,aside,last,...groups.flatMap(g=>g.items),...definitions.overview];
    function overview() {
      section=0; page=0;
      visibility(lead,true); visibility(anchor,true); visibility(inner,true);
      visibility(aside,false); visibility(last,false);
      definitions.guide.forEach(n=>visibility(n,false));
      definitions.overview.forEach(n=>visibility(n,true));
      nav.replaceChildren();
      nav.classList.remove("dp-single-page");
      groups.forEach((group,index)=>{
        const button = make('button',group.title,'dp-button');
        button.onclick=()=>{section=index+1;page=0;draw();title.focus({preventScroll:true});};
        nav.appendChild(button);
      });
      if (!rc) root.dataset.dpView='safety-intro';
      else root.dataset.dpView='rc-intro';
    }
    function draw() {
      if (!section) return overview();
      const group=groups[section-1];
      if (!group.items.length) return overview();
      root.dataset.dpView='guide';
      // Reserve the final paging buttons during measurement.
      nav.replaceChildren(title,back,previous,next);
      title.textContent=group.title+' · 00 of 00';
      visibility(lead,false); visibility(anchor,section!==3);
      visibility(inner,section===1); visibility(aside,section===2); visibility(last,section===3);
      for (const n of [...definitions.overview,...groups.flatMap(g=>g.items)]) visibility(n,false);
      pages=[]; let groupPage=[];
      for (const n of group.items) {
        visibility(n,true);
        if (groupPage.length && !fits()) {
          pages.push(groupPage); groupPage.forEach(e=>visibility(e,false)); groupPage=[];
        }
        groupPage.push(n);
      }
      if (groupPage.length)pages.push(groupPage);
      page=Math.min(page,pages.length-1);
      show();
    }
    function show() {
      groups[section-1].items.forEach(n=>visibility(n,pages[page].includes(n)));
      title.textContent=groups[section-1].title+' · '+(page+1)+' of '+pages.length;
      previous.disabled=page===0;next.disabled=page===pages.length-1;
      previous.hidden=next.hidden=pages.length===1;
      nav.classList.toggle('dp-single-page',pages.length===1);
      (document.documentElement.hasAttribute("data-owner-four-originals") ? document.body : window).scrollTo({top:0,behavior:'instant'});
    }
    back.onclick=()=>{overview();nav.querySelector('button')?.focus({preventScroll:true});(document.documentElement.hasAttribute("data-owner-four-originals") ? document.body : window).scrollTo({top:0,behavior:'instant'});};
    previous.onclick=()=>{page--;show();if(previous.disabled)next.focus({preventScroll:true});};
    next.onclick=()=>{page++;show();if(next.disabled)previous.focus({preventScroll:true});};
    overview();
    return {anchor, draw, undo() {rootParts.forEach(restore);nav.remove();delete root.dataset.dpView;}};
  }

  let safetyTools=null, safetyCard=null;
  function clearSafetyTools(){
    safetyTools?.remove();safetyTools=null;safetyCard=null;
  }
  function questionTools(card) {
    if(!rc&&safetyCard===card&&safetyTools) return;
    let button=root.querySelector('.dp-question-tools');
    if(button) return;
    button=make('button','Assessment tools','dp-button dp-question-tools');
    button.setAttribute('aria-expanded','false');
    root.dataset.dpTools='closed';
    if(rc) root.querySelector(':scope > .toolbar')?.appendChild(button);
    else {
      clearSafetyTools();
      const nav=document.getElementById('quick-exit')?.parentElement;
      if(nav) nav.appendChild(button);else card.before(button);
      safetyTools=button;safetyCard=card;
    }
    button.onclick=()=>{
      const open=root.dataset.dpTools!=='open';
      root.dataset.dpTools=open?'open':'closed';
      button.textContent=open?'Back to question':'Assessment tools';
      button.setAttribute('aria-expanded',String(open));
      if(!open)queue();
      (document.documentElement.hasAttribute("data-owner-four-originals") ? document.body : window).scrollTo({top:0,behavior:'instant'});
    };
  }

  function question(card) {
    root.dataset.dpView=rc?'rc-question':'safety-question';
    questionTools(card);
    // A width/font change can be measured next time the question is visible.
    if(root.dataset.dpTools==='open') return;
    const label=card.querySelector(rc?'.stephead > span':'.status > span')?.textContent;
    if (label!==key) {key=label;choicePage=0;focusChoice=null;}
    const options=card.querySelector(rc?'.choice-list':'.options');
    if (!options) return;
    const rows=[...options.children].filter(x=>x.matches('label'));
    const old=card.querySelector('.dp-choice-nav');
    const restoreButton=old?.contains(document.activeElement) ? document.activeElement.dataset.pg : null;
    old?.remove(); rows.forEach(restore);
    if (fits()) {refocus();return;}
    const controls=make('nav','', 'dp-choice-nav');
    controls.setAttribute('aria-label','Answer choice pages');
    const status=make('span','Choices 00–00 of 00 · Selected: Unknown / Prefer not to answer','dp-choice-status');
    status.setAttribute('aria-live','polite');
    const prev=make('button','Previous choices','dp-button');
    const next=make('button','More choices','dp-button');
    prev.dataset.pg='prev';next.dataset.pg='next';
    controls.append(status,prev,next);options.after(controls);
    rows.forEach(x=>visibility(x,false));
    const parts=[];let part=[];
    for(const row of rows){
      visibility(row,true);
      if(part.length && !fits()){
        parts.push(part);part.forEach(x=>visibility(x,false));part=[];
      }
      part.push(row);
    }
    if(part.length)parts.push(part);
    if(parts.length<=1){controls.remove();rows.forEach(restore);refocus();return;}
    const focusPage=parts.findIndex(items=>items.some(row=>row.querySelector('input').value===focusChoice));
    if(focusPage>=0)choicePage=focusPage;
    choicePage=Math.min(choicePage,parts.length-1);
    function show(){
      const first=parts.slice(0,choicePage).reduce((sum,list)=>sum+list.length,0);
      const shown=parts[choicePage];
      rows.forEach(x=>visibility(x,shown.includes(x)));
      const mark=rows.find(row=>row.querySelector('input').checked)?.querySelector('input').value;
      status.textContent='Choices '+(first+1)+'–'+(first+shown.length)+' of '+rows.length+
        (mark ? ' · Selected: '+(mark==='U'?'Unknown / Prefer not to answer':mark) : '');
      prev.disabled=choicePage===0;next.disabled=choicePage===parts.length-1;
    }
    prev.onclick=()=>{choicePage--;show();if(prev.disabled)next.focus({preventScroll:true});};
    next.onclick=()=>{choicePage++;show();if(next.disabled)prev.focus({preventScroll:true});};
    show();
    if(restoreButton)(restoreButton==='prev'&&!prev.disabled?prev:!next.disabled?next:prev).focus({preventScroll:true});
    refocus();
    function refocus(){
      if(focusChoice===null)return;
      rows.find(row=>!row.hidden&&row.querySelector('input').value===focusChoice)
        ?.querySelector('input').focus({preventScroll:true});
      focusChoice=null;
    }
  }

  let writing=false, scheduled=false;
  const observer=new MutationObserver(queue);
  function watch(){observer.observe(root,{childList:true});}
  function queue(){
    if(writing||scheduled)return;scheduled=true;
    requestAnimationFrame(()=>{
      scheduled=false; writing=true;observer.disconnect();
      try{
        const anchor=root.querySelector(rc?':scope > .hero':':scope > .purpose');
        if(intro&&(!usable()||intro.anchor!==anchor)){intro.undo();intro=null;}
        if(!usable()){
          root.querySelector('.dp-choice-nav')?.remove();root.querySelector('.dp-question-tools')?.remove();delete root.dataset.dpTools;clearSafetyTools();
          root.querySelectorAll('.dp-hidden').forEach(restore);
          delete root.dataset.dpView;return;
        }
        if(anchor){clearSafetyTools();if(!intro)intro=buildGuide(anchor);else intro.draw();key=null;choicePage=0;return;}
        const q=rc?root.querySelector(':scope > .question-panel'):root.querySelector('.question')?.closest('.panel');
        if(q){question(q);return;}
        clearSafetyTools();delete root.dataset.dpView;key=null;choicePage=0;
      }finally{writing=false;watch();}
    });
  }
  watch();queue();window.addEventListener('resize',queue,{passive:true});
  window.addEventListener('aneira:workspace-changed',queue);
  mq.addEventListener?.('change',queue);
  document.fonts?.ready.then(queue);
})();
