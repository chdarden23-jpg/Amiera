"""Install the two authorized Daily Check-In presentations over the existing form."""
from hashlib import sha256
from pathlib import Path
from shutil import copyfile

from PIL import Image, ImageDraw

DIR = "checkin-themes"
W, H = 709, 1536
ASSETS = {
    "rose": ("approved-rose-gold.jpg", "7a1f39a8e085d101bb3f9766378748435d7fe50c9ff5cf369a8c815a7f38e378", 178, 1327),
    "sapphire": ("approved-sapphire-gold.jpg", "e8f025d0e2f322dedfb709ffdf18ae60a2ac59c590be6bc0750c2fa8135c4e7e", 146, 1313),
}

FEELINGS = ("Happy", "Calm", "Peaceful", "Hopeful", "Motivated", "Grateful", "Confident", "Focused", "Excited", "Content")
FOCUS = ("Work", "Relationships", "Health", "Finances", "Rest", "Self-Care", "Family")

# Independent hit and sample-value rectangles in the supplied source pixels.
LAYOUT = {
    "rose": dict(
        header=((74,342,226,382),(256,341,454,383),(484,342,636,382)),
        top=((97,552,332,590),(404,553,611,590)),
        feelings=[(97 if not i%2 else 230, y, 224 if not i%2 else 353, y+27)
                  for i,y in enumerate((643,643,672,672,701,701,730,730,759,759))],
        focus=[(x,y,r,y+28) for x,y,r in (
            (97,923,224),(230,923,359),(364,923,486),(491,923,617),
            (97,954,224),(230,954,359),(364,954,486))],
        more=((139,793,316,820),(492,954,618,983)),
        fields=((98,839,353,868),(97,1005,618,1034),(97,1059,618,1089)),
        sleep=((387,837,485,863),(503,837,611,863)),
        outputs=[(569,y,610,y+18) for y in (639,675,716,755)],
        sliders=[(386,y,612,y+21) for y in (655,693,733,773)],
        slider_base=(465,699,704,547,662,668,(590,692,612,713)),
        values=((254,560,313,582),(415,840,457,859),(527,840,583,859)),
        submit=(171,1099,540,1160),
        status=(97,1172,614,1194), exterior=("#49002b","#470028"), ink="#410b20",
    ),
    "sapphire": dict(
        header=((73,314,226,355),(253,313,454,355),(481,314,636,355)),
        top=((96,531,333,567),(401,530,614,567)),
        feelings=[(97 if not i%2 else 231, y, 224 if not i%2 else 354, y+27)
                  for i,y in enumerate((620,620,650,650,680,680,709,709,739,739))],
        focus=[(x,y,r,y+29) for x,y,r in (
            (96,902,225),(231,902,360),(365,902,490),(495,902,620),
            (96,934,225),(231,934,360),(365,934,490))],
        more=((137,770,319,799),(495,934,620,963)),
        fields=((98,818,351,845),(96,984,620,1014),(95,1040,620,1069)),
        sleep=((386,815,483,841),(503,815,612,841)),
        outputs=[(571,y,611,y+18) for y in (616,654,695,733)],
        sliders=[(386,y,612,y+21) for y in (632,670,709,750)],
        slider_base=(465,677,682,547,639,645,(590,669,612,690)),
        values=((254,536,313,560),(411,818,458,837),(524,818,584,837)),
        submit=(170,1083,535,1145),
        status=(98,1157,616,1180), exterior=("#01143f","#01143f"), ink="#071b39",
    ),
}
def _once(content, old, updated):
    if content.count(old) != 1:
        raise RuntimeError("Daily Check-In integration contract changed: " + old[:90])
    return content.replace(old, updated, 1)

def verify_assets(source):
    for filename, expected, top, stop in ASSETS.values():
        path = source / filename
        if sha256(path.read_bytes()).hexdigest() != expected:
            raise RuntimeError("Daily Check-In approved artwork changed: " + filename)
        with Image.open(path) as art:
            if art.size != (W,H) or art.format != "JPEG" or not (0 < top < stop < H):
                raise RuntimeError("Daily Check-In approved artwork geometry changed")
            art.verify()

def _patch(art, rect, sample_x=None):
    """Replace only sample glyph pixels with original neighbouring background rows."""
    x,y,r,b = rect
    a = art.crop((x-1 if sample_x is None else sample_x,y,x if sample_x is None else sample_x+1,b))
    z = art.crop((r,y,r+1,b)) if sample_x is None else a
    out = Image.new("RGB",(r-x,b-y))
    left, right = a.load(), z.load()
    width = r-x
    out.putdata([tuple(round(v + (q-v)*(i+.5)/width) for v,q in zip(left[0,j],right[0,j]))
                 for j in range(b-y) for i in range(width)])
    return out

