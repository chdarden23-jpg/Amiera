/* Keep all existing controls; expose labels previously baked into decorative images. */
(()=>{const root=document.documentElement;if(!root.hasAttribute('data-an-plain'))return;
function label(el){
 if(el.closest('[hidden]')||el.matches('input,textarea,select'))return;
 const t=(el.textContent||'').trim();
 if(t)return;
 const v=el.getAttribute('aria-label')||el.getAttribute('title')||el.querySelector('img[alt]')?.alt;
 if(v)el.setAttribute('data-an-plain-label',v);
}
function run(){
 document.querySelectorAll('button,a[href],[role=button]').forEach(label);
 const chrome=document.querySelector('meta[name=theme-color]');if(chrome&&!root.hasAttribute('data-owner-four-originals'))chrome.content='#ffffff';
}
run();
new MutationObserver(records=>{for(const r of records){if(r.type==='characterData'){const e=r.target.parentElement?.closest('button,a[href],[role=button]');if(e){if(e.textContent.trim())e.removeAttribute('data-an-plain-label');else label(e)}}else for(const n of r.addedNodes)if(n.nodeType===1){if(n.matches('button,a[href],[role=button]'))label(n);n.querySelectorAll('button,a[href],[role=button]').forEach(label)}}}).observe(document.body,{childList:true,subtree:true,characterData:true});
})();
