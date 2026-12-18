"""Install the two authorized Daily Check-In presentations over the existing form."""
from hashlib import sha256
from pathlib import Path
from shutil import copyfile

from PIL import Image, ImageDraw

DIR = "checkin-themes"
W, H = 709, 1856
ASSETS = {
    "rose": ("ANEIRA_Rose_Gold_Extra_Safe_Area.png", "2c6c17eac77be8c32a99c2c0a7a9102e78c48e3a7f797258628ce91f4b580604", 170, 1714),
    "sapphire": ("ANEIRA_Sapphire_Gold_Extra_Safe_Area.png", "3875c02870ffa61c8dfaf0b3e208145fc92e540d6bb52c490719362932605285", 140, 1683),
}

FEELINGS = ("Happy", "Calm", "Peaceful", "Hopeful", "Motivated", "Grateful", "Confident", "Focused", "Excited", "Content")
FOCUS = ("Work", "Relationships", "Health", "Finances", "Rest", "Self-Care", "Family")

# Each tuple measures original pixels (left, top, right, bottom) independently.
LAYOUT = {
    "rose": dict(
        header=((60,358,214,406),(243,357,463,407),(489,357,650,407)),
        top=((89,635,332,673),(400,634,621,676)),
        feelings=[(89 if not i%2 else 222, y, 218 if not i%2 else 352, y+34)
                  for i,y in enumerate((742,742,780,780,817,817,855,855,892,892))],
        focus=[(x,y,r,y+35) for x,y,r in (
            (88,1097,219),(223,1097,356),(357,1097,490),(493,1097,628),
            (87,1136,219),(223,1136,356),(357,1136,490))],
        more=((129,930,314,961),(492,1136,629,1172)),
        fields=((93,992,346,1023),(92,1207,622,1234),(90,1280,626,1309)),
        sleep=((398,986,468,1014),(510,987,591,1015)),
        outputs=[(576,y,624,y+23) for y in (735,784,839,891)],
        sliders=[(382,y,626,y+24) for y in (759,807,859,910)],
        slider_base=(495,815,826,573,765,777,(596,806,624,834)),
        values=((248,641,317,666), (397,985,464,1014), (508,986,591,1015)),
        submit=(158,1336,550,1411),
        status=(89,1315,623,1336), exterior=("#4e082a","#5a1132"), ink="#4b0928",
    ),
    "sapphire": dict(
        header=((38,313,208,367),(233,312,474,367),(495,312,676,367)),
        top=((79,614,333,656),(401,613,631,659)),
        feelings=[(79 if not i%2 else 221, y, 217 if not i%2 else 357, y+35)
                  for i,y in enumerate((726,726,765,765,803,803,841,841,880,880))],
        focus=[(x,y,r,y+36) for x,y,r in (
            (77,1088,216),(221,1088,360),(363,1088,495),(499,1088,636),
            (76,1130,217),(221,1130,360),(363,1130,495))],
        more=((120,918,315,953),(498,1129,638,1167)),
        fields=((85,981,348,1015),(84,1201,629,1234),(82,1279,629,1310)),
        sleep=((397,977,475,1008),(515,977,597,1008)),
        outputs=[(580,y,632,y+23) for y in (721,772,824,877)],
        sliders=[(384,y,631,y+25) for y in (742,793,845,899)],
        slider_base=(511,799,811,576,749,762,(605,792,631,818)),
        values=((243,620,317,645), (395,977,476,1008),(513,977,598,1008)),
        submit=(148,1333,558,1418),
        status=(87,1317,627,1338), exterior=("#04162b","#061d36"), ink="#071b39",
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
            if art.size != (W,H) or art.format != "PNG" or not (0 < top < stop < H):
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

def _theme_files(which, asset, source, output):
    filename, _, top, stop=asset
    d=LAYOUT[which]
    copyfile(source/filename,output/filename)
    with Image.open(source/filename) as original:
        art=original.convert("RGB")
        # No source content is erased: all 1856 rows are rendered as three
        # adjacent source segments; only the flat-background padding can reflow.
        for name, box in (("top",(0,0,W,top)),("bottom",(0,stop,W,H))):
            art.crop(box).save(output/f"{which}-{name}.png", optimize=True)
        core=art.crop((0,top,W,stop))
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
    css=[
        f'{prefix}{{--dc-first:{top};--dc-span:{stop-top};--dc-last:{H-stop};--dc-bg-top:{top_color};--dc-bg-bottom:{bottom_color};--dc-text:{d["ink"]};}}',
        f'{base}{{--dc-track:url(/static/{DIR}/{which}-track.png);--dc-fill:url(/static/{DIR}/{which}-fill.png);--dc-thumb:url(/static/{DIR}/{which}-thumb.png);--dc-selected:url(/static/{DIR}/{which}-selected.png);--dc-inactive:url(/static/{DIR}/{which}-unselected.png);}}',
        f'{prefix} .dc-pad-top{{background-image:url(/static/{DIR}/{which}-top.png)}}',
        f'{prefix} .dc-pad-bottom{{background-image:url(/static/{DIR}/{which}-bottom.png)}}',
        f'{base} .dc-master{{background-image:url(/static/{DIR}/{which}-controls.png)}}',
        f'.dc-option[data-color="{which}"]{{background-image:url(/static/{DIR}/{which}-selector.png)}}',
    ]
    placements=list(zip((".app-back","#dc-change","#dc-account"),d["header"]))
    streak=(*d["values"][0],)
    placements+=list(zip(("#streak","#patterns"),(streak,d["top"][1])))
    placements+=list(zip(("#other-feeling","#custom-focus","#reflection"),d["fields"]))
    placements+=list(zip(("#sleep-hours","#sleep-quality"),d["sleep"]))
    placements+=list(zip((".feelings-open",".focus-open","#submit","#status"),(*d["more"],d["submit"],d["status"])))
    placements += [(f'[data-feeling="{label}"]',rect) for label,rect in zip(FEELINGS,d["feelings"])]
    placements += [(f'[data-focus="{label}"]',rect) for label,rect in zip(FOCUS,d["focus"])]
    placements += [(f'#{label}{suffix}', rect)
                   for label, track, out in zip(("energy","stress","clarity","physical"),d["sliders"],d["outputs"])
                   for suffix,rect in (("",track),("-out",out))]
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
    html=_once(html,'</head>',f'<link rel="stylesheet" href="/static/{DIR}/appearance.css"><script defer src="/static/{DIR}/appearance.js"></script></head>')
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
