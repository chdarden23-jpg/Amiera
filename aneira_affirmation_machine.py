"""Artwork presentation and responsive slices for the existing unified engine."""
from hashlib import sha256
import logging
import os
from threading import Thread
from pathlib import Path
from shutil import copyfile

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "source" / "affirmation-machine"
UI = ROOT / "affirmation_machine_ui"
RECEIPT_DIR = Path("/var/data")
W, H = 709, 1536
TOP, END = 194, 1281
LOCKED = (
    "1b959a2bca65a5d3a76dc1ce301b7d6cf5fc6426dff448dc1d9b708b85e8b0b2",
    "741cb144785c8d274af3130c101ce3fedb3905911280ea6ccfa3715249de9f7a",
    "eca0ca2dbaa3c25f898064ec450a769c1e5a43b087b9f6f977f25b92740b3a52",
    "aeb1771fabb5ecb407167503baea476983311930fea1c34792ca9caf0dc5ba50",
    "358cec2a66e4f3e09ee3e81708f36d17203f4b8fe5d5b81e390d088d44bff83c",
)
OPTIONS = {
    "feelings": ("Overwhelmed","Angry","Anxious","Exhausted","Disconnected","Sad","Unmotivated","Insecure","Frustrated","Confused","Happy","Hopeful"),
    "needs": ("Clarity","Confidence","Rest","Reassurance","Strength","Motivation","Self-worth","Peace","Direction","Courage","Discipline","Focus"),
    "desired": ("Powerful","Secure","Loved","Confident","Calm","Capable","Independent","Focused","Inspired","Worthy","Free","In Control"),
}
QUESTION_WINDOW = (95,498,614,1095)
CHAMBER_WINDOW = (79,496,629,1098)
INPUT = (124,949,583,978)
HITS = [(l,y,r,y+49) for y in (707,764,819,875) for l,r in ((101,270),(274,439),(444,608))]
SAMPLE = (6,1,6)
CARD_LAYOUTS = (
    ((177,650,539,794), ((198,661),(511,658),(538,772),(530,791),(179,794),(177,778)), (228,686,487,769)),
    ((139,791,576,950), ((159,801),(547,791),(573,919),(571,943),(141,948),(139,935)), (202,816,525,917)),
    ((100,947,613,1140), ((131,952),(578,949),(610,1127),(604,1138),(104,1138),(101,1127)), (189,984,530,1081)),
)

def approved_assets():
    for i,digest in enumerate(LOCKED,1):
        p=SOURCE/f"{i}.jpg"
        if sha256(p.read_bytes()).hexdigest()!=digest:
            raise RuntimeError(f"Affirmation Machine source {i} does not match the approved attachment")
        with Image.open(p) as image:
            if image.size!=(W,H) or image.format!="JPEG":
                raise RuntimeError(f"Affirmation Machine source {i} dimensions or format changed")
            image.verify()

def erase_print(art, rect):
    """Mask only dark sample glyphs using local source pixels, keeping foil intact."""
    x,y,r,b=rect
    box=art.crop(rect)
    w,h=box.size
    pix=box.load()
    mask=Image.new("L",(w,h))
    mask.putdata([255 if rr<169 and gg<131 and bb<146 and rr-gg<101 else 0 for rr,gg,bb in box.getdata()])
    from PIL import ImageFilter
    mask=mask.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(.65))
    source=box.copy().load()
    masked=mask.load()
    for j in range(h):
        for i in range(w):
            if not masked[i,j]: continue
            nearest=[]
            for di,dj in ((1,0),(-1,0),(0,1),(0,-1),(1,1),(-1,1),(1,-1),(-1,-1)):
                for dist in range(1,23):
                    a,c=i+dist*di,j+dist*dj
                    if not (0<=a<w and 0<=c<h):break
                    if masked[a,c]<12:
                        nearest.append((1/dist,source[a,c]))
                        break
            if nearest:
                total=sum(v for v,_ in nearest)
                mix=[sum(v*p[k] for v,p in nearest)/total for k in range(3)]
            else:
                mix=art.getpixel((x-2,y+j))
            alpha=masked[i,j]/255
            pix[i,j]=tuple(round(a+(q-a)*alpha) for a,q in zip(source[i,j],mix))
    art.paste(box,(x,y))
    return art

def css_rect(rect, ybase=TOP, tall=END-TOP):
    x,y,r,b=rect
    return f"left:{x/W*100:.8f}%;top:{(y-ybase)/tall*100:.8f}%;width:{(r-x)/W*100:.8f}%;height:{(b-y)/tall*100:.8f}%"

