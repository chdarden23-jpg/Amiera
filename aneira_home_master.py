"""Presentation-only installation of the owner-approved ANEIRA Member Home master."""
from __future__ import annotations
from collections import Counter
from html import escape
from pathlib import Path
import re

ART = (
    ("header", (0, 0, 1024, 103)),
    ("plaque", (0, 103, 1024, 416)),
    ("daily-left", (0, 416, 414, 659)),
    ("jewel", (414, 416, 617, 659)),
    ("daily-right", (617, 416, 1024, 659)),
    ("patterns", (0, 659, 1024, 740)),
    ("core", (0, 740, 542, 1408)),
    ("hubs-lotus", (542, 740, 1024, 1408)),
    ("activity-progress", (0, 1408, 1024, 1536)),
)
LINKS = (
    ("brand", (77,7,441,87), "/dashboard/", "ANEIRA member home"),
    ("account", (792,15,997,75), "/membership/", "My Account"),
    ("daily-checkin", (43,466,406,554), "/dashboard/daily-check-in", "Daily Check-In"),
    ("daily-routines", (620,462,987,555), "/daily-routines", "Daily Routines and Check Offs"),
    ("goals", (39,557,413,656), "/goals", "My Goals & Progress"),
    ("daily-reflection", (619,558,988,655), "/daily-reflections", "Daily Reflection Diary"),
    ("patterns", (288,659,735,736), "/dashboard/check-in-patterns", "Pattern Tracking"),
    ("breathing", (40,805,286,930), "/breathing", "Breathing Bubble"),
    ("sleep", (291,805,531,932), "/sleep-suite", "Sleep Suite / Soundscapes"),
    ("affirmations", (39,934,286,1048), "/affirmations", "Affirmations"),
    ("sessions", (288,933,534,1156), "/interactive-journaling", "Sessions Hub: Interactive Journaling, Freestyle, Guided, Gratitude"),
    ("rumination", (38,1049,289,1242), "/rumination", "Rumination Hub: Cognitive Shuffle and Guided Reflection"),
    ("emotion-logic", (292,1158,536,1293), "/emotion-vs-logic", "Emotion vs. Logic: True Reality Check"),
    ("disengagement", (41,1244,291,1373), "/disengagement-chamber", "Disengagement Chamber"),
    ("grief", (548,804,774,940), "/grief-hub/", "Grief Hub"),
    ("dv", (777,804,986,940), "/dv-hub/", "Domestic Violence Hub"),
)

def _box(rect):
    x,y,r,b=rect
    return f"left:{x/1024:.12%};top:{y/1536:.12%};width:{(r-x)/1024:.12%};height:{(b-y)/1536:.12%}"

def _link(entry):
    key,rect,url,name=entry
    return f'<a class="am-master-link" data-master-link="{key}" style="{_box(rect)}" href="{url}"><span class="am-master-sr">{escape(name)}</span></a>'

