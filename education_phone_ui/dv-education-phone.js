'use strict';
(() => {
  const phone = matchMedia('(max-width:649px) and (orientation:portrait)');
  const chunk = 3;
  function paginate(id, host, select) {
    const panel = document.getElementById(id);
    if (!panel || !host) return;
    const nav = document.createElement('nav');
    nav.className = 'edu-page-nav';
    nav.setAttribute('aria-label', 'List pages');
    nav.hidden = true;
    const prev = document.createElement('button'), next = document.createElement('button');
    prev.type = next.type = 'button';
    prev.textContent = 'Previous'; next.textContent = 'Next';
    const indicator = document.createElement('span');
    indicator.setAttribute('aria-live', 'polite');
    nav.append(prev, indicator, next);
    panel.prepend(nav);
    let page = 0;
    function render() {
      const items = [...host.querySelectorAll(select)];
      const pages = Math.max(1, Math.ceil(items.length / chunk));
      page = Math.min(pages - 1, Math.max(0, page));
      nav.hidden = !(phone.matches && pages > 1);
      items.forEach((item, i) => item.toggleAttribute('data-edu-page-off',
        phone.matches && Math.floor(i / chunk) !== page));
      indicator.textContent = (page + 1) + ' of ' + pages;
      prev.disabled = page === 0; next.disabled = page === pages - 1;
    }
    function step(delta) {
      page += delta; render(); panel.scrollTop = 0;
      if (document.activeElement.disabled) (delta > 0 ? prev : next).focus();
    }
    prev.addEventListener('click', () => step(-1));
    next.addEventListener('click', () => step(1));
    phone.addEventListener('change', render);
    if (id === 'panel-answers') new MutationObserver(() => { page = 0; render(); })
      .observe(host, {childList:true, subtree:true});
    render();
  }
  paginate('panel-chapters', document.querySelector('#panel-chapters .chapter-list'), 'a.chapter-row');
  paginate('panel-downloads', document.getElementById('panel-downloads'), 'a.download-row');
  paginate('panel-answers', document.getElementById('answers-list'), 'a.chapter-row');
})();
