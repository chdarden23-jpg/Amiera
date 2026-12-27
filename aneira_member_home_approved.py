"""Exact owner-supplied member home and All Tools artwork; presentation bindings only."""
from hashlib import sha256
import json
from html import escape
from pathlib import Path
from shutil import copyfile
from fastapi import Request
from fastapi.responses import HTMLResponse, RedirectResponse
from aneira_luxury_presentation import load_global_theme

SOURCE=Path(__file__).with_name("member_home_approved")
ASSETS="/static/approved-member/"
DIGESTS={
 "charcoal.jpg":"91e779edb482d7d2b01304cd1cc1b6f0d478b475c9681102537bf54a59603f56",
 "amethyst.jpg":"89d7dc440176979924412f45a5e1b629e8413e8fdc490b87a9595dcb460cfbd5",
 "tools-charcoal.jpg":"315a685cd367261bf31a7ef2fed16f95eb566bd13fbbf77141a55b53674b8f4b",
 "tools-amethyst.jpg":"1e58630725932c95516f254e1623e9c5aa2c16b729ec5d966d740c4356eeb246",
}
# Approved All Tools card order. Each link targets an existing actual implementation.
TOOLS=(
 ("shuffle","Cognitive Shuffle","/rumination-hub/cognitive-shuffle/"),
 ("emotion-logic","Emotion vs. Logic","/rumination-hub/emotion-logic/"),
 ("hypnosis","Hypnosis Reset","/rumination-hub/hypnosis/"),
 ("freestyle","Freestyle Journal","/interactive-journaling?mode=freestyle"),
 ("guided","Guided Journal","/interactive-journaling?mode=guided"),
 ("gratitude","Gratitude Journal","/interactive-journaling?mode=gratitude"),
 ("create-goal","Create Goal","/achievement-center/create-goal"),
 ("strategy","Build Strategy","/achievement-center/strategy"),
 ("progress","Progress Tracker","/achievement-center/progress"),
 ("reviews","Review & Adjust","/achievement-center/reviews"),
 ("routines","Daily Routines","/daily-routines"),
 ("follow-up","Goal Follow-Up","/my-account#notifications"),
 ("breathing","Breathing Bubble","/breathing-bubble"),
 ("sleep","Sleep & Soundscapes","/sleep-suite"),
 ("affirmations","Affirmation Machine","/affirmations"),
 ("patterns","View Patterns & Tracking","/dashboard/check-in-patterns"),
 ("grief","Grief Hub","/grief-hub/"),
 ("dv","Domestic Violence Hub","/dv-hub/"),
)
DEFAULT_WIDGETS=["future","sleep","guided","breathing"]
GROUPED_TOOLS=(
 ("achievement","Achievement Center","/achievement-center","Goal setting, intelligent strategy, milestones, action plans, progress tracking and strategic review."),
 ("manage-routines","Curate & Manage Routines","/achievement-center/routines","Create, edit and customize routines."),
 ("checkoff","Daily Check-Off","/daily-routines","Check off today’s scheduled steps."),
)
WIDGETS={k:(label,url) for k,label,url in TOOLS}|{k:(label,url) for k,label,url,_ in GROUPED_TOOLS}|{"future":("Build Your Future","/build-your-future/")}
# Native pixel bounds from each original image. Keep source files unchanged.
HOME={
 "charcoal":{
  "nav":((310,15,403,86),(403,15,535,86),(535,15,695,86)),
  "theme":(417,300,669,348),"checkin":(30,349,258,447),"checknow":(263,358,525,438),
  "streak":(535,348,675,450),"count":(577,360,625,382),
  "affirm":(38,470,673,599),"checkoff":(32,674,350,759),"achievement":(359,674,677,759),
  "tiles":((30,817,192,1056),(195,817,355,1056),(358,817,519,1056),(522,817,682,1056)),
  "change":((54,991,170,1037),(218,991,334,1037),(380,991,495,1037),(545,991,660,1037)),
  "all":(92,1071,611,1158),
 },
 "amethyst":{
  "nav":((292,15,394,86),(394,15,525,86),(525,15,695,86)),
  "theme":(408,323,669,369),"checkin":(30,376,269,485),"checknow":(279,393,539,466),
  "streak":(542,375,675,486),"count":(581,389,631,413),
  "affirm":(42,501,665,631),"checkoff":(31,707,350,797),"achievement":(359,707,677,797),
  "tiles":((30,857,192,1090),(195,857,355,1090),(358,857,519,1090),(522,857,682,1090)),
  "change":((54,1030,171,1074),(218,1030,334,1074),(380,1030,495,1074),(545,1030,660,1074)),
  "all":(78,1101,632,1180),
 },
}
TOOL_ROWS={
 "charcoal":((204,389),(472,644),(727,863),(870,1014),(1100,1255),(1261,1435)),
 "amethyst":((205,388),(474,643),(732,862),(872,1013),(1103,1254),(1262,1435)),
}
COLS=((29,318),(322,608),(610,900))
def box(rect,w=709,h=1266):
 x,y,x2,y2=rect
 return f"left:{100*x/w:.6f}%;top:{100*y/h:.6f}%;width:{100*(x2-x)/w:.6f}%;height:{100*(y2-y)/h:.6f}%"
