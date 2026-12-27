"""Native responsive member home and All Tools; existing data and access bindings only."""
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
def presentation_token():
 return sha256((SOURCE/"home.css").read_bytes()+(SOURCE/"home.js").read_bytes()).hexdigest()[:16]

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
CHARCOAL_WIDGETS=["freestyle","sleep","guided","breathing"]
GROUPED_TOOLS=(
 ("achievement","Achievement Center","/achievement-center","Goal setting, intelligent strategy, milestones, action plans, progress tracking and strategic review."),
 ("manage-routines","Curate & Manage Routines","/achievement-center/routines","Create, edit and customize routines."),
 ("checkoff","Daily Check-Off","/daily-routines","Check off today’s scheduled steps."),
)
WIDGETS={k:(label,url) for k,label,url in TOOLS}|{k:(label,url) for k,label,url,_ in GROUPED_TOOLS}|{"future":("Build Your Future","/build-your-future/")}
DESCRIPTIONS={
 "shuffle":"Interrupts repetitive thought loops with strategic audio-visual redirection.",
 "emotion-logic":"Challenge assumptions, examine evidence and separate emotion from established facts.",
 "hypnosis":"Immersive hypnosis to quiet mental noise, reset thought patterns and restore focus.",
 "freestyle":"A two-way, interactive conversation for real-time exploration, processing and deeper clarity.",
 "guided":"Topic-based, prompted journaling for insight, reflection and problem-solving.",
 "gratitude":"Prompted gratitude journaling to shift focus, build a positive mindset and track what you’re thankful for.",
 "breathing":"Guided breathing exercises with customizable pace, duration and calming audio.",
 "sleep":"A curated library of immersive sounds and soundscapes with a mixer and timers for rest, focus and deep sleep.",
 "affirmations":"A personalized affirmation creator that delivers powerful, targeted affirmations for what you need most.",
 "patterns":"See your trends in mood, sleep, focus and overall well-being.",
 "grief":"Compassionate support for loss, change and life transitions through guided exercises, journals and assessments.",
 "dv":"A private, secure space with safety planning, assessments, education and emotion-led tools for empowerment and stability.",
}
def widget_catalog(theme):
 return escape(json.dumps({key:{"label":label,"url":url} for key,(label,url) in WIDGETS.items()},separators=(",",":")),quote=True)

def validated_widgets(value,theme=None):
 if isinstance(value,list) and len(value)==4 and all(isinstance(k,str) and k in WIDGETS for k in value):
  return value
 return list(CHARCOAL_WIDGETS if theme=="charcoal" else DEFAULT_WIDGETS)

def brand():
 return '<div class="mah-brand"><span class="mah-wordmark">ANEIRA<sup>™</sup></span></div>'

def header(*,tools=False):
 nav=('<a class="mah-nav-btn" href="/dashboard/">Home</a>' if tools else
      '<a class="mah-nav-btn" href="/dashboard/" aria-current="page">Home</a><a class="mah-nav-btn" href="/my-account">My Account</a>')
 return '<header class="mah-header">'+brand()+'<nav aria-label="Member navigation">'+nav+'</nav></header>'

def native_link(label,url,cls="mah-button",attrs=""):
 return f'<a class="{cls}" href="{escape(url,quote=True)}" {attrs}>{escape(label)}<span class="mah-arrow" aria-hidden="true">›</span></a>'