def _replace_presentation(html):
    top=re.search(r'<header class="am-topbar">.*?</header>',html,re.S)
    start=html.index('<section class="am-panel am-affirmation-top am-crown-affirmation"')
    end=html.index('<div class="am-bottom-grid">',start)
    section=html[start:end]
    if top is None: raise RuntimeError("Expected ANEIRA member header")
    old_links=Counter(re.findall(r'<a\b[^>]*\bhref="([^"]+)"',top.group()+section))
    expected=Counter(link[2] for link in LINKS)
    expected["/dashboard/daily-check-in"]+=1
    if old_links != expected:raise RuntimeError("Member-home routes changed; do not substitute")
    affirmation=re.search(r'<div id="am-affirmation" class="am-affirmation" aria-live="polite">.*?</div>',section,re.S)
    streak=re.search(r'<strong id="am-checkin-streak-count" aria-live="polite">.*?</strong>',section,re.S)
    if not (affirmation and streak):raise RuntimeError("Missing existing live member-home fields")
    art=''.join(f'<img class="am-master-art" alt="" decoding="async" draggable="false" style="{_box(rect)}" src="/static/member-home/master/{key}.webp">' for key,rect in ART)
    stage=(
        '<div class="am-master-stage" data-approved-home-master="20261216">'
        +art
        +'<header class="am-master-header" aria-label="Member header">'+''.join(map(_link,LINKS[:2]))+'</header>'
        +'<section class="am-master-affirmation" aria-labelledby="am-affirmation-title"><div class="am-daily-content">'
        +'<h2 id="am-affirmation-title" class="am-master-sr">Your Daily Affirmation</h2>'
        +affirmation.group()+'</div></section>'
        +'<nav class="am-master-daily" aria-labelledby="am-daily-tools-title">'
        +'<h3 id="am-daily-tools-title" class="am-master-sr">Daily Tools</h3>'
        +''.join(map(_link, LINKS[2:4]))
        +f'<a class="am-master-link am-master-streak" style="{_box((420,397,612,662))}" href="/dashboard/daily-check-in" aria-label="Check-In Streak">'
        +streak.group()+'</a>'+''.join(map(_link,LINKS[4:7]))+'</nav>'
        +'<section id="tools" aria-label="Core Tools">'+''.join(map(_link,LINKS[7:14]))+'</section>'
        +'<section id="hubs" aria-label="Specialized Support Hubs">'+''.join(map(_link,LINKS[14:]))+'</section>'
        +'</div>'
    )
    result=html[:start]+stage+html[end:]
    result=result[:top.start()]+result[top.end():]
    result,n=re.subn(r'(/dashboard/member_home\.css)(?:\?[^"]*)?',r'\1?v=approved-master-20261216',result,count=1)
    if n!=1 or Counter(re.findall(r'\bid="([^"]+)"',html))!=Counter(re.findall(r'\bid="([^"]+)"',result)):
        raise RuntimeError("Approved visual overlay would alter live identifiers")
    return result


# Color only the interiors of the fourteen existing tool buttons. Keep the
# actual glyphs, ornaments, gold borders and original raster files intact.
TOOL_SURFACE_JS = r"""
(function () {
  'use strict';
  const stage = document.querySelector('.am-master-stage[data-approved-home-master="20261216"]');
  if (!stage) return;
  const groups = {
    'daily-left': [0,416,[[55,478,397,543,32,0,[[489,527]]],[50,568,400,644,36,0,[[579,626]]]]],
    'daily-right': [617,416,[[633,475,975,542,32,0,[[477,537]]],[631,568,975,644,36,0,[[575,635]]]]],
    'patterns': [0,659,[[298,669,725,725,27,0,[[670,710]]]]],
    'core': [0,740,[
      [50,815,274,922,25,1,[[817,890]]],
      [301,814,520,920,25,1,[[815,888]]],
      [50,943,274,1035,25,1,[[959,1000]]],
      [301,942,522,1145,24,1,[[944,982],[1014,1040],[1045,1073],[1076,1104],[1107,1138]],[944,982]],
      [50,1060,276,1230,25,1,[[1061,1131],[1154,1189],[1190,1221]],[1061,1131]],
      [301,1169,522,1281,23,1,[[1170,1210],[1236,1270]]],
      [51,1256,282,1360,25,1,[[1259,1335]]]
    ]],
    'hubs-lotus': [542,740,[[560,815,762,928,25,2,[[838,879]]],[787,815,977,929,25,2,[[817,916]]]]]
  };
  const low = [[239,190,192],[227,167,175],[203,134,160]];
  const high = [[255,250,232],[253,232,218],[243,208,202]];
  const ink = [66,15,64];
  const clamp = (x) => Math.max(0,Math.min(1,x));
  const inSpan = (y,span) => span && y>=span[0] && y<=span[1];
  function paint(img, group) {
    if (!img.naturalWidth || img.dataset.surfacePainted) return;
    const [ox,oy,rects] = group;
    const canvas = document.createElement('canvas');
    canvas.width = img.naturalWidth;
    canvas.height = img.naturalHeight;
    const ctx = canvas.getContext('2d',{willReadFrequently:true});
    if (!ctx) return;
    ctx.drawImage(img,0,0);
    const frame = ctx.getImageData(0,0,canvas.width,canvas.height);
    const d = frame.data;
    for (const [x,y,X,Y,rad,t,spans,gspan] of rects) {
      const w=X-x,h=Y-y;
      for (let j=0;j<h;j++) for (let i=0;i<w;i++) {
        const px=x-ox+i,py=y-oy+j;
        if (px<0 || py<0 || px>=canvas.width || py>=canvas.height) continue;
        const qx=Math.max(rad-i,i-(w-1-rad),0);
        const qy=Math.max(rad-j,j-(h-1-rad),0);
        const mask=clamp((rad-Math.hypot(qx,qy))/1.5);
        if (!mask) continue;
        const k=(py*canvas.width+px)*4,r=d[k],g=d[k+1],b=d[k+2];
        const u=i/(w-1),v=j/(h-1);
        const lum=clamp((Math.max(r,b)-35)/175);
        const light=clamp(.15+.48*lum+.30*(1-v)+.12*(1-u));
        const title=inSpan(y+j,gspan);
        const text=spans.some(span=>inSpan(y+j,span));
        const gold=title?0:clamp((g-b-8)/58)*clamp((r-105)/85)*.78;
        const goldcolor=[Math.min(255,r+24),Math.min(255,g+30),Math.min(255,b+45)];
        const white=clamp((g-83)/120)*clamp((b-60)/100)*clamp((g/(r+1)-.40)/.35);
        const goldink=title?clamp((g-70)/125)*clamp((r-95)/110):0;
        const alpha=text?clamp(Math.max(white,goldink)*1.28):0;
        for(let c=0;c<3;c++){
          const surface=(low[t][c]+(high[t][c]-low[t][c])*light)*(1-gold)+goldcolor[c]*gold;
          const next=surface*(1-alpha)+ink[c]*alpha;
          d[k+c]=d[k+c]*(1-mask)+next*mask;
        }
      }
    }
    ctx.putImageData(frame,0,0);
    // Render the recolored pixels in the same existing image geometry, without
    // modifying the asset file, link, button label or any other DOM element.
    canvas.className=img.className;
    canvas.style.cssText=img.style.cssText;
    canvas.setAttribute('aria-hidden','true');
    canvas.dataset.surfacePainted='1';
    img.replaceWith(canvas);
  }
  for(const [key,group] of Object.entries(groups)){
    const img=stage.querySelector('img.am-master-art[src$="/'+key+'.webp"]');
    if (!img) continue;
    const apply=()=>{try{paint(img,group);}catch(error){console.error('ANEIRA tool surface:',key,error);}};
    if(img.complete && img.naturalWidth) apply();
    else img.addEventListener('load',apply,{once:true});
  }
})();
"""

