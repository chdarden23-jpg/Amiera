/* Native role binding only. Never replace functional nodes or event handlers. */
(()=>{
  "use strict";
  const root=document.documentElement;
  if(!root.hasAttribute("data-owner-four-originals"))return;
  const set=(node,role)=>{
    if(!node||node.hasAttribute("data-an-role"))return;
    node.setAttribute("data-an-role",role);
  };
  const rules=[
    ["#an-universal-header","header"],["#an-universal-footer","footer"],
    ["main nav:not(.an-frame-navigation) a:not([role=tab]):not(.ac-card):not(.ot-hit):not(.dv-x-hotspot):not(.oh-hit),.tool-nav a,.tabs a,.actions a:not(.primary),a[role=button],.header-actions a,.chapter-row,.download-row,.continue,.trigger-bar,.tool-card a,.card a.cta,.hub-nav a,.site-header a:not(.brand),#dc-change","secondary"],
    ["body>.account,body>main,body>.shell,body>.site,body>.layout,body>#ot-area,body>.am-shell","main"],
    [".account h1","page-title"],[".account .directory,.account .sections>details","card"],
    [".account .panel,.account .reminder","nested"],[".account summary strong,.account h2","component-title"],
    [".account .directory label","component-title"],[".account .an-banner-choice,.account summary,.account .action,.account .signout","secondary"],
    ["#ot-stage","grid"],["#dv-approved-mobile .dv-x-art","grid"],
    ["#dv-approved-mobile .dv-x-hotspot","card"],["#dv-approved-mobile .dv-x-exit","primary"],["#ot-stage a[data-tool],#oph-stage .oph-hit","card"],
    ["#dc-locked .panel,#dc-locked .summary,#dc-locked .streak","card"],
    ["#gh-approved-home .gh-hotspot","card"],["#mode-list .mode-option","card"],
    ["#mode-list .sm-hub-hero","cartouche"],
    ["#dc-locked .meter,#dc-locked .field","nested"],["#dc-locked .panel-heading","cartouche"],
    ["#dc-locked .app-title","page-title"],
    [".ac-card,.ac-panel,.ac-hero,.ac-workspace-copy,main.shell>.grid>.card,main.shell>section[aria-label='Immediate emotional support']","card"],
    ["main .card,main .panel,.site .card,.site .panel,main .tile,main .tool-card,main .ar-ornate,main .ac-row a,dialog[open],[role=dialog]:not([hidden])","card"],
    ["body h1","page-title"],["body h2,body h3","component-title"],
    // Every existing standalone navigation/action anchor gets the native
    // control role. Inline citations and continuous reading text are not buttons.
    ["body a[href]:not(header nav a):not(p a):not(#pageContent a):not(.citation-pill):not(.skip):not(.skip-link):not(.brand):not(.oh-wordmark):not(.an-frame-brand):not(.edu-narration-sr)","secondary"],
    ["input:not([type=range]):not([type=checkbox]):not([type=radio]):not([type=hidden]):not([type=file]):not([type=button]):not([type=submit]),textarea,select","input"],
    ["button[type=submit],input[type=submit],button.primary,a.primary,.btn-primary,#dc-locked #submit","primary"],
    ["main button,#am-v2 button,.choice-dialog button,main a[role=button],.site button,dialog button,body>button,.tabs button,.header-actions button,.page-nav button,.edu-page-nav button,.content button,.panel button","secondary"]
  ];
  function bind(){
    set(document.body,"shell");
    for(const [selector,role] of rules)document.querySelectorAll(selector).forEach(node=>set(node,role));
    // Remove only the duplicate fallback header: the active approved
    // Achievement Center art already has its canonical hero image.
    if(root.getAttribute("data-an-family")==="achievement-home"){
      const duplicate=document.querySelector("main.achievement-shell>header.approved-art");
      if(duplicate)duplicate.hidden=true;
    }
    // Native frame fallback only when no shared frame is mounted.
    if(!document.getElementById("an-universal-header")&&!document.querySelector(".mh-owner-home")){
      set(document.querySelector("body>header"),"header");
      set(document.querySelector("body>footer"),"footer");
    }
    // Existing DV hotspots held aria-labels only because text was baked into an image.
    document.querySelectorAll("#dv-approved-mobile .dv-x-hotspot").forEach(link=>{
      if(root.getAttribute("data-an-family")!=="dv-home"&&!link.textContent.trim())link.textContent=link.getAttribute("aria-label")||"";
    });
    // Reuse the real action names; the original Grief buttons retain their
    // data-gh-open handlers and do not acquire new navigation.
    document.querySelectorAll("#gh-approved-home .gh-hotspot").forEach(button=>{
      if(root.getAttribute("data-an-family")!=="grief"&&!button.textContent.trim())button.textContent=button.getAttribute("aria-label")||"";
    });
    const hero=document.querySelector('body[data-sessions-master="hub"] .sm-hub-hero');
    if(hero&&!hero.querySelector("h1")){
      const source=hero.querySelector("img[alt]");const text=source?.getAttribute("alt")?.trim()||"Sessions Hub";
      const heading=document.createElement("h1");heading.textContent=text;hero.prepend(heading);
    }
    // Tool image masks and functional canvases are not classified as cards.
    // Existing hidden state, selected state and aria attributes are untouched.
  }
  bind();
  let queued=false;
  new MutationObserver(()=>{if(!queued){queued=true;queueMicrotask(()=>{queued=false;bind()})}})
    .observe(document.body,{childList:true,subtree:true,attributes:true,attributeFilter:["open","hidden"]});
  // Browser chrome uses the exact active theme edge, not an old derived core index.
  const edge=()=>{const value=getComputedStyle(root).getPropertyValue("--an-edge").trim();if(value){const meta=document.querySelector('meta[name="theme-color"]');if(meta)meta.content=value}};
  edge();new MutationObserver(edge).observe(root,{attributes:true,attributeFilter:["data-aneira-theme"]});
})();
