/* Presentation only: native input nodes and handlers stay in charge.
   When choices don't fit, paginate the existing labels without cloning,
   moving, disabling, or writing a response. */
(() => {
  'use strict';
  const root = document.getElementById('app');
  if (!root) return;
  const phone = matchMedia('(max-width:650px) and (orientation:portrait)');
  let screen = null, page = 0, layoutQueued = false;
  const focused = () => document.activeElement;
  const make = (tag, text, classname) => {
    const e = document.createElement(tag);
    if (text) e.textContent = text;
    if (classname) e.className = classname;
    if (tag === 'button') e.type = 'button';
    return e;
  };
  const usable = () => phone.matches && (window.visualViewport?.scale ?? 1) <= 1.05;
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
  let rememberedChoice = null;
  root.addEventListener('change', (event) => {
    if (event.target.matches('.questioncard input[name="answer"]') && focused() === event.target) {
      rememberedChoice = event.target.value;
    }
  }, true);

  function overview() {
    const hero = root.querySelector(':scope > .hero'), tiles = root.querySelector(':scope > .introgrid');
    const privacy = root.querySelector(':scope > .quiet'), saved = root.querySelector(':scope > .row.actions');
    if (!hero || !tiles || !privacy || !saved) return false;
    let toggle = hero.querySelector('.ia-phone-about');
    if (!toggle && usable()) {
      toggle = make('button', 'What this assessment covers', 'btn ia-phone-about');
      toggle.setAttribute('aria-expanded', 'false');
      tiles.id = 'ia-phone-cover';
      toggle.setAttribute('aria-controls', tiles.id);
      hero.appendChild(toggle);
      toggle.onclick = () => {
        const showing = toggle.getAttribute('aria-expanded') === 'true';
        toggle.setAttribute('aria-expanded', String(!showing));
        toggle.textContent = showing ? 'What this assessment covers' : 'Back to overview';
        for (const content of hero.children) if (content !== toggle) content.hidden = !showing;
        privacy.hidden = saved.hidden = !showing;
        tiles.hidden = showing;
        (document.documentElement.hasAttribute("data-owner-four-originals") ? document.body : window).scrollTo({top:0,behavior:'instant'});
      };
    }
    if (!usable()) {
      if (toggle) {
        for (const content of hero.children) content.hidden = false;
        toggle.remove();
      }
      tiles.hidden = privacy.hidden = saved.hidden = false;
    } else if (toggle.getAttribute('aria-expanded') === 'false') {
      tiles.hidden = true;
    }
    screen = null; page = 0; rememberedChoice = null;
    return true;
  }

  function layout() {
    if (overview()) return;
    const card = root.querySelector(':scope > .questioncard');
    if (!card) {screen = null; page = 0; rememberedChoice = null; return;}
    const key = card.querySelector('.number')?.textContent;
    if (screen !== key) {screen = key; page = 0; rememberedChoice = null;}
    const rows = Array.from(card.querySelectorAll('.choices > .choice'));
    let pager = card.querySelector('.ia-choice-nav');
    const prior = pager?.contains(focused()) ? focused().dataset.nav : '';
    pager?.remove();
    rows.forEach(row => {row.hidden = false;});
    if (!usable() || fits()) {
      refocus();
      return;
    }
    pager = make('nav','', 'ia-choice-nav');
    pager.setAttribute('aria-label','Answer choice pages');
    const back = make('button','Previous choices','btn');
    const more = make('button','More choices','btn');
    back.dataset.nav = 'back'; more.dataset.nav = 'more';
    const status = make('span','Choices 00–00 of 00 · Selected: A, B, C, D, E, F, G, H', 'ia-choice-status');
    status.setAttribute('aria-live','polite');
    pager.append(status,back,more); card.appendChild(pager);
    const groups = [];
    rows.forEach(row => {row.hidden = true;});
    let group = [];
    for (const row of rows) {
      row.hidden = false;
      if (group.length && !fits()) {
        groups.push(group);
        group.forEach(item => {item.hidden = true;});
        group = [];
      }
      group.push(row);
    }
    if (group.length) groups.push(group);
    if (groups.length <= 1) {
      pager.remove();
      rows.forEach(row => {row.hidden = false;});
      refocus();
      return;
    }
    const focusedIndex = rememberedChoice === null ? -1 :
      groups.findIndex(items => items.some(x=>x.querySelector('input').value===rememberedChoice));
    if (focusedIndex >= 0) page = focusedIndex;
    page = Math.min(page, groups.length - 1);
    function show() {
      const from = groups.slice(0,page).reduce((n,g)=>n+g.length,0);
      const shown = groups[page];
      rows.forEach(row => {row.hidden = !shown.includes(row);});
      const selected = rows.filter(row => row.querySelector('input').checked)
        .map(row=>row.querySelector('input').value).join(', ');
      status.textContent = 'Choices '+(from+1)+'–'+(from+shown.length)+' of '+rows.length+
        (selected ? ' · Selected: '+selected : '');
      back.disabled = page === 0;
      more.disabled = page === groups.length - 1;
    }
    back.onclick = () => {page--; show(); if (back.disabled) more.focus({preventScroll:true});};
    more.onclick = () => {page++; show(); if (more.disabled) back.focus({preventScroll:true});};
    show();
    if (prior) (prior==='back' && !back.disabled ? back : !more.disabled ? more : back).focus({preventScroll:true});
    refocus();
    function refocus() {
      if (rememberedChoice !== null) {
        rows.find(x=>!x.hidden && x.querySelector('input').value===rememberedChoice)
          ?.querySelector('input').focus({preventScroll:true});
        rememberedChoice = null;
      }
    }
  }

  function queue() {
    if (layoutQueued) return;
    layoutQueued = true;
    requestAnimationFrame(() => {layoutQueued = false; layout();});
  }
  new MutationObserver(queue).observe(root,{childList:true});
  window.addEventListener('resize',queue,{passive:true});
  window.addEventListener('aneira:workspace-changed',queue);
  if (phone.addEventListener) phone.addEventListener('change',queue);
  document.fonts?.ready.then(queue);
  queue();
})();
