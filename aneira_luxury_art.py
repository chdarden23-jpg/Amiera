"""Generate theme-specific decorative artwork derivatives; originals remain
byte-identical. The allowlist preserves the Breathing Bubble, Cognitive Shuffle,
SleepScapes and the Reality Check portrait. Explicitly authorized Grief, DV and
Affirmation Machine and separate Reality Check ornamental chromatic derivatives leave the source art immutable.
No geometry or alpha changes. All generated assets are static and contain no
member data. Color conversion preserves gold, neutral and photographic skin
hues; it is not a universal filter on the application or on live controls."""
from pathlib import Path
import logging
import base64
import io
import zipfile
import numpy as np
from PIL import Image

LOG=logging.getLogger(__name__)
HERE=Path(__file__).resolve().parent
THEMES={"botanical":(151/360,.68),"amethyst":(278/360,.72),"charcoal":(0,0.0),"burgundy":(344/360,.88)}
EXTS={".webp",".jpg",".jpeg",".png"}
# Measured form boundaries excluding the separate baked navigation/footer.
CHECKIN_FRAME_FORM_BOUNDS={"rose":(394,1228),"sapphire":(369,1209)}
def transform(src, dest, theme, keep_rect=None):
    with Image.open(src) as image:
        rgba=image.convert("RGBA")
        hsv=np.asarray(rgba.convert("RGB").convert("HSV"),dtype=np.float32)/255
        h,s,v=hsv[:,:,0],hsv[:,:,1],hsv[:,:,2]
        # Smooth circular gold protection and luminance-preserving RGB blend.
        # No hard hue boundaries: these caused posterization on peach paper.
        # Pale paper approaches warm ivory, never pastel green or lavender.
        def smooth(x):
            x=np.clip(x,0,1)
            return x*x*(3-2*x)
        gold_distance=np.abs((h-42/360+.5)%1-.5)*360
        gold=np.exp(-.5*(gold_distance/13)**2)*smooth((s-.22)/.25)
        chroma=smooth((s-.025)/.15)
        strength=chroma*(1-gold)
        target,saturation=THEMES[theme]
        original_rgb=np.asarray(rgba.convert("RGB"),dtype=np.float32)/255
        mapped=np.stack([np.full_like(h,target),np.minimum(s,saturation),v],axis=-1)
        themed=np.asarray(Image.fromarray(np.round(mapped*255).astype("uint8"),"HSV").convert("RGB"),dtype=np.float32)/255
        pale=smooth((v-.65)/.25)*smooth((.62-s)/.4)*(1-gold)
        ivory=np.stack([v,v*.988,v*.966],axis=-1)
        mixed=original_rgb*(1-strength[...,None])+themed*strength[...,None]
        mixed=mixed*(1-pale[...,None])+ivory*pale[...,None]
        rgb=Image.fromarray(np.round(np.clip(mixed,0,1)*255).astype("uint8"),"RGB")
        if keep_rect:
            w,hh=rgba.size
            rect=tuple(round(n*d) for n,d in zip(keep_rect,(w,hh,w,hh)))
            rgb.paste(rgba.convert("RGB").crop(rect),rect)
        rgb.putalpha(rgba.getchannel("A"))
        dest.parent.mkdir(parents=True,exist_ok=True)
        rgb.save(dest,format="WEBP",lossless=True,method=2)

