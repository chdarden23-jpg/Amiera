"use strict";
(() => {
 const root=document.documentElement;
 const board=document.querySelector("body.entry-login .member-signin,body.mat-page .mat-board,.onyx-viewport .onyx-artwork");
 if(!board)return;
 function measure(){
  const vv=window.visualViewport;
  if(vv&&Math.abs(vv.scale-1)>.05){root.style.removeProperty("--aneira-artwork-viewport-height");return;}
  // Preserve normal form editing when a soft keyboard opens. The sign-in
  // page retains its existing scrollable container and native focus behavior.
  if(document.body.classList.contains("entry-login")&&board.contains(document.activeElement)&&document.activeElement.matches("input,textarea")&&vv&&window.innerHeight-vv.height>120)return;
  const h=vv?.height||window.innerHeight;
  if(Number.isFinite(h)&&h>0)root.style.setProperty("--aneira-artwork-viewport-height",Math.round(h)+"px");
 }
 measure();
 window.addEventListener("resize",measure,{passive:true});
 window.visualViewport?.addEventListener("resize",measure,{passive:true});
 window.visualViewport?.addEventListener("scroll",measure,{passive:true});
 board.addEventListener("focusout",()=>requestAnimationFrame(measure));
})();
