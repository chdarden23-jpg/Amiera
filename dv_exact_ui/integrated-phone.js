/* Mobile viewport adapter only. The native controls and scoring stay in charge. */
(() => {
  'use strict';
  const root = document.getElementById('app');
  if (!root) return;
  const phone = matchMedia('(max-width:650px) and (orientation:portrait)');
  let layoutQueued = false;
  const focused = () => document.activeElement;
  const make = (tag, text, classname) => {
    const e = document.createElement(tag);
    if (text) e.textContent = text;
    if (classname) e.className = classname;
    if (tag === 'button') e.type = 'button';
    return e;
  };
  const usable = () => phone.matches && (window.visualViewport?.scale ?? 1) <= 1.05;
  let lastChoice = null;
  root.addEventListener('change', (event) => {
    if (!usable() || !event.target.matches('.questioncard input[name="answer"]')) return;
    const card=event.target.closest('.questioncard');
    lastChoice = {
      key: card.querySelector('.number')?.textContent,
      value: event.target.value,
      scroll: card.scrollTop,
      focus: document.activeElement === event.target
    };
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
        window.scrollTo({top:0,behavior:'instant'});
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
    return true;
  }

  function layout() {
    const card = root.querySelector(':scope > .questioncard');
    root.toggleAttribute('data-dv-question-scroll', Boolean(card && usable()));
    if (card && usable()) {
      card.tabIndex = 0;
      card.setAttribute('role','region');
      card.setAttribute('aria-label','Question and answer choices');
      if (lastChoice && card.querySelector('.number')?.textContent === lastChoice.key) {
        const input=[...card.querySelectorAll('input')].find(node=>node.value===lastChoice.value);
        if (lastChoice.focus) input?.focus({preventScroll:true});
        card.scrollTop=lastChoice.scroll;
      }
    } else if (card) {
      card.removeAttribute('tabindex');
      card.removeAttribute('role');
      card.removeAttribute('aria-label');
    }
    lastChoice=null;
    if (!card) overview();
  }

  function queue() {
    if (layoutQueued) return;
    layoutQueued = true;
    requestAnimationFrame(() => {layoutQueued = false; layout();});
  }
  new MutationObserver(queue).observe(root,{childList:true});
  window.addEventListener('resize',queue,{passive:true});
  window.visualViewport?.addEventListener('resize',queue,{passive:true});
  if (phone.addEventListener) phone.addEventListener('change',queue);
  document.fonts?.ready.then(queue);
  queue();
})();