def home_board(theme):
 defaults=CHARCOAL_WIDGETS if theme=="charcoal" else DEFAULT_WIDGETS
 encoded=escape(json.dumps(defaults,separators=(",",":")),quote=True)
 out=f'<div class="mah-board" data-home-theme="{theme}" data-mah-defaults="{encoded}" data-mah-catalog="{widget_catalog(theme)}">'
 out+=header()
 out+='<section class="mah-welcome" aria-labelledby="mah-welcome-'+theme+'"><h1 id="mah-welcome-'+theme+'">Welcome Back</h1><p>Your Daily Toolkit for Clarity, Focus &amp; Progress</p></section>'
 out+='<section class="mah-check-in" aria-label="Daily Check-In and day streak">'+native_link("Daily Check-In","/dashboard/daily-check-in","mah-button mah-primary")+'<a class="mah-streak" href="/dashboard/daily-check-in" aria-label="Daily check-in streak"><span class="mah-count" aria-live="polite">—</span><span>Day Streak</span></a></section>'
 out+='<section class="mah-affirmation" aria-label="Today’s Affirmation"><h2 class="mah-affirmation-title">Today’s Affirmation</h2><p class="mah-affirmation-copy" aria-live="polite">Complete your Daily Check-In</p></section>'
 out+='<section class="mah-daily" aria-label="Daily Tools"><h2 class="mah-section-title">Daily Tools</h2><div class="mah-daily-grid">'+native_link("Daily Check-Off","/daily-routines","mah-button mah-ivory")+native_link("Achievement Center","/achievement-center","mah-button mah-ivory")+'</div></section>'
 out+='<section class="mah-widgets" aria-label="My Tools"><h2 class="mah-section-title">My Tools</h2><div class="mah-widget-grid">'
 for i,default in enumerate(defaults):
  label,url=WIDGETS[default]
  out+=f'<article class="mah-widget"><a class="mah-widget-link" href="{escape(url,quote=True)}" data-merchant-widget="{i}"><span class="mah-widget-label">{escape(label)}</span></a><a class="mah-widget-change" href="/all-tools?choose={i+1}" aria-label="Change {escape(label,quote=True)}" data-merchant-change="{i}">Change <span aria-hidden="true">›</span></a></article>'
 out+='</div></section>'
 out+=native_link("All Tools","/all-tools","mah-button mah-primary mah-all")
 return out+'</div>'

def tool_card(key,label,url,description):
 return f'<a class="mat-card" href="{escape(url,quote=True)}" data-tool-key="{key}"><strong>{escape(label)}</strong><span>{escape(description)}</span><span class="mah-arrow" aria-hidden="true">›</span></a>'

def tools_board(theme,choose=None):
 out=f'<div class="mat-board" data-tools-theme="{theme}">'+header(tools=True)
 out+='<h1 class="mat-title">All Tools</h1><p class="mat-choose" hidden>Select a tool for your home screen.</p>'
 titles={0:"Rumination Hub",3:"Sessions Hub",12:"Clarity & Well-Being Tools"}
 for start,end in ((0,3),(3,6),(6,12),(12,18)):
  title="Achievement Center" if start==6 else titles[start]
  out+=f'<section class="mat-category" aria-label="{escape(title,quote=True)}"><h2 class="mah-section-title">{escape(title)}</h2><div class="mat-grid">'
  if start==6:
   for key,label,url,description in GROUPED_TOOLS:out+=tool_card(key,label,url,description)
  else:
   for key,label,url in TOOLS[start:end]:
    display="Emotion vs. Logic (Reality Check)" if key=="emotion-logic" else label
    out+=tool_card(key,display,url,DESCRIPTIONS[key])
  out+='</div></section>'
 return out+'</div>'

def install_member_home_approved(root):
 dest=Path(root)/"static"/"approved-member";dest.mkdir(parents=True,exist_ok=True)
 # No active full-screen raster art or cropped widget overlays are installed.
 for name in ("home.css","home.js"):copyfile(SOURCE/name,dest/name)
 page=Path(root)/"dashboard"/"index.html";html=page.read_text()
 anchor='<div class="mh-champagne mh-exact-home"'
 if html.count(anchor)!=1:raise RuntimeError("Expected existing member homepage presentation")
 stage='<section class="mah-stage" aria-label="Member home">'+home_board("charcoal")+home_board("amethyst")+'<p id="mah-status" class="mah-sr" role="status"></p></section>'
 html=html.replace(anchor,stage+anchor,1)
 html=html.replace("</head>",f'<link rel="stylesheet" href="{ASSETS}home.css?v={presentation_token()}"><script defer src="{ASSETS}home.js?v={presentation_token()}"></script></head>',1)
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
  variant=theme if theme in ("charcoal","amethyst") else "amethyst"
  return HTMLResponse(f'<!doctype html><html lang="en" data-aneira-approved-tools="true" data-aneira-theme="{variant}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>ANEIRA · All Tools</title><link rel="stylesheet" href="{ASSETS}home.css?v={presentation_token()}"><script defer src="{ASSETS}home.js?v={presentation_token()}"></script></head><body class="mat-page"><main aria-label="All Tools">{tools_board(variant)}<p id="mah-status" class="mah-sr" role="status"></p></main></body></html>')
