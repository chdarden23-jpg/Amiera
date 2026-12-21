/* Reflow native report nodes only. No response reads, scoring, storage or export changes. */
(() => {
  'use strict';
  const route = document.documentElement.dataset.aneiraLayout?.replace(/-index$/, '');
  const root = document.querySelector(route === 'rcdi' ? '#main' : '#app');
  if (!root || !['integrated-assessment','rcdi','ipsd'].includes(route)) return;
  const phone = matchMedia('screen and (max-width:650px) and (orientation:portrait)');
  const direct = (selector) => root.querySelector(':scope > ' + selector);
  const usable = () => phone.matches && (window.visualViewport?.scale ?? 1) <= 1.05;
  const resetScroll = () => root.scrollTo({top:0,behavior:'instant'});
  const head = (node) => node.querySelector('h2,h3')?.textContent.trim();
  const page = (title, ...nodes) => ({title, nodes:nodes.filter(Boolean)});
  const mark = 'data-dv-report-part';
  const conceal = 'data-dv-report-inactive';
  let reader = null;
  const priorTabIndex = root.getAttribute('tabindex');
  let scrollFocus = false;

  function setReportScroll(on) {
    root.toggleAttribute('data-dv-report-shell',on);
    if (on && !scrollFocus) {
      root.tabIndex = 0;
      scrollFocus = true;
    } else if (!on && scrollFocus) {
      if (priorTabIndex === null) root.removeAttribute('tabindex');
      else root.setAttribute('tabindex',priorTabIndex);
      scrollFocus = false;
    }
  }

  function make(tag, name, cls) {
    const el = document.createElement(tag);
    if (name) el.textContent = name;
    if (cls) el.className = cls;
    if (tag === 'button') el.type = 'button';
    return el;
  }

  function prosePages(article) {
    const source = article.textContent;
    // Keep every native character and paragraph break, including in print.
    const raw = source.match(/[^\n]*(?:\n|$)/g).filter(Boolean);
    const groups = [];
    let batch = [], length = 0, title = 'Report overview', subsection = 0;
    function flush() {
      if (!batch.length) return;
      const node = make('div', batch.join(''), 'dv-report-prose');
      groups.push(page(subsection > 0 ? title + ' · ' + (subsection + 1) : title, node));
      subsection++;
      batch=[]; length=0;
    }
    for (const line of raw) {
      const trimmed = line.trim();
      if (trimmed.length > 3 && trimmed.length < 95 && /[A-Z]{3}/.test(trimmed) &&
          trimmed.toUpperCase() === trimmed && !trimmed.startsWith('ANEIRA ')) {
        flush();
        title = trimmed.toLowerCase().replace(/^./, x => x.toUpperCase());
        subsection = 0;
      } else if (batch.length && length + line.length > 1300) {
        flush();
      }
      batch.push(line); length += line.length;
    }
    flush();
    article.replaceChildren(...groups.flatMap(p => p.nodes));
    return {source, groups};
  }

  function describe() {
    if (route === 'integrated-assessment') {
      const summary = direct('.mainresult');
      const article = direct('#print-report');
      if (summary) {
        const columns = direct('.columns');
        const guidance = direct('#personalized-restoration');
        const save = direct('#accountSavePanel');
        return {
          label:'Assessment findings',
          pages:[page('Overview',summary,direct('.stats'),direct('.notice')),
            ...[...columns.children].map((n,i) => page(i ? 'Classification rationale' : 'Combined categories',n)),
            page('Understanding your assessment',guidance), page('Account & report actions',save)],
          insertion:summary,
          compact:columns,
          reportAction:root.querySelector('#report'),
        };
      }
      if (article) {
        const {source, groups} = prosePages(article);
        if (groups.length < 2) {article.textContent=source;return null;}
        return {label:'Detailed findings', pages:groups, insertion:article, article, source};
      }
      if (root.querySelector('#pdf') && root.querySelector('#restart')) {
        const panels=[...root.querySelectorAll(':scope > .panel')];
        return {label:'Export & privacy', pages:panels.map(n=>page(head(n),n)), insertion:panels[0]};
      }
    }
    if (route === 'rcdi') {
      const hero=direct('.result-hero');
      if (hero) {
        const parts=[...root.querySelectorAll(':scope > .panel')];
        return {label:'Six-dimensional profile', insertion:hero, pages:parts.map(n =>
          page(n===hero ? 'Overview' : n.classList.contains('export-panel') ? 'Report, export & all answers' : head(n),n))};
      }
      const calc=direct('.calc-grid');
      if (calc) {
        const method=calc.nextElementSibling;
        const [inputs,profile]=calc.children;
        return {label:'Scoring calculator', insertion:calc, compact:calc,
          pages:[page('Enter dimension totals',inputs),page('Manual profile',profile),page('Scoring guide',method)]};
      }
    }
    if (route === 'ipsd' && direct('.result-banner')) {
      const panels=[...root.querySelectorAll(':scope > .panel')];
      const detail=panels.find(n=>n.querySelector('.report-section') && !n.matches('.exports')) || panels[1];
      return {label:'Individualized safety profile', insertion:panels[0],
        pages:panels.map((n,i)=>page(i===0 ? 'Overview' : n.matches('.exports') ? 'Report, export & all answers' : head(n),n)),
        reportAction:root.querySelector('#report'), jump:detail};
    }
    return null;
  }

  function clear() {
    if (!reader) return;
    const old = reader;
    reader = null;
    old.nav.remove();
    old.bottom.remove();
    old.pages.flatMap(p=>p.nodes).forEach(n=>{n.removeAttribute(mark); n.removeAttribute(conceal)});
    if (old.article?.isConnected) old.article.textContent=old.source;
    old.compact?.removeAttribute('data-dv-report-stack');
    old.reportAction?.removeEventListener('click',old.nativeJump);
    delete root.dataset.dvReportReader;
  }

  function install(definition) {
    const {pages,insertion} = definition;
    if (!insertion || pages.length < 2 || pages.some(p=>!p.nodes.length)) return;
    const nav=make('nav',null,'dv-report-nav');
    const bottom=make('nav',null,'dv-report-bottom');
    nav.setAttribute('aria-label',definition.label+' sections');
    bottom.setAttribute('aria-label',definition.label+' page controls');
    const field=make('label',null,'dv-report-jump');
    field.append(make('span','Report section'));
    const chooser=make('select');
    field.append(chooser);
    for (const [index,p] of pages.entries()) {
      const option=make('option',p.title);
      option.value=String(index);
      chooser.append(option);
      p.nodes.forEach(n=>n.setAttribute(mark,''));
    }
    const status=make('span',null,'dv-report-status');
    status.setAttribute('aria-live','polite');
    status.setAttribute('aria-atomic','true');
    const previous=make('button','Previous section');
    const next=make('button','Next section');
    const back=make('button','Section menu');
    const buttons=make('div',null,'dv-report-page-controls');
    buttons.append(previous,next);
    nav.append(field,status,buttons);
    bottom.append(back);
    insertion.before(nav);
    const last=pages.at(-1).nodes.at(-1);
    // Keep the secondary control outside existing grids/report prose.
    (definition.article || (definition.compact?.contains(last) ? definition.compact : last)).after(bottom);
    definition.compact?.setAttribute('data-dv-report-stack','');
    root.dataset.dvReportReader='active';
    let selection=0;
    function jump(index, focus) {
      if (!usable() || index<0 || index>=pages.length) return;
      selection=index;
      pages.forEach((p,i)=>p.nodes.forEach(n=>n.toggleAttribute(conceal,i!==index)));
      chooser.value=String(index);
      status.textContent=(index+1)+' of '+pages.length;
      previous.disabled=index===0;
      next.disabled=index===pages.length-1;
      resetScroll();
      if (focus) chooser.focus();
    }
    previous.onclick=()=>jump(selection-1,true);
    next.onclick=()=>jump(selection+1,true);
    back.onclick=()=>{resetScroll();chooser.focus()};
    chooser.onchange=()=>jump(Number(chooser.value),false);
    const nativeJump=definition.jump ? () => {
      const index=pages.findIndex(p=>p.nodes.includes(definition.jump));
      if (index!==-1) jump(index,true);
    } : null;
    if (nativeJump) definition.reportAction?.addEventListener('click',nativeJump);
    reader={...definition,nav,bottom,nativeJump};
    jump(0,false);
  }

  function scan() {
    if (!usable()) {clear();setReportScroll(false);return;}
    if (reader?.nav.isConnected) return;
    clear();
    const definition=describe();
    // The native review and encrypted-draft screens also need a bounded
    // reading area, even though they do not have a multi-section report.
    setReportScroll(Boolean(definition || direct('.privacybox') ||
      (route==='integrated-assessment' && root.querySelector('#calculate,#fix'))));
    if (definition) install(definition);

  }
  new MutationObserver(scan).observe(root,{childList:true});
  phone.addEventListener('change',scan);
  window.visualViewport?.addEventListener('resize',scan,{passive:true});
  scan();
})();