def build_art(root,target):
    root=Path(root);target=Path(target)
    assets={}
    def add(key,src,keep=None):
        src=Path(src)
        if src.is_file() and src.suffix.lower() in EXTS:
            assets[key]=(src,keep)
        else:LOG.warning("Luxury decorative asset unavailable: %s",key)
    # Only owner-authorized, non-immersive brand assets.
    # Reuse the original routine icons at their intrinsic dimensions.
    routine_source=HERE/"aneira_routines_design_assets.base64.txt"
    if routine_source.is_file():
        with zipfile.ZipFile(io.BytesIO(base64.b64decode(routine_source.read_text().strip(),validate=True))) as archive:
            for name in ("manage","template","history"):
                filename=f"aneira_routine_{name}.webp"
                if filename in archive.namelist():
                    src=target/"source-routine"/filename
                    src.parent.mkdir(parents=True,exist_ok=True)
                    src.write_bytes(archive.read(filename))
                    add("routine-"+name,src)
    add("home-reference-card",HERE/"luxury_ui"/"reference-home-card.webp")
    add("home-reference-banner",HERE/"luxury_ui"/"reference-home-banner.webp")
    home=HERE/"static/member-home/garamond-master"
    for sub in ("exact","pieces"):
        for f in (home/sub).iterdir():
            if f.suffix.lower() in EXTS and f.stem not in ("grief","dv","reflection","chamber"):
                add("home-"+sub+"-"+f.stem,f)
    for f in (root/"static/member-home/garamond-master/exact").glob("*-edge-*.png"):
        add("home-exact-"+f.stem,f)
    for f in (HERE/"achievement_center_ui").iterdir():
        if f.suffix.lower() in EXTS and f.name.startswith(("achievement-home-","my-current-goals-","approved-reference")):
            add("ac-"+f.stem,f)
    for f in (HERE/"sessions_master").iterdir():
        if f.suffix.lower() in EXTS:
            keep=(.05,.30,.28,.98) if f.name=="free-top.webp" else None
            add("sessions-"+f.stem,f,keep)
    for f in (HERE/"static/patterns-checkin").iterdir():
        if f.suffix.lower() in EXTS:add("patterns-"+f.stem,f)
    for f in (root/"static/checkin-themes").glob("*"):
        if f.suffix.lower() in EXTS:add("checkin-"+f.stem,f)
    # Older fallback check-in form, if installed, remains geometrically intact.
    for f in (HERE/"static/checkin-master").glob("*"):
        if f.suffix.lower() in EXTS:add("checkin-old-"+f.stem,f)
    # The existing installer assembles the approved Mirror tiles losslessly.
    # Theme the assembled result surface, never the original tiles or live text.
    add("checkin-mirror-complete",root/"static/checkin-master/mirror-complete.png")
    for f in (root/"dashboard/aneira_luxe_assets").glob("*"):
        if f.name in ("approved-cover.jpg","approved-open-book.jpg","cover.webp","index.webp"):
            add("diary-"+f.stem,f)
    for f in (HERE/"org_access_ui").glob("*"):
        if f.suffix.lower() in EXTS:add("org-"+f.stem,f)
    # Emotion vs. Logic uses separate original ornament, writing frame and
    # action-art files. Recolor only those theme-dependent files; the original
    # portrait and its surrounding painted scene remain completely untouched.
    for name in ("title","input","button"):
        add("reality-"+name, HERE/"static"/"reality-master"/(name+".webp"))
    # The owner's universal-theme mandate supersedes the original DV/Grief
    # exclusions. Keep approved originals immutable; chromatic derivatives
    # retain their dimensions, alpha, gold detailing and measured hotspots.
    add("dv-home-approved", HERE/"dv_exact_ui"/"approved.png")
    add("grief-home-approved", HERE/"grief_home_ui"/"approved.png")
    for stage in range(1,6):
        add("affirmation-stage-"+str(stage),root/"static"/"affirmation-machine-v2"/(str(stage)+".png"))
    # Daily Check-In's Home and Account are baked into the approved image.
    # Remove only their recorded button rectangles in a derivative, retaining
    # the central Change Color control and every other original source pixel.
    from aneira_checkin_appearances import ASSETS,LAYOUT,_patch,placement_rectangles,_rect_css
    for appearance,(filename,_,_,_) in ASSETS.items():
        original=HERE/"static"/"checkin-themes"/filename
        dst=target/"source-checkin"/(appearance+".png")
        dst.parent.mkdir(parents=True,exist_ok=True)
        with Image.open(original) as src:
            cropped=src.convert("RGB")
            for rect in (LAYOUT[appearance]["header"][0],LAYOUT[appearance]["header"][2]):
                cropped.paste(_patch(cropped,rect),(rect[0],rect[1]))
            cropped.save(dst)
            # With the owner's short-screen exception, the same original
            # form is allowed to reflow. Retain the actual title/base/stone
            # rails and panel rims as measured source crops, not new art.
            pieces=(
                {"title":(0,394,709,552),"base":(0,1160,709,1228),
                 "rail-left":(0,602,82,638),"rail-right":(627,602,709,638),
                 "rim":(83,596,369,879)}
                if appearance=="rose" else
                {"title":(0,369,709,531),"base":(0,1145,709,1209),
                 "rail-left":(0,581,82,617),"rail-right":(627,581,709,617),
                 "rim":(83,574,369,858)}
            )
            for name,rect in pieces.items():
                piece=dst.with_name(appearance+"-"+name+".png")
                src.crop(rect).save(piece)
                add("checkin-reflow-"+appearance+"-"+name,piece)
        add("checkin-frame-"+appearance,dst)
    rules=[]
    for theme in THEMES:
        lines=[]
        for key,(src,keep) in assets.items():
            dest=target/"art"/theme/(key+".webp")
            if key=="home-reference-banner" or (key=="home-reference-card" and theme=="amethyst"):
                dest.parent.mkdir(parents=True,exist_ok=True)
                dest.write_bytes(src.read_bytes())
            elif theme=="burgundy" and key not in ("dv-home-approved","grief-home-approved") and keep is None:
                from aneira_authorized_palette import burgundy_derivative
                burgundy_derivative(src,dest)
            else:
                transform(src,dest,"amethyst" if theme=="burgundy" and key in ("dv-home-approved","grief-home-approved") else theme,keep)
            lines.append(f"--art-{key}:url('/static/luxury/art/{theme}/{key}.webp');")
        rules.append(f'html[data-aneira-theme="{theme}"]{{'+''.join(lines)+'}')
    def selector(sel,props):
        rules.append(sel+"{"+props+"}")
    def var(key):return f"var(--art-{key})"
    scope='html:is([data-aneira-theme="botanical"],[data-aneira-theme="amethyst"],[data-aneira-theme="charcoal"],[data-aneira-theme="burgundy"]) '
    for name,sel in (("manage",".ar-manage-icon"),("template",".ar-template-icon"),("history",".ar-history-icon")):
        if "routine-"+name in assets:
            selector(scope+"body.aneira-routines-luxe "+sel,f'background-image:{var("routine-"+name)}!important')
    # Select only exact decorative elements, never parent filters that would
    # change text, controls, animations or other interactive descendants.
    for key in ("header","affirmation","daily-heading","core-heading","support-heading","lotus"):
        if "home-exact-"+key in assets:
            selector(scope+f'.mh-extract-{key} .mh-mobile-band',f'content:{var("home-exact-"+key)}!important')
        for side in ("left","right"):
            k="home-exact-"+key+"-edge-"+side
            if k in assets:selector(scope+f'.mh-extract-{key}',f'--mh-{side}:{var(k)}')
    for key in ("daily","core-first","core-second","core-third","support"):
        k="home-exact-mobile-bg-"+key
        if k in assets:selector(scope+f'.mh-extract-{key}',f'background-image:{var(k)}!important')
    for key in ("checkin","checkoff","achievement","breathing","sleep","affirmations","sessions","rumination"):
        k="home-pieces-"+key
        if k in assets:selector(scope+f'.mh-exact-home [data-home-tool="{key}"]',f'--mh-surface:{var(k)}')
    if "home-pieces-medallion" in assets:selector(scope+'.mh-mobile-medal',f'content:{var("home-pieces-medallion")}!important')
    selector(scope+'.mh-exact-home', 'background:var(--an-canvas)!important')
    selector(scope+'.mh-exact-home .mh-exact-artwork',f'content:{var("home-exact-composition")}!important')
    for name in ("achievement-home-approved","approved-reference","my-current-goals-master"):
        k="ac-"+name
        if k in assets:selector(scope+f'img[src*="{name}.webp"]',f'content:{var(k)}!important')
    if "ac-achievement-home-approved" in assets:
        selector(scope+'#home.ac-v2',f'--ac-art:{var("ac-achievement-home-approved")}')
    for name,sel in (("intro",".ac-intro"),("input",".ac-input-band"),("workspace",".ac-workspace-copy")):
        k="ac-achievement-home-"+name
        if k in assets:selector(scope+'#home.ac-v2 '+sel,f'background-image:{var(k)}!important')
    for name,sel in (("input",".ac-input-band"),("submit",".ac-submit-band"),("row1",".ac-row1"),("row2",".ac-row2"),("row3",".ac-row3")):
        k="ac-achievement-home-"+name
        if k in assets:selector(scope+'#home.ac-v2 '+sel,f'--ac-band:{var(k)}')
    for name,sel in (("edge",".achievement-shell"),("fill",".lg-fill"),("pill",".lg-tab-pill"),("collapsed",".lg-more-item"),("empty-surface",".lg-empty"),("track",".lg-track"),("fields",".lg-fields"),("no-link",".lg-no-link")):
        k="ac-my-current-goals-"+name
        if k in assets:selector(scope+'body.ac-locked-goals '+sel,f'background-image:{var(k)}!important')
    if "ac-my-current-goals-master" in assets:selector(scope+'.ac-engine-flourish',f'background-image:{var("ac-my-current-goals-master")}!important')
    for mode in ("free","guided","gratitude"):
        for part in ("top","foot"):
            k=f"sessions-{mode}-{part}"
            if k in assets:selector(scope+f'.sm-{mode}-{part}',f'--asset:{var(k)};background-image:{var(k)}!important')
        for part,sel in (("paper",".sm-free-paper" if mode=="free" else ".sm-prompt-paper"),("prompt",".sm-prompt-panel")):
            k=f"sessions-{mode}-{part}"
            state="freestyle" if mode=="free" else mode
            if k in assets:selector(scope+f'body[data-sessions-master="{state}"] '+sel,f'--asset:{var(k)};background-image:{var(k)}!important')
    if "sessions-hub" in assets:selector(scope+'.sm-hub-hero img',f'content:{var("sessions-hub")}!important')
    for mode in ("rose","sapphire"):
        base=scope.strip()+f'[data-dc-appearance="{mode}"]'
        k=f"checkin-approved-{mode}-gold"
        controls=f"checkin-{mode}-controls"
        if k in assets and controls in assets:
            selector(base+' :is(.dc-pad-top,.dc-pad-bottom)',f'background-image:{var(k)}!important')
            selector(base+' #dc-locked .dc-master',f'background-image:{var(controls)},{var(k)}!important')
        for part,token in (("track","track"),("fill","fill"),("thumb","thumb"),("selected","selected"),("unselected","inactive")):
            k=f"checkin-{mode}-{part}"
            if k in assets:selector(base+' #dc-locked',f'--dc-{token}:{var(k)}')
        k=f"checkin-{mode}-selector"
        if k in assets:selector(scope+f'.dc-option[data-color="{mode}"]',f'background-image:{var(k)}!important')
    if "checkin-old-daily-check-in-original" in assets:
        selector(scope+'img.dc-master',f'content:{var("checkin-old-daily-check-in-original")}!important')
    if "checkin-mirror-complete" in assets:
        selector(scope+'#result .ack-mirror-art img',f'content:{var("checkin-mirror-complete")}!important')
    for name,sel in (("cover","#diary-cover-stage"),("open-book","#diary-choice")):
        k="diary-approved-"+name
        if k in assets:
            selector(scope+'body.aneira-luxe-diary '+sel,f'--art-image:{var(k)}')
    if "diary-cover" in assets:
        selector(scope+'body.aneira-luxe-diary .diary-cover',f'background-image:{var("diary-cover")}!important')
    if "diary-index" in assets:
        selector(scope+'body.aneira-luxe-diary .diary-index-leaf',f'background-image:{var("diary-index")}!important')
    for name,pseudo in (("top","before"),("bottom","after")):
        k="patterns-"+name
        if k in assets:selector(scope+f'body.pattern-luxe main::{pseudo}',f'background-image:{var(k)}!important')
    for name in ("overview","tools","licensing"):
        k="org-"+name
        if k in assets:selector(scope+f'.org-master img[src*="/{name}."]',f'content:{var(k)}!important')
    for name in ("title","button"):
        k="reality-"+name
        if k in assets:selector(scope+f'.rc-master img[src*="reality-master-{name}.webp"]',f'content:{var(k)}!important')
    if "reality-input" in assets:
        selector(scope+'.rc-master .rc-writing-panel',f'border-image-source:{var("reality-input")}!important')
    if "dv-home-approved" in assets:
        selector(scope+'#dv-approved-mobile .dv-x-art img',f'content:{var("dv-home-approved")}!important')
    if "grief-home-approved" in assets:
        selector(scope+'#gh-approved-home .gh-art img',f'content:{var("grief-home-approved")}!important')
    for stage in range(1,6):
        key="affirmation-stage-"+str(stage)
        if key in assets:
            selector(scope+f'#am-v2[data-state="{stage}"] .am-v2-board::before',f'background-image:{var(key)}!important')
    for appearance in ("rose","sapphire"):
        key="checkin-frame-"+appearance
        controls="checkin-"+appearance+"-controls"
        if key in assets and controls in assets:
            selector(scope.strip()+f'[data-dc-appearance="{appearance}"] #dc-locked .dc-master',
                     f'background-image:{var(controls)},{var(key)}!important')
    # The original source contains complete legacy navigation and footer
    # bands. Clip those bands in the decorative background only, and remap
    # the identical live controls to the remaining original form pixels.
    # The independent Change Color button retains its existing handler.
    for appearance,(first,last) in CHECKIN_FRAME_FORM_BOUNDS.items():
        _,_,old_first,old_last=ASSETS[appearance]
        span=last-first
        old_span=old_last-old_first
        base=scope.strip()+f'[data-an-ready="1"][data-dc-appearance="{appearance}"]'
        selector(base,f'--an-dc-span:{span};--an-dc-original-first:{first}')
        selector(base+' #dc-locked .dc-master',
                 f'background-image:{var("checkin-"+appearance+"-controls")},{var("checkin-frame-"+appearance)}!important;'
                 f'background-size:100% {100*old_span/span:.8f}%,100% {100*1536/span:.8f}%!important;'
                 f'background-position:center {100*(first-old_first)/(old_span-span):.8f}%,center {100*first/(1536-span):.8f}%!important')
        for sel,rect in placement_rectangles(appearance):
            if sel in (".app-back","#dc-account","#dc-change"):
                continue
            selector(base+" #dc-locked "+sel,_rect_css(rect,first,last))
        selector(base+' #dc-locked #dc-change',f'background-image:{var("checkin-"+appearance+"-selector")}!important')
        for part in ("title","base","rail-left","rail-right","rim"):
            selector(base+'[data-an-checkin-reflow="1"]',f'--an-dc-{part}:{var("checkin-reflow-"+appearance+"-"+part)}')
        selector(base+'[data-an-checkin-reflow="1"]',f'--an-dc-title-ratio:709/{158 if appearance=="rose" else 162};--an-dc-base-ratio:709/{68 if appearance=="rose" else 64}')
    (target/"art.css").write_text("\n".join(rules),encoding="utf-8")
    return sorted(assets)
