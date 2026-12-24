/* Presentation adapter for RCDI and IPSD. It never sets response values,
   invokes scoring, clones controls or changes where Quick Exit leads. */
(() => {
  'use strict';
  const rc = document.documentElement.dataset.aneiraLayout === 'rcdi-index';
  const root = document.getElementById(rc ? 'main' : 'app');
  if (!root) return;
  const mq = matchMedia('(max-width:650px) and (orientation:portrait)');
  const usable = () => mq.matches && (window.visualViewport?.scale ?? 1) <= 1.05;
  const fits = () => document.documentElement.scrollHeight <= window.innerHeight;
  function make(tag, text, cls) {
    const e = document.createElement(tag);
    if (text) e.textContent = text;
    if (cls) e.className = cls;
    if (tag === 'button') e.type = 'button';
    return e;
  }
  let intro = null, key = null, focusChoice = null;
  root.addEventListener('change', event => {
    if (usable() && event.target.matches('.choice-list input[type=radio], .options input[type=radio]')) {
      focusChoice = {
        value: event.target.value,
        scroll: event.target.closest('.dv-question-content')?.scrollTop ?? 0,
        focus: document.activeElement === event.target
      };
    }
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
      window.scrollTo({top:0,behavior:'instant'});
    }
    back.onclick=()=>{overview();nav.querySelector('button')?.focus({preventScroll:true});window.scrollTo({top:0,behavior:'instant'});};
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
      window.scrollTo({top:0,behavior:'instant'});
    };
  }

  function question(card) {
    root.dataset.dpView=rc?'rc-question':'safety-question';
    questionTools(card);
    // A width/font change can be measured next time the question is visible.
    if(root.dataset.dpTools==='open') return;
    const label=card.querySelector(rc?'.stephead > span':'.status > span')?.textContent;
    if (label!==key) {key=label;focusChoice=null;}
    const field=card.querySelector(rc?'.question-fieldset':'.question');
    if (!field) return;

    // A fieldset is not a reliable scroll box across mobile browsers.
    // Wrap that exact native node (keep its legend, controls, listeners and names).
    let scroller = field.parentElement;
    if (!scroller.classList.contains('dv-question-content')) {
      scroller=make('div','','dv-question-content');
      scroller.tabIndex=0;
      scroller.setAttribute('role','region');
      scroller.setAttribute('aria-label','Question and answer choices');
      field.before(scroller);
      scroller.appendChild(field);
    }
    root.setAttribute('data-dv-question-scroll','');
    if (focusChoice) {
      const input=[...field.querySelectorAll('input')].find(node=>node.value===focusChoice.value);
      if (focusChoice.focus) input?.focus({preventScroll:true});
      scroller.scrollTop=focusChoice.scroll;
      focusChoice=null;
    }
  }

  function clearQuestionViewport() {
    root.removeAttribute('data-dv-question-scroll');
    const scroller=root.querySelector('.dv-question-content');
    if (scroller) scroller.replaceWith(...scroller.childNodes);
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
          clearQuestionViewport();delete root.dataset.dpView;focusChoice=null;return;
        }
        if(anchor){clearQuestionViewport();clearSafetyTools();if(!intro)intro=buildGuide(anchor);else intro.draw();key=null;focusChoice=null;return;}
        const q=rc?root.querySelector(':scope > .question-panel'):root.querySelector('.question')?.closest('.panel');
        if(q){question(q);return;}
        clearQuestionViewport();clearSafetyTools();delete root.dataset.dpView;key=null;focusChoice=null;
      }finally{writing=false;watch();}
    });
  }
  watch();queue();window.addEventListener('resize',queue,{passive:true});
  mq.addEventListener?.('change',queue);
  window.visualViewport?.addEventListener('resize',queue,{passive:true});
  document.fonts?.ready.then(queue);
})();