def prepare_graphics(target):
    approved_assets()
    target.mkdir(parents=True,exist_ok=True)
    arts=[]
    for i in range(1,6):
        copyfile(SOURCE/f"{i}.jpg",target/f"approved-{i}.jpg")
        with Image.open(SOURCE/f"{i}.jpg") as im:
            arts.append(im.convert("RGB"))
    def save(im,name):
        im.save(target/(name+".png"), format="PNG",compress_level=3)
    for i,n in ((0,"teal"),(4,"purple")):
        for label,start,stop in (("top",0,TOP),("bottom",END,H)):
            save(arts[i].crop((0,start,W,stop)),f"{n}-{label}")
    save(arts[0].crop((0,TOP,W,END)),"chassis")
    for i in range(3):
        im=arts[i].copy()
        erase_print(im,INPUT)
        save(im.crop(QUESTION_WINDOW),f"question-{i+1}")
    save(arts[3].crop(CHAMBER_WINDOW),"chamber")
    for name,index in (("pressed",6),("plain",0)):
        # Use pill art from the authorized geometry; replace its lettering only.
        source=arts[0].copy()
        a,y,r,b=HITS[index]
        erase_print(source,(a+9,y+6,r-9,b-5))
        if name=="pressed":
            # Pressed artwork has light lettering on a dark teal substrate.
            # Retain the rim and sample the adjacent original interior per row.
            p=source.load()
            orig=arts[0].load()
            for yy in range(y+9,b-7):
                for xx in range(a+13,r-13):
                    rr,gg,bb=orig[xx,yy]
                    if rr>136 and gg>150 and bb>120 and rr>gg*.65:
                        p[xx,yy]=orig[a+12,yy]
        save(source.crop((a,y,r,b)),name)
    im=arts[4].copy()
    for rect,_,copy in CARD_LAYOUTS:
        erase_print(im,copy)
    # The final stationary artwork is untouched beyond the sample glyph masks.
    save(im.crop((0,TOP,W,END)),"dispense")
    for i,(rect,points,_) in enumerate(CARD_LAYOUTS,1):
        tile=im.crop(rect).convert("RGBA")
        mask=Image.new("L",tile.size)
        ImageDraw.Draw(mask).polygon([(x-rect[0],y-rect[1]) for x,y in points],fill=255)
        tile.putalpha(mask)
        save(tile,f"card-{i}")

def install_affirmation_machine(root, app=None, verify_live=None):
    root=Path(root)
    content=root/"static"/"affirmation-machine"
    prepare_graphics(content)
    css=(UI/"machine.css").read_text(encoding="utf-8")
    positions={
        ".am-question-art":QUESTION_WINDOW,".am-chamber":CHAMBER_WINDOW,".am-home":(76,341,238,386),
        ".am-account":(470,341,638,386),".am-tools-open":(214,1179,505,1239),
        ".am-input":(115,942,596,989),
        ".am-next":(110,1007,600,1098),".am-first-dot":(241,528,283,570),".am-second-dot":(334,528,376,570),
    }
    for i,rect in enumerate(HITS,1):
        positions[f'.am-choice:nth-child({i})']=rect
    for i,(rect,_,_) in enumerate(CARD_LAYOUTS,1):
        positions[f'.am-card[data-number="{i}"]']=rect
    css+="\n"+"\n".join(f'{selector}{{{css_rect(rect)}}}' for selector,rect in positions.items())
    (content/"machine.css").write_text(css,encoding="utf-8")
    copyfile(UI/"machine.js",content/"machine.js")
    html=root/"dashboard"/"affirmation_calibrator.html"
    legacy=html.read_text(encoding="utf-8")
    if legacy.count('<body class="unified-body">')!=1 or legacy.count("</body>")!=1:
        raise RuntimeError("Affirmation tools layout contract changed")
    legacy=legacy.replace("</head>",'<link rel="stylesheet" href="/static/affirmation-machine/machine.css"><script defer src="/static/affirmation-machine/machine.js"></script></head>',1)
    legacy=legacy.replace('<body class="unified-body">','<body class="unified-body am-body">'+(UI/"machine.html").read_text(encoding="utf-8")+'<dialog id="am-tools" aria-label="Affirmations and Vault tools"><button class="am-close" id="am-tools-close" type="button">Close</button>',1)
    print_root='<div id="print-root" aria-hidden="true"></div>'
    if legacy.count(print_root)!=1:
        raise RuntimeError("Affirmation artwork print contract changed")
    legacy=legacy.replace(print_root,"",1).replace("</body>","</dialog>"+print_root+"</body>",1)
    def activate():
        pending=html.with_suffix(".new")
        pending.write_text(legacy,encoding="utf-8")
        pending.replace(html)
        (content/"release-ready.json").write_text('{"active":true}', encoding="utf-8")

    if os.environ.get("RENDER_SERVICE_ID")!="srv-db5j8najnfac73amo9i0":
        activate()
        return
    if app is None or verify_live is None:
        raise RuntimeError("Affirmation Machine release is missing its provider gate")

    # This existing service has a persistent disk. Leave its old interface
    # active while verifying the actual configured provider; do not gate app
    # startup or touch any member account or affirmation records.
    fingerprint=sha256(
        Path(__file__).read_bytes()+Path(__file__).with_name("aneira_unified_affirmations.py").read_bytes()+
        b"".join((UI/name).read_bytes() for name in ("machine.html","machine.js","machine.css"))
    ).hexdigest()
    receipt=RECEIPT_DIR/(".aneira-affirmation-machine-"+fingerprint)
    if receipt.is_file():
        activate()
        return

    def preflight():
        log=logging.getLogger("aneira.affirmation_machine")
        try:
            cards=verify_live({"feelings":["Overwhelmed"],"needs":["Clarity"],"desired":["Capable"],
                         "feeling_text":"I have several sample tasks competing for my attention.",
                         "need_text":"I need a clear order of priorities.",
                         "desired_text":"I want to feel steady and capable of choosing my next step."},[],None)
            if [c.get("type") for c in cards] != ["reality","mantra","standard"] or any(not c.get("text") for c in cards):
                raise ValueError("The live provider did not produce three validated cards")
        except Exception as exc:
            log.error("Affirmation Machine release gate failed, existing interface unchanged (%s, status %s)",type(exc).__name__,getattr(exc,"status_code",None))
            return
        activate()
        try:
            receipt.write_text("Existing provider returned three validated cards. No member data.\n",encoding="utf-8")
        except OSError:
            log.warning("Affirmation Machine gate receipt could not persist; recheck on restart.")
        log.info("Affirmation Machine release gate passed with the live provider.")

    def launch_preflight():
        Thread(target=preflight,name="affirmation-machine-release-gate",daemon=True).start()

    app.router.add_event_handler("startup",launch_preflight)
