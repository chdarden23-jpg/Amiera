(() => {
  'use strict';
  const screen = matchMedia('(max-width: 600px)');
  const main = document.querySelector('#main');
  if (!main) return;
  let section = 'intro', index = 0, stageID = '', stagePage = 0;
  const button = (label, action) => {
    const b = document.createElement('button');
    b.type = 'button';
    b.className = 'button';
    b.textContent = label;
    b.addEventListener('click', action);
    return b;
  };
  const site = main.closest('.site');
  const footer = site?.querySelector(':scope > footer');
  function addFooter(container) {
    if(!footer)return;
    const copy = footer.cloneNode(true);
    copy.className = 'de-section-footer';
    container.append(copy);
  }
  const masthead = site?.querySelector('.masthead');
  const mastheadNav = masthead?.querySelector('nav');
  if (mastheadNav) {
    const menu = button('Site navigation', () => {
      const expanded = mastheadNav.classList.toggle('de-menu-open');
      menu.setAttribute('aria-expanded',String(expanded));
    });
    menu.classList.add('de-nav-toggle');
    menu.setAttribute('aria-expanded','false');
    mastheadNav.prepend(menu);
  }
  function catalog() {
    const hero = main.querySelector(':scope > .hero');
    const list = main.querySelector(':scope > .page');
    if (!hero || !list || list.querySelector('.de-details')) return;
    const tabs = list.querySelector('.category-tabs'), grid = list.querySelector('.cards');
    if (!tabs || !grid) return;
    const cards = [...grid.children];
    const details = document.createElement('section');
    details.className = 'de-details';
    details.setAttribute('aria-label', 'Selections, saved experiences and privacy');
    const privacy = document.createElement('section');
    privacy.className = 'de-privacy';
    privacy.setAttribute('aria-label', 'Privacy and exit information');
    const count = list.querySelector('.experience-count');
    for (const child of [...list.children]) {
      if (![tabs, grid, count].includes(child)) (child.matches('.no-save') ? privacy : details).append(child);
    }
    list.append(details,privacy);
    addFooter(privacy);
    const nav = document.createElement('nav');
    nav.className = 'de-catalog-nav';
    nav.setAttribute('aria-label', 'Interactive catalog sections');
    const sections = [
      ['intro','Start here'], ['browse','Experiences'], ['details','My choices'], ['privacy','Privacy']
    ];
    for (const [id, label] of sections) {
      const control = button(label, () => {section = id; update();});
      control.dataset.deSection = id;
      nav.append(control);
    }
    const select = document.createElement('select');
    select.className = 'de-category';
    select.setAttribute('aria-label', 'Filter emotional experiences');
    for (const native of tabs.querySelectorAll('button')) {
      select.add(new Option(native.textContent, native.dataset.value, false, native.classList.contains('active')));
    }
    select.addEventListener('change', () => {
      section = 'browse'; index = 0;
      [...tabs.querySelectorAll('button')].find(b => b.dataset.value === select.value)?.click();
      queueMicrotask(() => main.querySelector('.de-category')?.focus());
    });
    tabs.after(select);
    const pages = document.createElement('nav');
    pages.className = 'de-card-nav';
    pages.setAttribute('aria-label', 'Browse experiences');
    const previous = button('Previous', () => {index--; update();});
    const next = button('Next', () => {index++; update();});
    const position = document.createElement('span');
    position.setAttribute('aria-live','polite');
    pages.append(previous, position, next);
    grid.after(pages);
    main.prepend(nav);
    function update() {
      main.dataset.deSection = section;
      for (const b of nav.querySelectorAll('button')) b.setAttribute('aria-pressed',String(b.dataset.deSection===section));
      index = cards.length ? Math.min(Math.max(index,0),cards.length-1) : 0;
      for (const [i, card] of cards.entries()) card.classList.toggle('de-current',i===index);
      previous.disabled = index === 0;
      next.disabled = index >= cards.length-1;
      position.textContent = cards.length ? `${index+1} of ${cards.length}` : 'No experiences';
    }
    update();
  }
  function experience() {
    const view = main.querySelector(':scope > .experience');
    const panel = view?.querySelector('.panel[aria-labelledby=exp-title]');
    if (!panel || panel.querySelector('.de-stage-nav')) return;
    const id = view.querySelector('.step-top')?.textContent || '';
    if (stageID !== id) {stageID = id; stagePage = 0;}
    const pages = [];
    const groups = [];
    let group = [], leadLabel = null;
    function seal() {if (group.length) groups.push(group); group = [];}
    function single(node) {seal(); groups.push([node]);}
    for (const el of [...panel.children]) {
      if (el.matches('h1,h2,.stage-caption')) {group.push(el);continue;}
      if (el.matches('.scenario')) {single(el);continue;}
      if (el.matches('.label')) {seal();leadLabel=el;continue;}
      if (el.matches('p,.lead')) {
        // Keep long reading blocks separate from stacked titles, without
        // changing the wording or hiding sections behind clipped overflow.
        if(group.length && el.textContent.length>150) seal();
        group.push(el);seal();continue;
      }
      if (el.matches('.options,.thought-map,.action-group,.reference-links') && el.children.length > 2) {
        const size = el.matches('.thought-map') ? 1 : 2;
        const children = [...el.children];
        for(let i=0;i<children.length;i+=size) {
          const wrapper=el.cloneNode(false); wrapper.removeAttribute('id');
          wrapper.append(...children.slice(i,i+size));
          if(leadLabel)group.push(i===0?leadLabel:leadLabel.cloneNode(true));
          group.push(wrapper);seal();
        }
        leadLabel=null;el.remove();continue;
      }
      if(leadLabel){group.push(leadLabel);leadLabel=null;}
      group.push(el);seal();
    }
    if(leadLabel)group.push(leadLabel);
    seal();
    for (const aside of [...view.querySelectorAll(':scope > .sort-card,:scope > .no-save')]) single(aside);
    const finalNote=document.createElement('div');
    addFooter(finalNote);
    if(finalNote.childElementCount)single(finalNote);
    const nav = document.createElement('nav');
    nav.className='de-stage-nav';
    nav.setAttribute('aria-label','Current exercise sections');
    const earlier=button('Earlier section',()=>{stagePage--;update();});
    const later=button('Next section',()=>{stagePage++;update();});
    const count=document.createElement('span');count.setAttribute('aria-live','polite');
    nav.append(earlier,count,later);
    panel.prepend(nav);
    for (const nodes of groups) {
      const page=document.createElement('div');
      page.className='de-stage-section';
      page.append(...nodes);
      panel.append(page);pages.push(page);
    }
    function update() {
      stagePage=Math.min(Math.max(stagePage,0),pages.length-1);
      for(const [i,page] of pages.entries())page.classList.toggle('de-active',i===stagePage);
      count.textContent=`${stagePage+1} of ${pages.length}`;
      earlier.disabled=stagePage===0;
      later.disabled=stagePage===pages.length-1;
      if(document.activeElement?.matches('.de-stage-nav button')) nav.scrollIntoView({block:'nearest'});
    }
    update();
  }
  function reconcile() { if (screen.matches) {site?.classList.add('de-phone');catalog();experience();} }
  new MutationObserver(reconcile).observe(main,{childList:true});
  screen.addEventListener('change',reconcile);
  reconcile();
  main.addEventListener('click',e=>{
    const op=e.target.closest('[data-action]')?.dataset.action;
    if(op==='home') {section='browse'; index=0;}
    if(op==='filter') index=0;
  },true);
})();