def _rect_css(rect, top, stop):
    x,y,r,b=rect
    if not (0 <= x < r <= W and top <= y < b <= stop):
        raise RuntimeError(f"Daily Check-In measured rectangle is outside its artwork: {rect}")
    return f"left:{100*x/W:.8f}%;top:{100*(y-top)/(stop-top):.8f}%;width:{100*(r-x)/W:.8f}%;height:{100*(b-y)/(stop-top):.8f}%"

def placement_rectangles(which):
    """The existing live form hotspot map, shared by presentation crops only."""
    d=LAYOUT[which]
    placements=list(zip((".app-back","#dc-change","#dc-account"),d["header"]))
    x,y,r,b=d["values"][0]
    streak=(x,y-2,r+7,b-2)
    placements+=list(zip(("#streak","#patterns"),(streak,d["top"][1])))
    placements+=list(zip(("#other-feeling","#custom-focus","#reflection"),d["fields"]))
    placements+=list(zip(("#sleep-hours","#sleep-quality"),d["sleep"]))
    placements+=list(zip((".feelings-open",".focus-open","#submit","#status"),(*d["more"],d["submit"],d["status"])))
    placements += [(f'[data-feeling="{label}"]',rect) for label,rect in zip(FEELINGS,d["feelings"])]
    placements += [(f'[data-focus="{label}"]',rect) for label,rect in zip(FOCUS,d["focus"])]
    placements += [(f'#{label}{suffix}', rect)
                   for label, track, out in zip(("energy","stress","clarity","physical"),d["sliders"],d["outputs"])
                   for suffix,rect in (("",track),("-out",out))]
    return placements


def _theme_files(which, asset, source, output):
    filename, _, top, stop=asset
    d=LAYOUT[which]
    copyfile(source/filename,output/filename)
    with Image.open(source/filename) as original:
        art=original.convert("RGB")
        # Keep the entire rendered background on the original JPEG. Only
        # separate, localized live-value masks are generated at install time.
        core=Image.new("RGBA",(W,stop-top))
        for rect in (*d["values"],*d["outputs"]):
            core.paste(_patch(art,rect),(rect[0],rect[1]-top))
        for rect in d["sliders"]:
            core.paste(_patch(art,rect,sample_x=rect[0]-2),(rect[0],rect[1]-top))
        core.save(output/f"{which}-controls.png", optimize=True)
        x, y, fill_bottom, empty, empty_y, empty_bottom, thumb=d["slider_base"]
        art.crop((x,y,x+1,fill_bottom)).save(output/f"{which}-fill.png")
        art.crop((empty,empty_y,empty+1,empty_bottom)).save(output/f"{which}-track.png")
        sprite=art.crop(thumb).convert("RGBA")
        mask=Image.new("L",sprite.size)
        ImageDraw.Draw(mask).ellipse((1,1,sprite.width-2,sprite.height-2),fill=255)
        sprite.putalpha(mask)
        sprite.save(output/f"{which}-thumb.png")
        for label, rect in (("selected",d["feelings"][4]),("unselected",d["feelings"][5]),("selector",d["header"][1])):
            # Keep the original rim and highlights; sample the pill's inner
            # center strip to remove only its baked-in label for live text.
            tile=art.crop(rect)
            x1,y1,x2,y2=rect
            fraction=.37 if label=="selector" else .33
            inset=int((x2-x1)*.18)
            inner=(x1+inset,y1+int((y2-y1)*.20),x2-inset,y2-int((y2-y1)*.16))
            tile.paste(_patch(art,inner,sample_x=x1+int(inset*fraction)+6),(inner[0]-x1,inner[1]-y1))
            tile.save(output/f"{which}-{label}.png")
    prefix=f'html[data-dc-appearance="{which}"]'
    base=f"{prefix} #dc-locked"
    top_color,bottom_color=d["exterior"]
    url=f"url(/static/{DIR}/{filename})"
    css=[
        f'{prefix}{{--dc-first:{top};--dc-span:{stop-top};--dc-last:{H-stop};--dc-bg-top:{top_color};--dc-bg-bottom:{bottom_color};--dc-text:{d["ink"]};}}',
        f'{base}{{--dc-track:url(/static/{DIR}/{which}-track.png);--dc-fill:url(/static/{DIR}/{which}-fill.png);--dc-thumb:url(/static/{DIR}/{which}-thumb.png);--dc-selected:url(/static/{DIR}/{which}-selected.png);--dc-inactive:url(/static/{DIR}/{which}-unselected.png);}}',
        f'{prefix} .dc-pad-top{{background-image:{url};background-size:100% {100*H/top:.8f}%;background-position:center top}}',
        f'{prefix} .dc-pad-bottom{{background-image:{url};background-size:100% {100*H/(H-stop):.8f}%;background-position:center bottom}}',
        f'{base} .dc-master{{background-image:url(/static/{DIR}/{which}-controls.png),{url};background-size:100% 100%,100% {100*H/(stop-top):.8f}%;background-position:center,center {100*top/(H-(stop-top)):.8f}%}}',
        f'.dc-option[data-color="{which}"]{{background-image:url(/static/{DIR}/{which}-selector.png)}}',
    ]
    placements=placement_rectangles(which)
    css.extend(f"{base} {selector}{{{_rect_css(rect,top,stop)}}}" for selector,rect in placements)
    return "\n".join(css)

