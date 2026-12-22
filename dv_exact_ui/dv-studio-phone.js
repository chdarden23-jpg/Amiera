/* Presentation only: never read or persist the tools' contents. */
(() => {
  if (new URLSearchParams(location.search).get('via') !== 'dv-hub' && !['dv-affirmations','atelier'].includes(document.documentElement.dataset.anFamily)) return;
  const phone = matchMedia('(max-width: 700px) and (orientation: portrait)');
  const main = document.querySelector('main');
  const journal = document.documentElement.dataset.aneiraLayout === 'journal-studio-index';
  const pane = journal ? main : document.getElementById('app');
  const header = document.querySelector('header');
  const footer = document.querySelector('footer');
  const nav = header?.querySelector('nav');
  if (!pane || !main || !header || !footer || !nav) return;

  const menu = document.createElement('details');
  menu.className = 'dv-studio-menu';
  const label = document.createElement('summary');
  label.textContent = 'Menu';
  menu.append(label);
  const info = document.createElement('details');
  info.className = 'dv-studio-info';
  const infoLabel = document.createElement('summary');
  infoLabel.textContent = journal ? 'Journal privacy and information' : 'About Interactive Affirmations';
  info.append(infoLabel);
  const hero = !journal && main.querySelector('.hero');
  const footerPosition = document.createComment('studio footer position');
  const navPosition = document.createComment('studio navigation position');
  const heroPosition = document.createComment('studio introduction position');
  footer.before(footerPosition);
  nav.before(navPosition);
  if (hero) hero.before(heroPosition);

  let cleanupPager = () => {};
  function paginate() {
    cleanupPager();
    if (!phone.matches) return;
    const group = pane.querySelector(journal ? '.entrances,.pick-grid' : '.deck,.choices');
    if (!group) return;
    const items = [...group.children];
    if (!items.length) return;
    const size = group.matches('.entrances,.deck') ? 1 : 3;
    if (items.length <= size) return;
    let current = 0;
    const nav = document.createElement('nav');
    nav.className = 'dv-studio-pager';
    nav.setAttribute('aria-label', 'Choice pages');
    const button = (label) => {
      const el = document.createElement('button');
      el.type = 'button';
      el.className = 'btn secondary';
      el.textContent = label;
      return el;
    };
    const prev = button('Previous');
    const next = button('More choices');
    const status = document.createElement('span');
    status.setAttribute('role', 'status');
    nav.append(prev, status, next);
    group.after(nav);
    const total = Math.ceil(items.length / size);
    function show() {
      items.forEach((item, index) => item.toggleAttribute('data-dv-page-away', Math.floor(index / size) !== current));
      status.textContent = `${current + 1} / ${total}`;
      prev.disabled = current === 0;
      next.disabled = current === total - 1;
    }
    prev.addEventListener('click', () => { current--; show(); if (prev.disabled) next.focus(); });
    next.addEventListener('click', () => { current++; show(); if (next.disabled) prev.focus(); });
    if ((journal && group.matches('.entrances')) || !journal) {
      const landing = group.closest('.landing,.panel');
      const intro = landing?.previousElementSibling?.querySelector('.hero-copy');
      const information = document.createElement('details');
      information.className = 'dv-studio-landing-details';
      const title = document.createElement('summary');
      title.textContent = journal ? 'About the Journal Atelier' : 'About these choices';
      information.append(title);
      const notes = journal ? [intro?.querySelector('.underlead'), intro?.querySelector('.hint'),
        intro?.querySelector('.lead'), intro?.querySelector('.button-row'),
        landing?.querySelector('.section-center'), landing?.querySelector('.return-strip'),
        landing?.querySelector('.privacy')].filter(Boolean) : [...landing.querySelectorAll(':scope > p')].filter(p => p.previousElementSibling?.matches('h2'));
      const positions = notes.map(node => {
        const position = document.createComment('original journal copy position');
        node.before(position);
        information.append(node);
        return [position, node];
      });
      landing.append(information);
      cleanupPager = () => {
        positions.forEach(([position, node]) => position.replaceWith(node));
        information.remove();
        items.forEach(item => item.removeAttribute('data-dv-page-away'));
        nav.remove();
      };
    } else {
      cleanupPager = () => {
        items.forEach(item => item.removeAttribute('data-dv-page-away'));
        nav.remove();
      };
    }
    show();
  }

  const refresh = () => {
    if (phone.matches) {
      document.documentElement.classList.add('dv-studio-phone');
      navPosition.after(menu);
      menu.append(nav);
      main.after(info);
      if (hero) info.append(hero);
      info.append(footer);
    } else {
      document.documentElement.classList.remove('dv-studio-phone');
      navPosition.after(nav);
      footerPosition.after(footer);
      if (hero) heroPosition.after(hero);
      menu.remove();
      info.remove();
    }
    paginate();
  };
  refresh();
  phone.addEventListener('change', refresh);
  new MutationObserver(records => {
    if (!phone.matches || !records.some(record => record.target === pane)) return;
    paginate();
    pane.scrollTop = 0;
    if (!journal && pane.contains(document.activeElement)) return;
    if (!journal) pane.querySelector('h2,h3')?.focus({preventScroll: true});
  }).observe(pane, {childList:true});
  menu.addEventListener('toggle', () => {
    if (menu.open) info.open = false;
  });
  info.addEventListener('toggle', () => {
    if (info.open) menu.open = false;
  });
})();
