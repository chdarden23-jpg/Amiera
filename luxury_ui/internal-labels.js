/* Keep all existing controls; expose labels previously baked into decorative images. */
(()=>{const root=document.documentElement;if(!root.hasAttribute('data-an-plain'))return;
function label(el){
 if(el.closest('[hidden]')||el.matches('input,textarea,select'))return;
 const t=(el.textContent||'').trim();
 if(t){el.removeAttribute('data-an-plain-label');return;}
 const v=el.getAttribute('aria-label')||el.getAttribute('title')||el.querySelector('img[alt]')?.alt;
 if(v&&el.matches('.gh-hotspot,.dv-x-hotspot')){el.textContent=v;return;}
 if(v)el.setAttribute('data-an-plain-label',v);
}
function run(){
 document.querySelectorAll('button,a[href],[role=button]').forEach(label);
}
run();
new MutationObserver(records=>{for(const r of records){if(r.type==='characterData'){const e=r.target.parentElement?.closest('button,a[href],[role=button]');if(e){if(e.textContent.trim())e.removeAttribute('data-an-plain-label');else label(e)}}else {const e=r.target.nodeType===1?r.target.closest('button,a[href],[role=button]'):null;if(e)label(e);for(const n of r.addedNodes)if(n.nodeType===1){if(n.matches('button,a[href],[role=button]'))label(n);n.querySelectorAll('button,a[href],[role=button]').forEach(label)}}}}).observe(document.body,{childList:true,subtree:true,characterData:true});
})();