TOOL_SURFACE_CSS = r"""
/* ANEIRA_TOOL_SURFACE_20261216: preserve canvas dimensions and lower spacing. */
.aneira-member-home .am-master-stage canvas.am-master-art {
  pointer-events:none; object-fit:fill; max-width:none!important;
}
html:not([data-aneira-account-view]) .aneira-member-home .am-lower-master {
  padding-top:12px;
}
"""

def install_home_master(root: Path):
    source=Path(__file__).with_name("static")/"member-home"/"master"
    target=Path(root)/"static"/"member-home"/"master"
    target.mkdir(parents=True,exist_ok=True)
    for key,_ in ART:
        name=key+".webp"
        (target/name).write_bytes((source/name).read_bytes())
    html_path=Path(root)/"dashboard"/"index.html"
    css_path=Path(root)/"dashboard"/"member_home.css"
    html=html_path.read_text(encoding="utf-8")
    css=css_path.read_text(encoding="utf-8")
    new=html if 'data-approved-home-master="20261216"' in html else _replace_presentation(html)
    script = '<script defer src="/static/member-home/master/tool-surfaces.js"></script>'
    if script not in new:
        if new.count('</head>') != 1:
            raise RuntimeError("ANEIRA tool surfaces: unexpected head")
        new = new.replace('</head>', script + '</head>', 1)
    (target / "tool-surfaces.js").write_text(TOOL_SURFACE_JS, encoding="utf-8")
    if new!=html:html_path.write_text(new,encoding="utf-8")
    if "ANEIRA_APPROVED_ART_MASTER_20261216" not in css:
        css = css.rstrip()+"\n"+(source/"approved.css").read_text(encoding="utf-8")
    if "ANEIRA_TOOL_SURFACE_20261216" not in css:
        css = css.rstrip()+"\n"+TOOL_SURFACE_CSS
    if css != css_path.read_text(encoding="utf-8"):
        css_path.write_text(css,encoding="utf-8")
    # Install the approved lower artwork after the unchanged upper presentation.
    from aneira_home_lower_master import install_home_lower_master
    install_home_lower_master(Path(root))