ROUTER = '''
from fastapi import Body as _CheckInAppearanceBody

# Daily Check-In only: appearance is a member-scoped encrypted preference.
def _daily_checkin_appearance(user):
    saved = storage.load(user, 'dashboard_checkin_appearance', 'theme') or {}
    return 'sapphire' if saved.get('theme') == 'sapphire' else 'rose'

@router.put('/api/private-dashboard/check-in-appearance', include_in_schema=False)
def _daily_checkin_set_appearance(req: Request, theme: str = _CheckInAppearanceBody(embed=True)):
    user = user_id(req)
    protect(req)
    if theme not in ('rose', 'sapphire'):
        raise HTTPException(422, 'Choose an approved Daily Check-In appearance')
    storage.save(user, 'dashboard_checkin_appearance', 'theme', {'theme': theme})
    return {'theme': theme}
'''

def install_checkin_appearances(root: Path):
    source=Path(__file__).with_name("static")/DIR
    verify_assets(source)
    output=root/"static"/DIR
    output.mkdir(parents=True,exist_ok=True)
    theme_css="\n".join(_theme_files(theme,asset,source,output) for theme,asset in ASSETS.items())
    (output/"appearance.css").write_text((source/"appearance.css").read_text()+"\n"+theme_css, encoding="utf-8")
    copyfile(source/"appearance.js",output/"appearance.js")
    path=root/"dashboard"/"daily_checkin.html"
    html=path.read_text()
    html=_once(html,'<html lang="en">','<html lang="en" data-dc-appearance="rose">')
    html=_once(html,'<body>','<body><div class="dc-pad-top" aria-hidden="true"></div>')
    start=html.index('<img class="dc-master"')
    stop=html.index('>',start)+1
    html=html[:start]+'<div class="dc-master" aria-hidden="true"></div>'+html[stop:]
    html=_once(html,'<div class="app-title">','<button id="dc-change" type="button" aria-haspopup="dialog" aria-controls="dc-colors">Change Color</button><a id="dc-account" href="/my-account">My Account</a><div class="app-title">')
    html=_once(html,'aria-label="Back to Member Home">‹</a>','aria-label="Home">Home</a>')
    html=_once(html,'</main><div class="checkin-shell dc-mirror-host"', '</main><div class="dc-pad-bottom" aria-hidden="true"></div><div class="checkin-shell dc-mirror-host"')
    html=_once(html,'</head>',f'<link rel="stylesheet" href="/static/{DIR}/appearance.css?v=approved-1536"><script defer src="/static/{DIR}/appearance.js?v=approved-1536"></script></head>')
    html=_once(html,'</body>','''<dialog id="dc-colors" aria-label="Change Color">
    <div class="dc-color-options"><button type="button" class="dc-option" data-color="rose" aria-pressed="true">Rose &amp; Gold</button><button type="button" class="dc-option" data-color="sapphire" aria-pressed="false">Sapphire &amp; Gold</button></div>
    <p id="dc-color-status" role="status"></p></dialog></body>''')
    path.write_text(html,encoding="utf-8")
    # Preserve the existing result/dialog CSS, not the previous form geometry.
    target=root/"dashboard"/"daily_checkin.css"
    target.write_text((Path(__file__).with_name("static")/"checkin-master"/"existing-mirror-only.css").read_text(), encoding="utf-8")
    router=root/"dashboard"/"router.py"
    code=router.read_text()
    code=_once(code," user_id(req)\n return FileResponse(HERE/'daily_checkin.html',headers={'Cache-Control':'no-store'})",
    """ from fastapi.responses import HTMLResponse
 member = user_id(req)
 rendered = (HERE/'daily_checkin.html').read_text(encoding='utf-8')
 chosen = _daily_checkin_appearance(member)
 if chosen == 'sapphire':
  rendered = rendered.replace('data-dc-appearance="rose"', 'data-dc-appearance="sapphire"', 1)
 return HTMLResponse(rendered,headers={'Cache-Control':'no-store'})""")
    router.write_text(code+"\n"+ROUTER, encoding="utf-8")
