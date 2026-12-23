/* ANEIRA presentation transport only. The route families and selectors below
   are from the actual baseline inventory. Retire navigation before installing
   the single frame. Retired nodes remain inert where legacy controllers hold
   references; they are absent from layout and accessibility, not disabled tools. */
(() => {
  "use strict";
  const html = document.documentElement, family = html.dataset.anFamily;
  if (!family || !document.body || document.getElementById("an-universal-header")) return;
  const member = html.dataset.anMember === "1";
  const path = location.pathname.replace(/\/$/,"") || "/";
  // Approved short-screen isolation: retain original native navigation and
  // full legacy workspace on the exact unresolved compact configurations.
  // This occurs before any retirement, DOM relocation, or frame insertion.
  const shortNative = new Set(["/dashboard", "/app", "/assessments", "/rcdi", "/ipsd", "/rumination-hub/acoustic", "/breathing-bubble", "/breathing", "/interactive-journaling", "/journal-studio", "/recovery-studio", "/recovery-studio/index.html", "/recovery-studio/triggered", "/rumination-hub/emotion-vs-logic", "/emotion-vs-logic", "/emotion-versus-logic", "/disengagement-chamber", "/emotions"]);
  const shortViewport = matchMedia("(max-width:359px) and (max-height:620px) and (orientation:portrait)");
  if (!html.hasAttribute("data-owner-four-originals") && shortNative.has(path) && shortViewport.matches) {
    html.dataset.anNativeShort="1";
    // Natural orientation/viewport changes re-evaluate the choice on a new
    // document; avoid reloading active tools or discarding entered content.
    return;
  }

  const navOnly = {
    dashboard: [".mh-extract-header", ".mh-extract-lotus"],
    account: [".account > a.home"],
    "achievement-home": [".ac-home-nav", ".ac-foot", ".ac-engine-header", ".ac-engine-brand"],
    achievement: [".ac-engine-header", ".ac-engine-brand", ".ac-home-nav", ".lg-wide-header .lg-home"],
    routines: [".ar-top", ".ar-footer-art", "body > header.top"],
    patterns: ["main > header.top"],
    "dv-goals": ["body > header.top"],
    "dv-home": [".dv-x-nav > a[href='/dashboard/']", ".dv-x-nav > a[href='/my-account']",
      ".site-header .brand", ".site-header .hub-nav a[href='/dashboard/']", ".site-header .hub-nav a[href='/my-account']", ".site-header .hub-nav a[aria-current='page']",
      ".site-header .hub-nav a[href='/assessments/']", ".site-header .hub-nav a[href='/education/']", ".site-header .hub-nav a[href='/emotions/']"],
    grief: [".gh-home-nav", ".brandrow", ".footnav > a", ".gh-return-home"],
    assessments: [".shell > header.bar .brand", ".shell > header.bar a[href='/dashboard/']", ".shell > header.bar a[href='/']"],
    education: ["body > header.top"],
    reader: [".app-header .brand", ".app-header .header-actions a[href='/dashboard/']", ".footer-note"],
    "education-tool": ["body > header > :not(nav)", "body > header nav a[href='/education/hub']", "body > header nav a[href='/dashboard/']", "body > header nav a[href='/']"],
    sessions: ["main > header a#back", "main > header a.back", ".sm-hub-finish"],
    affirmation: ["#am-v2 > .am-v2-nav", "#am-tools .am-v2-tools-nav > a", "#ap-advanced-dialog .am-v2-tools-nav > a"],
    rumination: ["body > .topbar"],
    acoustic: [".hyp-chrome", ".hyp-back", ".hyp-footer"],
    reality: ["body > .topbar", ".rumination-reality-label", ".rumination-reality-context .rumination-tool-nav a[aria-current=page]"],
    breathing: [".bb-topbar .bb-nav-link--right"],
    sleep: [".ss-player-actions > a.ss-nav"],
    emotions: [".site > .masthead .brand", ".site > .masthead nav a[href='/dashboard/']", ".site > .masthead nav a[href='/']", ".site > .masthead nav a[aria-current=page]", ".site>footer>strong", ".site>footer>a[href='../education/']"],
    assessment: [".layout > header .brand", ".layout > header nav a[href='/assessments/']", ".layout > header nav a[href='/dashboard/']", ".layout > header nav a[href='/education/']", ".layout > header nav a[href='/emotions/']"],
    atelier: [".masthead .brand", ".masthead nav a[href='/dashboard/']"],
    triggered: ["body > header.top", "body > footer"],
    "dv-affirmations": [".sitehead .brand", ".sitehead nav a[href='/dashboard/']", ".sitehead nav a[aria-current=page]", "body>footer>strong", "body>footer>span:nth-child(2)"],
    recovery: ["body > header.top", "body > footer", "main>.panel>.kicker", "main>.panel>.controls a[href='/dashboard/']"],
    "recovery-index": ["main.shell > header.bar .brand","main.shell > header.bar nav a[href='/dashboard/']","main.shell > .intro > .eyebrow"],
    ocean: ["body > header.top"],
    future: ["body > header"],
    "public-home": [".shell > header.top"],
    login: [".login-brand"],
    contact: [".shell > header.top"],
    registration: ["body > header.top"],
    legal: [".policy-top"],
    organization: ["body > header.top", "body > footer"],
    org: [".org-master-header"],
    "org-form": [],
    admin: ["body > header.masthead", "body > footer"],
    "legacy-home": ["#nav a[href='/dashboard/']", "#nav a[href='/my-account']"],
    stillness: ["body > header"],
    betrayal: [".member-header", "#hubBack"],
    diary: [".diary-world .tool-nav a[href='/dashboard/']", "body > header.top"],
    chamber: ["main.shell > header > div > small"], // Only redundant branding; preserve the explicit safety Exit and tool title.
    membership: ["body > header.top"],
    checkin: [".app-back","#dc-account"] // Embedded Home and Account have separate, measured artwork masks.
  };
  // These are the dedicated legacy navigation rows encountered in the
  // destination inventory, not arbitrary containers or tool controls.
  const navRows={
    "dv-home":[".site-header .hub-nav"],
    reader:[".app-header .header-actions"],
    assessments:[".shell > header.bar nav"],
    assessment:[".layout > header nav"],
    emotions:[".site > .masthead nav"],
    atelier:[".masthead nav"],
    "dv-affirmations":[".sitehead nav"],
    "education-tool":["body > header nav"],
    affirmation:["#am-tools .am-v2-tools-nav","#ap-advanced-dialog .am-v2-tools-nav"]
  };
  // Existing scoped legacy styles can declare display:block!important (the
  // measured Achievement engine header did). Set the display on only the
  // exact inventoried retired nodes, rather than overriding unrelated UI.
  const retiredDisplay=new WeakMap();
  function removeFromLayout(el){
    if(!retiredDisplay.has(el))retiredDisplay.set(el,[el.style.getPropertyValue("display"),el.style.getPropertyPriority("display")]);
    el.style.setProperty("display","none","important");
  }
  function restoreLayout(el){
    const before=retiredDisplay.get(el);
    if(before?.[0])el.style.setProperty("display",before[0],before[1]);
    else el.style.removeProperty("display");
    retiredDisplay.delete(el);
  }
  function retireLegacy() {
    const selectors=[...(navOnly[family]||[])];
    if(family==="dv-affirmations" && new URLSearchParams(location.search).get("via")!=="dv-hub") selectors.push(".sitehead nav a[href='/recovery-studio/']");
    for (const sel of selectors) {
      for (const el of document.querySelectorAll(sel)) {
        if (el.hasAttribute("data-an-retired")) {removeFromLayout(el);continue;}
        el.setAttribute("data-an-retired","");
        el.setAttribute("aria-hidden","true");
        el.inert = true;removeFromLayout(el);
      }
    }
    for(const sel of navRows[family]||[]){
      for(const row of document.querySelectorAll(sel)){
        // Only collapse a known row when it consists entirely of retired
        // nodes. A remaining close, safety, audio, paging or other control,
        // text label or graphic keeps the row. Dynamic rows can recover.
        const solelyRetired=row.children.length>0 &&
          [...row.children].every(el=>el.hasAttribute("data-an-retired")) &&
          [...row.childNodes].every(n=>n.nodeType!==Node.TEXT_NODE || !n.textContent.trim());
        if(solelyRetired && !row.hasAttribute("data-an-retired")){
          row.setAttribute("data-an-retired-container","");
          row.setAttribute("data-an-retired","");
          row.setAttribute("aria-hidden","true");row.inert=true;removeFromLayout(row);
        }else if(!solelyRetired && row.hasAttribute("data-an-retired-container")){
          row.removeAttribute("data-an-retired-container");row.removeAttribute("data-an-retired");
          row.removeAttribute("aria-hidden");row.inert=false;restoreLayout(row);
        }
      }
    }
  }
  // A retired navigation row must not leave behind a painted empty shell.
  // Only inventoried rows are eligible; functional controls are never retired.
  function stripRedundantChrome(){
    if(family==="sleep"){
      const row=document.querySelector(".ss-player-actions");
      const expand=document.getElementById("sleepFullscreenBtn");
      if(row&&expand&&row.contains(expand)){
        row.dataset.anControlOnly="1";
      }
    }
    if(family==="rumination"){
      const panel=document.getElementById("panel-shuffle");
      if(panel){
        const active=!panel.hidden;
        document.querySelectorAll("main>.hero,.rumination-tool-nav").forEach(el=>{
          if(el.hidden!==active)el.hidden=active;
          if(el.inert!==active)el.inert=active;
          if(active)removeFromLayout(el);else if(retiredDisplay.has(el))restoreLayout(el);
        });
      }
    }
  }
  // This runs before either new presentation boundary is mounted.
  retireLegacy();stripRedundantChrome();

  const header = document.createElement("div");
  header.id = "an-universal-header"; header.setAttribute("role","banner");
  const brand = document.createElement("span"); brand.className = "an-frame-brand";
  if(html.hasAttribute("data-owner-four-originals")) brand.textContent="ANEIRA";
  else { const mark = document.createElement("img"); mark.src = "/static/luxury/frame/brand.png"; mark.alt = "ANEIRA"; brand.append(mark); }
  const nav = document.createElement("nav"); nav.className="an-frame-navigation"; nav.setAttribute("aria-label","ANEIRA navigation");
  header.append(brand,nav);
  const footer = document.createElement("div"); footer.id = "an-universal-footer"; footer.setAttribute("role","contentinfo"); footer.setAttribute("aria-label","ANEIRA");
  if(!html.hasAttribute("data-owner-four-originals")) { const fLotus = document.createElement("img"); fLotus.src="/static/luxury/frame/lotus.png"; fLotus.alt=""; footer.append(fLotus); }
  function parent() {
    const viaDV = new URLSearchParams(location.search).get("via")==="dv-hub";
    if (family === "achievement") return ["Achievement Center","/achievement-center"];
    if (family === "patterns") return ["Daily Check-In","/dashboard/daily-check-in"];
    if (["reality","acoustic"].includes(family)) return ["Rumination Hub","/rumination-hub"];
    if (family==="rumination" && (document.querySelector("#panel-shuffle:not([hidden])") || document.querySelector("#briefing[open]"))) return ["Rumination Hub","/rumination-hub"];
    if (family==="grief" && (new URLSearchParams(location.search).has("tab") || document.getElementById("gh-approved-home")?.hidden)) return ["Grief Hub","/grief-hub/"];
    if (family==="sessions") {
      if (viaDV) return ["Domestic Violence Hub","/dv-hub/"];
      if (document.body.dataset.sessionsMaster && document.body.dataset.sessionsMaster!=="hub") return ["Sessions Hub","/interactive-journaling"];
    }
    if (family==="dv-affirmations"&&!viaDV) return ["Recovery Studio","/recovery-studio/"];
    if (["dv-goals","assessments","education","reader","education-tool","emotions","assessment","atelier","dv-affirmations"].includes(family) || viaDV) return ["Domestic Violence Hub","/dv-hub/"];
    if (family==="triggered" || family==="ocean") return ["Recovery Studio","/recovery-studio"];
    if (family==="betrayal" && path!=="/betrayal-recovery") return ["Betrayal Recovery","/betrayal-recovery"];
    if (family==="org-form" || family==="organization") return ["Organizations","/organizations"];
    return null;
  }
  const ownerContract=html.hasAttribute("data-owner-four-originals");
  // Preserve the existing contextual link, but keep the 44px global header
  // limited to its approved native Home and My Account actions on mobile.
  const contextNav=document.createElement("nav");contextNav.className="an-context-navigation";contextNav.setAttribute("aria-label","Return to related tool");contextNav.hidden=true;
  let navSignature="";
  function buildNav() {
    const p=parent(), links=[];
    if (member) {
      if(p&&!ownerContract)links.push(p);
      if(family!=="dashboard")links.push(["Home","/dashboard/"]);
      links.push(["My Account","/my-account"]);
    } else {
      if(family!=="public-home")links.push(["Home","/"]);
      links.push(family==="login"?["Create Account","/create-account"]:["Member Sign In","/login"]);
    }
    const sig=JSON.stringify([links,p]);if(sig===navSignature)return;navSignature=sig;
    header.dataset.anNavCount=String(links.length);
    nav.replaceChildren(...links.map(([label,href])=>{
      const a=document.createElement("a");a.href=href;a.textContent=label;return a;
    }));
    if(ownerContract&&member&&p){const a=document.createElement("a");a.href=p[1];a.textContent=p[0];a.setAttribute("data-an-role","secondary");contextNav.replaceChildren(a);contextNav.hidden=false;}else{contextNav.replaceChildren();contextNav.hidden=true;}
  }
  // Use the existing Sessions Hub action, which already checks unsaved drafts.
  // A departure to another route needs the same existing draft protection.
  const protectNavigation=e=>{
    const a=e.target.closest("a[href]");if(!a)return;
    if(family==="sessions"){
      const mode=document.body.dataset.sessionsMaster;
      if(mode && mode!=="hub"){
        if(a.getAttribute("href")==="/interactive-journaling"){
          const old=document.querySelector(mode==="freestyle"?".sm-free-back":".sm-back");
          if(old){e.preventDefault();old.click();return;}
        }
        const entry=document.getElementById("master-entry");
        const reply=document.getElementById("reply");
        if((mode!=="freestyle"&&entry?.value.trim()&&!entry.readOnly)||(mode==="freestyle"&&reply?.value.trim())){
          if(!window.confirm("Leave this unsaved draft?")){e.preventDefault();return;}
        }
      }
    }
    const activeAcoustic=family==="acoustic" && document.getElementById("stopBtn")?.disabled===false;
    const activeBreathing=family==="breathing" && /pause/i.test(document.getElementById("bbBreatheBtn")?.textContent||"");
    const activeSleep=family==="sleep" && /pause/i.test(document.getElementById("sleepPlayBtn")?.textContent||"");
    if((activeAcoustic||activeBreathing||activeSleep)&&!window.confirm("Leave the current session?"))e.preventDefault();
  };nav.addEventListener("click",protectNavigation);contextNav.addEventListener("click",protectNavigation);
  // The approved reference is a 709 x 1536 full-screen composition:
  // [0,214) reserved, [214,1245) functional, [1245,1536) reserved.
  // A normal browser already provides a content viewport. Treat that
  // viewport as the functional region; never estimate browser chrome
  // from screen.height or subtract CSS safe-area insets a second time.
  // Only a genuinely full-canvas presentation maps the reference bands.
  let geometryKey="";
  function geometry(){
    const v=window.visualViewport;
    // Pinch zoom is an accessibility feature, not a new screen geometry.
    // The browser pans the existing layout; do not continuously reflow it.
    const atNaturalScale=!v || Math.abs(v.scale-1)<0.02;
    if(!atNaturalScale && html.dataset.anReady==="1") return;
    const w=v?.width||innerWidth, h=v?.height||innerHeight;
    const top=v?.offsetTop||0;
    const ownerViewport=html.hasAttribute("data-owner-tools")||html.hasAttribute("data-owner-checkin");
    const sw=screen.width||innerWidth, sh=screen.height||innerHeight;
    const screenMatches=Math.abs(sw-innerWidth)<3 && sh>=h-2;
    const portrait=ownerViewport?(w<=709&&h>w):innerWidth<=709 && (screenMatches?sh>=sw:matchMedia("(orientation: portrait)").matches);
    const fullCanvas=portrait && Math.abs(sw-w)<3 && Math.abs(sh-h)<3 &&
      (matchMedia("(display-mode: fullscreen)").matches ||
       matchMedia("(display-mode: standalone)").matches ||
       navigator.standalone===true);
    // The owner-selected artwork pages opt into the browser-managed safe
    // viewport. It already accounts for browser chrome and device cutouts.
    // The legacy reference-canvas reserves remain isolated to other families.
    const topReserve=fullCanvas&&!ownerViewport?h*214/1536:0;
    const bottomReserve=fullCanvas&&!ownerViewport?h*291/1536:0;
    const total=topReserve+bottomReserve;
    const head=Math.max(44,Math.min(88,w*88/709)),foot=Math.max(22,Math.min(44,w*44/709));
    const workspace=Math.max(0,h-total-head-foot);
    // Owner-approved exception: only these two fixed-art families may use
    // a content-only scroller to preserve actual readable hit targets.
    // The original 27px Check-In chips need responsive reflow below 24 CSS px.
    if(family==="checkin"){
      const fullWidth=Math.min(w,709),reflow=27*fullWidth/709<24;
      const ownerArt=html.dataset.ownerCheckin==="20261223";
      html.dataset.anCheckinReflow=!ownerArt&&reflow?"1":"0";
      html.dataset.anCheckinScroll=!ownerArt&&(reflow||840*fullWidth/709+44>workspace+1)?"1":"0";
      const mirrorFull=Math.min(w,820);
      html.dataset.anMirrorScroll=(portrait||workspace*1086/1448<300)&&mirrorFull*1448/1086>workspace+1?"1":"0";
    }
    if(family==="affirmation"){
      const fitted=Math.min(w,workspace*709/1031);
      const full=portrait?Math.min(w,709):Math.min(w,Math.max(fitted,390));
      const needs=(portrait||fitted<300)&&full*1031/709>workspace+1;
      html.dataset.anMachineScroll=needs?"1":"0";
      html.style.setProperty("--an-machine-full-width",full+"px");
    }
    html.style.setProperty("--an-vv-height",h+"px");
    html.style.setProperty("--an-vv-top",top+"px");
    html.style.setProperty("--an-reserve-top",topReserve+"px");
    html.style.setProperty("--an-reserve-bottom",bottomReserve+"px");
    html.style.setProperty("--an-frame-width",w+"px");
    const key=[w,h,topReserve,bottomReserve].map(n=>n.toFixed(2)).join("|");
    const changed=key!==geometryKey;geometryKey=key;
    if(changed&&html.dataset.anReady==="1")window.dispatchEvent(new Event("aneira:workspace-changed"));
  }
  if(!html.hasAttribute("data-owner-four-originals"))geometry();
  buildNav();
  document.body.prepend(header);if(ownerContract&&member)header.after(contextNav);if(!ownerContract)document.body.append(footer);
  html.dataset.anReady="1";
  window.dispatchEvent(new Event("aneira:workspace-changed"));
  let queued=false;
  new MutationObserver(()=>{if(!queued){queued=true;queueMicrotask(()=>{queued=false;retireLegacy();stripRedundantChrome();buildNav();});}}).observe(document.body,{subtree:true,childList:true,attributes:true,attributeFilter:["hidden","data-sessions-master"]});
  if(ownerContract)return;
  window.addEventListener("resize",geometry,{passive:true});
  window.visualViewport?.addEventListener("resize",geometry,{passive:true});
  window.visualViewport?.addEventListener("scroll",geometry,{passive:true});
  window.addEventListener("popstate",buildNav);
  // Static Recovery Studio already uses native catalogue cards. At compact
  // portrait widths, fold the original redundant CTA wording into the
  // card heading's existing anchor, retaining the exact href, accessible
  // action name and original DOM nodes for larger viewports.
  if(family==="recovery-index"){
    const mq=matchMedia("(max-width:430px) and (orientation:portrait)");
    const saved=[];
    let nativeHeight=0,nativeWidth=0;
    function restoreCatalogue(){
      for(const v of saved.splice(0)){
        v.heading.replaceChildren(...v.headingNodes);
        v.marker.replaceWith(v.anchor);
        v.anchor.replaceChildren(...v.anchorNodes);
        if(v.aria===null)v.anchor.removeAttribute("aria-label");
        else v.anchor.setAttribute("aria-label",v.aria);
      }
      delete html.dataset.anRecoveryCompact;
    }
    function compactCatalogue(){
      if(!mq.matches){restoreCatalogue();return;}
      if(html.dataset.anRecoveryCompact==="1"){
        if(Math.abs(document.body.clientWidth-nativeWidth)>1)restoreCatalogue();
        else if(document.body.clientHeight>=nativeHeight-1){restoreCatalogue();return;}
        else return;
      }
      // Do not introduce this condensed presentation if native content
      // already fits its correctly measured available workspace.
      nativeHeight=document.body.scrollHeight;nativeWidth=document.body.clientWidth;
      if(nativeHeight<=document.body.clientHeight+1)return;
      const cards=[...document.querySelectorAll('main.shell>.grid>.card,main.shell>section[aria-label="Immediate emotional support"]')];
      if(cards.length!==4)return;
      for(const card of cards){
        const heading=card.querySelector("h2"), anchor=card.querySelector("a[href]");
        if(!heading||!anchor){restoreCatalogue();return;}
        const title=heading.textContent.trim(),action=anchor.textContent.trim();
        const marker=document.createComment("Original catalogue action position");
        anchor.before(marker);
        saved.push({heading,anchor,marker,headingNodes:[...heading.childNodes],anchorNodes:[...anchor.childNodes],aria:anchor.getAttribute("aria-label")});
        if(!anchor.hasAttribute("aria-label"))anchor.setAttribute("aria-label",action);
        anchor.textContent=title;
        heading.replaceChildren(anchor);
      }
      html.dataset.anRecoveryCompact="1";
    }
    let pending=false;
    function requestCatalogueMeasure(){
      if(pending)return;
      pending=true;requestAnimationFrame(()=>{pending=false;compactCatalogue();});
    }
    compactCatalogue();
    requestCatalogueMeasure();
    mq.addEventListener?.("change",requestCatalogueMeasure);
    window.addEventListener("aneira:workspace-changed",requestCatalogueMeasure);
    window.addEventListener("load",requestCatalogueMeasure,{once:true});
    document.fonts?.ready.then(requestCatalogueMeasure);
    const shell=document.querySelector("main.shell");
    if(shell && "ResizeObserver" in window)new ResizeObserver(requestCatalogueMeasure).observe(shell);
  }
  // At very short portrait widths, compose the existing Dashboard
  // sections in parallel. Keep the exact anchors, descriptions, native
  // streak value and live affirmation; restore their original positions
  // whenever the short-portrait layout no longer applies.
  if(family==="dashboard"){
    const mq=matchMedia("(max-width:359px) and (max-height:700px) and (orientation:portrait)");
    const home=document.querySelector(".mh-exact-home");
    const daily=home?.querySelector('nav[aria-label="Daily Tools"]'),core=home?.querySelector("nav#tools"),
      hubs=home?.querySelector("nav#hubs"),plaque=home?.querySelector(".mh-extract-affirmation"),
      streak=home?.querySelector("a[data-home-streak]"),count=home?.querySelector(".mh-exact-count"),
      rumination=home?.querySelector('[data-home-tool="rumination"]');
    if(home&&daily&&core&&hubs&&plaque&&streak&&count&&rumination){
      const nodes=[daily,core,hubs,plaque,streak,count,rumination], markers=new Map();
      const left=document.createElement("div"),right=document.createElement("div");
      left.className="an-home-left";right.className="an-home-right";
      const oldId=rumination.getAttribute("id"),oldOwns=core.getAttribute("aria-owns");
      let queued=false;
      function measureHome(){
        if(html.dataset.anShortHome!=="1")return;
        // Allocate width to the original copy by its rendered intrinsic
        // height. This does not change font size or hide any text.
        let best=Infinity,selected=48;
        for(const ratio of [44,45,46,47,48,49,50,51,52]){
          home.style.setProperty("--an-short-left",ratio+"%");
          const height=home.getBoundingClientRect().height;
          if(height<best){best=height;selected=ratio;}
        }
        home.style.setProperty("--an-short-left",selected+"%");
      }
      function requestHomeMeasure(){
        if(queued)return;
        queued=true;requestAnimationFrame(()=>{queued=false;measureHome();});
      }
      function compactHome(){
        if(mq.matches){
          if(html.dataset.anShortHome==="1"){requestHomeMeasure();return;}
          for(const node of nodes){const marker=document.createComment("Original Dashboard presentation position");node.before(marker);markers.set(node,marker);}
          home.append(left,right);
          left.append(streak,count,daily,hubs);right.append(plaque,core);home.append(rumination);
          if(!oldId)rumination.id="an-short-home-rumination";
          core.setAttribute("aria-owns",[oldOwns,rumination.id].filter(Boolean).join(" "));
          html.dataset.anShortHome="1";
          measureHome();requestHomeMeasure();
        }else if(html.dataset.anShortHome==="1"){
          for(const node of nodes)markers.get(node)?.replaceWith(node);
          markers.clear();left.remove();right.remove();
          if(oldId===null)rumination.removeAttribute("id");else rumination.id=oldId;
          if(oldOwns===null)core.removeAttribute("aria-owns");else core.setAttribute("aria-owns",oldOwns);
          home.style.removeProperty("--an-short-left");delete html.dataset.anShortHome;
        }
      }
      compactHome();
      mq.addEventListener?.("change",compactHome);
      window.addEventListener("aneira:workspace-changed",requestHomeMeasure);
      document.fonts?.ready.then(requestHomeMeasure);
      const affirmation=plaque.querySelector("#am-affirmation");
      if(affirmation)new MutationObserver(requestHomeMeasure).observe(affirmation,{subtree:true,childList:true,characterData:true});
    }
  }
  // Recompose the native Achievement landing at very narrow widths.
  // Move only its existing explanatory paragraph; preserve the original
  // node and DOM placement on wider screens, without touching the form.
  if(family==="achievement-home"){
    const mq=matchMedia("(max-width:359px) and (orientation:portrait)");
    const home=document.querySelector("#home.ac-v2");
    const copy=home?.querySelector(".ac-workspace-copy p"),hero=home?.querySelector(".ac-hero");
    if(copy && hero){
      const position=document.createComment("Original workspace description position");
      copy.before(position);
      function compactAchievement(){
        if(mq.matches){
          if(html.dataset.anAchievementCompact==="1")return;
          copy.setAttribute("data-an-workspace-copy","");
          hero.append(copy);
          html.dataset.anAchievementCompact="1";
        }else if(html.dataset.anAchievementCompact==="1"){
          position.after(copy);
          copy.removeAttribute("data-an-workspace-copy");
          delete html.dataset.anAchievementCompact;
        }
      }
      compactAchievement();
      mq.addEventListener?.("change",compactAchievement);
    }
  }
  const mirror=document.getElementById("result");
  if(family==="checkin"&&mirror){
    new MutationObserver(()=>{
      if(!mirror.hidden&&html.dataset.anMirrorScroll==="1")document.body.scrollTop=0;
    }).observe(mirror,{attributes:true,attributeFilter:["hidden"]});
  }
  const machine=document.getElementById("am-v2");
  if(family==="affirmation"&&machine){
    new MutationObserver(()=>{
      if(html.dataset.anMachineScroll==="1")document.body.scrollTop=0;
    }).observe(machine,{attributes:true,attributeFilter:["data-state"]});
  }
})();