def link(label,url,rect,attrs="",w=709,h=1266):
 return f'<a class="mah-hit" href="{escape(url,quote=True)}" style="{box(rect,w,h)}" {attrs}><span class="mah-sr">{escape(label)}</span></a>'
def widget_catalog(theme):
 result={}
 for i,(key,label,url) in enumerate(TOOLS):
  x,x2=COLS[i%3]; y,y2=TOOL_ROWS[theme][i//3]
  width,height=x2-x,y2-y
  result[key]={"label":label,"url":url,"aspect":f"{width}/{height}",
               "size":f"{925/width*100:.5f}% {1536/height*100:.5f}%",
               "position":f"{x/(925-width)*100:.5f}% {y/(1536-height)*100:.5f}%"}
 result["future"]={"label":"Build Your Future","url":"/build-your-future/"}
 for key,label,url,_ in GROUPED_TOOLS:result[key]={"label":label,"url":url,"native":True}
 return escape(json.dumps(result,separators=(",",":")),quote=True)

def validated_widgets(value):
 if isinstance(value,list) and len(value)==4 and all(isinstance(k,str) and k in WIDGETS for k in value):
  return value
 return list(DEFAULT_WIDGETS)

def home_board(theme):
 r=HOME[theme]
 navigation="".join(link(label,url,rect) for label,url,rect in zip(
 ("Home","All Tools","My Account"),("/dashboard/","/all-tools","/my-account"),r["nav"]))
 controls=navigation
 controls+=f'<select class="mah-theme" style="{box(r["theme"])}" aria-label="Select color theme"><option value="{theme}" selected>{"Charcoal" if theme=="charcoal" else "Royal Amethyst"}</option><option value="{"amethyst" if theme=="charcoal" else "charcoal"}">{"Royal Amethyst" if theme=="charcoal" else "Charcoal"}</option></select>'
 controls+=link("Daily Check-In","/dashboard/daily-check-in",r["checkin"])+link("Check In Now","/dashboard/daily-check-in",r["checknow"])+link("Day Streak","/dashboard/daily-check-in",r["streak"])
 controls+=f'<span class="mah-count" style="{box(r["count"])}" aria-live="polite" hidden></span><section class="mah-affirmation" style="{box(r["affirm"])}"><span class="mah-affirmation-title">YOUR DAILY AFFIRMATION</span><span class="mah-affirmation-copy" aria-live="polite">Complete your Daily Check-In</span></section>'
 controls+=link("Daily Check-Off","/daily-routines",r["checkoff"])+link("Achievement Center","/achievement-center",r["achievement"])
 for i,(tile,change,default) in enumerate(zip(r["tiles"],r["change"],DEFAULT_WIDGETS)):
  label,url=WIDGETS[default]
  x,y,x2,y2=tile
  inner=(x+8,y+8,x2-8,change[1]-5)
  controls+=f'<div class="mah-widget-face" style="{box(inner)}" data-widget-face="{i}" hidden><span class="mah-widget-card"></span></div>'
  controls+=link(label,url,tile,f'data-merchant-widget="{i}"')
  controls+=link(f"Change {label}",f"/all-tools?choose={i+1}",change,f'data-merchant-change="{i}"')
 controls+=link("All Tools","/all-tools",r["all"])
 return f'<div class="mah-board" data-home-theme="{theme}" data-mah-catalog="{widget_catalog(theme)}"><img class="mah-image" src="{ASSETS}{theme}.jpg" width="709" height="1266" alt="" draggable="false">{controls}</div>'
def tools_board(theme,choose=None):
 out=f'<div class="mat-board" data-tools-theme="{theme}"><img class="mah-image" src="{ASSETS}tools-{theme}.jpg" width="925" height="1536" alt="" draggable="false">'
 out+=link("Return to member home","/dashboard/",(250,6,674,121),w=925,h=1536)
 for i,(key,label,url) in enumerate(TOOLS):
  if 6<=i<=11:continue
  x,x2=COLS[i%3]; y,y2=TOOL_ROWS[theme][i//3]
  out+=link(label,url,(x,y,x2,y2),f'data-tool-key="{key}"',925,1536)
 y=TOOL_ROWS[theme][2][0]; y2=TOOL_ROWS[theme][3][1]
 out+=f'<section class="mat-achievement-group" style="{box((28,y-2,901,y2+2),925,1536)}" aria-label="Achievement and daily tools">'
 for key,label,url,description in GROUPED_TOOLS:
  out+=f'<a class="mat-group-card mat-group-{key}" href="{escape(url,quote=True)}" data-tool-key="{key}"><strong>{escape(label)}</strong><span>{escape(description)}</span></a>'
 return out+"</section></div>"
def install_member_home_approved(root):
 dest=Path(root)/"static"/"approved-member";dest.mkdir(parents=True,exist_ok=True)
 for name,digest in DIGESTS.items():
  src=SOURCE/name
  if sha256(src.read_bytes()).hexdigest()!=digest:raise RuntimeError("Approved member artwork hash mismatch: "+name)
  copyfile(src,dest/name)
  if sha256((dest/name).read_bytes()).hexdigest()!=digest:raise RuntimeError("Approved member artwork copy failed: "+name)
 for name in ("home.css","home.js"):copyfile(SOURCE/name,dest/name)
 page=Path(root)/"dashboard"/"index.html";html=page.read_text()
 anchor='<div class="mh-champagne mh-exact-home"'
 if html.count(anchor)!=1:raise RuntimeError("Expected existing member homepage presentation")
 stage='<section class="mah-stage" aria-label="Member home" hidden>'+home_board("charcoal")+home_board("amethyst")+'<p id="mah-status" class="mah-sr" role="status"></p></section>'
 html=html.replace(anchor,stage+anchor,1)
 html=html.replace("</head>",f'<link rel="stylesheet" href="{ASSETS}home.css"><script defer src="{ASSETS}home.js"></script></head>',1)
 page.write_text(html)
def install_member_tools(runtime):
 app,storage,membership=runtime.app,runtime.storage,runtime.membership
 @app.get("/all-tools",include_in_schema=False)
 def all_tools(request:Request):
  profile=storage.identify_profile(request.cookies.get("aneira_session"))
  if not profile:return RedirectResponse("/login",status_code=303)
  if profile["role"]!="admin" and not membership.access(profile["id"])["active"]:
   return RedirectResponse("/create-account",status_code=303)
  theme=load_global_theme(storage,profile["id"])
  # Keep legacy saved themes unchanged; only supplied All Tools artwork is used.
  variant=theme if theme in ("charcoal","amethyst") else "amethyst"
  return HTMLResponse(f'<!doctype html><html lang="en" data-aneira-approved-tools="true" data-aneira-theme="{variant}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>ANEIRA · All Tools</title><link rel="stylesheet" href="{ASSETS}home.css"><script defer src="{ASSETS}home.js"></script></head><body class="mat-page"><main aria-label="All Tools">{tools_board(variant)}<p id="mah-status" class="mah-sr" role="status"></p></main></body></html>')
