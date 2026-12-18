"""Approved champagne member home artwork and live controls, scoped to /dashboard/."""
from html import escape
from pathlib import Path
import shutil
import re
from PIL import Image

ASSETS = "/static/member-home/garamond-master/exact/"

# Authenticated routes and approved live labels; no geometry or hit maps.
CARDS = {
    "checkin": ("/dashboard/daily-check-in", "Daily Check-In", ('Track your mood, sleep, focus', 'and daily intentions.')),
    "checkoff": ("/daily-routines", "Daily Check-Off", ('Build, manage and complete', 'your personalized routines', 'and daily action items.')),
    "achievement": ("/achievement-center", "Achievement Center", ('Goal Setting • Routine Setting', 'with Strategy', 'Track progress and achieve results.')),
    "reflection": ("/daily-reflections", "Daily Reflection Diary", ('Process your day, gain clarity', 'and capture key insights.')),
    "breathing": ("/breathing", "Breathing Bubble", ('Interactive breathing with affirmations and', 'acoustic-engineered soothing sounds', 'to calm, reset and regulate.')),
    "sleep": ("/sleep-suite", "Sleep Suite / Soundscapes", ('66 immersive soundscapes with a custom', 'mixer to create your ideal sleep,', 'rest or focus environment.')),
    "affirmations": ("/affirmations", "Intelligent Affirmations", ('AI-generated, personalized affirmations', 'designed for your current mood,', 'goals and life situation.')),
    "sessions": ("/interactive-journaling", "Sessions Hub", ('Interactive Journaling', 'Freestyle • Guided • Gratitude')),
    "rumination": ("/rumination-hub", "Rumination Hub", ('Cognitive Shuffle & Emotion vs. Logic', 'Interrupt overthinking, separate emotion from fact,', 'gain perspective and make empowered decisions.')),
    "chamber": ("/disengagement-chamber", "Disengagement Chamber", ('Release, redirect and detach from what', 'no longer serves your peace, boundaries', 'or growth.')),
    "grief": ("/grief-hub/", "Grief Hub", ('Compassionate, intelligent support', 'for processing loss, managing emotions', 'and navigating your healing journey.')),
    "dv": ("/dv-hub/", "Domestic Violence Hub", ('A safe, private space for education, validation,', 'safety planning and emotionally intelligent', 'support for those recovering from abuse.')),
}

# Coordinates measured from the newly supplied 1024 × 1536 JPEG; align hit targets
# to actual gold rims, not to text bounding boxes. Right/bottom are exclusive.
CARD_BOXES = {
    "checkin": (39, 418, 431, 534), "checkoff": (594, 418, 986, 534),
    "achievement": (38, 543, 433, 660), "reflection": (594, 544, 987, 660),
    "breathing": (38, 744, 507, 861), "sleep": (516, 744, 987, 861),
    "affirmations": (38, 868, 507, 987), "sessions": (516, 867, 987, 987),
    "rumination": (38, 992, 507, 1127), "chamber": (516, 992, 987, 1127),
    "grief": (38, 1218, 505, 1346), "dv": (516, 1218, 987, 1346),
}
EXACT_SLICES = {
    "header": (0,94), "affirmation": (94,343),
    "daily-heading": (343,416), "daily": (416,667),
    "core-heading": (667,742), "core-first": (742,863),
    "core-second": (863,989), "core-third": (989,1135),
    "support-heading": (1135,1217), "support": (1217,1352),
    "lotus": (1352,1536),
}


def _box(rect, band):
    l,t,r,b = rect
    y,end = EXACT_SLICES[band]
    return (f"left:{l/1024:.8%};top:{(t-y)/(end-y):.8%};"
            f"width:{(r-l)/1024:.8%};height:{(b-t)/(end-y):.8%}")


def _link(path, label, rect, band, attrs=""):
    return (f'<a href="{path}" style="{_box(rect,band)}" {attrs}>'
            f'<span class="am-master-sr">{escape(label)}</span></a>')


def _section(name, body="", tag="div", heading=None):
    t,b=EXACT_SLICES[name]
    return (f'<{tag} class="mh-extract mh-extract-{name}" data-source-y="{t}" '
            f'style="top:{t/1536:.9%};height:{(b-t)/1536:.9%}">'
            + (f'<h2 class="am-master-sr">{heading}</h2>' if heading else "") +
            (f'<img class="mh-mobile-band" src="{ASSETS}{name}.webp" alt="" aria-hidden="true">' if name in ("header","affirmation","daily-heading","core-heading","support-heading","lotus") else "") + body + f'</{tag}>')


def _cards(band, *keys):
    output=[]
    for key in keys:
        href,name,description=CARDS[key]
        if key == "achievement":
            mobile_lines = (" ".join(description[:2]), description[2])
        elif key == "sessions":
            mobile_lines = description
        elif key == "rumination":
            mobile_lines = (description[0], " ".join(description[1:]))
        else:
            mobile_lines = (" ".join(description),)
        output.append(
            f'<a href="{escape(href, quote=True)}" style="{_box(CARD_BOXES[key],band)}" data-home-tool="{key}">'
            f'<span class="am-master-sr">{escape(name + ". " + " ".join(description))}</span>'
            f'<span class="mh-mobile-copy" aria-hidden="true"><strong>{escape(name)}</strong>'
            + ''.join(f'<span>{escape(line)}</span>' for line in mobile_lines)
            + '</span></a>')
    return ''.join(output)


def _overlay(band, rect, html, cls, attrs=""):
    return f'<div class="mh-exact-value {cls}" style="{_box(rect,band)}" {attrs}>{html}</div>'


def _render(affirmation, streak):
    header="".join((_link("/dashboard/", "ANEIRA Home", (75,0,490,94), "header"),
                   _link("/dashboard/", "My ANEIRA", (513,0,783,94), "header"),
                   _link("/my-account", "My Account", (785,0,1024,94), "header", 'data-master-link="account"')))
    plaque=_overlay("affirmation",(160,202,864,321),re.sub(r">.*</div>$", "></div>", affirmation, count=1, flags=re.S),"mh-exact-affirmation")
    medal=(f'<a href="/dashboard/daily-check-in" aria-label="Check-In Streak" data-home-streak '
           f'style="{_box((430,448,595,640),"daily")}"><img class="mh-mobile-medal" src="/static/member-home/garamond-master/pieces/medallion.webp" alt="" aria-hidden="true"></a>')
    count=_overlay("daily",(462,509,563,605),streak,"mh-exact-count")
    breathing=_overlay("core-first",(55,779,496,812),"Interactive breathing with affirmations and",
                        "mh-exact-caption", 'aria-hidden="true"')
    rumination=_overlay("core-third",(55,1031,493,1072),"Cognitive Shuffle &amp; Emotion vs. Logic",
                         "mh-exact-caption", 'aria-hidden="true"')
    return (
        '<div class="mh-champagne mh-exact-home" data-member-home-champagne="20261217" '
        'data-approved-image="422e67a">' +
        f'<img class="mh-exact-artwork" src="{ASSETS}composition.webp" '
        'width="1024" height="1536" alt="" draggable="false" fetchpriority="high">' +
        _section("header",header, "header") +
        _section("affirmation",plaque,"section","Your Daily Affirmation") +
        '<nav aria-label="Daily Tools">' + _section("daily-heading",heading="Daily Tools") +
        _section("daily",_cards("daily","checkin","checkoff","achievement","reflection")+medal+count) +
        '</nav><nav id="tools" aria-label="Core Tools">' + _section("core-heading",heading="Core Tools") +
        _section("core-first",_cards("core-first","breathing","sleep")+breathing) +
        _section("core-second",_cards("core-second","affirmations","sessions")) +
        _section("core-third",_cards("core-third","rumination","chamber")+rumination) +
        '</nav><nav id="hubs" aria-label="Specialized Support Hubs">' +
        _section("support-heading",heading="Specialized Support Hubs") +
        _section("support",_cards("support","grief","dv")) + '</nav>' +
        _section("lotus",tag="footer") + '</div>'
    )


# Presentation adapter only: preserve the original check-in APIs, date selection,
# fetch timing, records, streak math and fallback behavior outside this homepage.
_GROUNDING_VIEW = r"""
function aneiraExactGrounding(raw, explicit){
 const full=String(raw||'').trim();
 const labels=[...ANEIRA_DAILY_GROUNDING_LEADS,'Grounding Affirmation'];
 const best=labels.map(label=>[full.toLowerCase().lastIndexOf(label.toLowerCase()),label])
                  .sort((a,b)=>b[0]-a[0])[0];
 const value=String(explicit||'').trim() || (best[0]>=0
    ? full.slice(best[0]+best[1].length).replace(/^[:\s]+/,'').trim() : full);
 // The canonical check-in writes one first-person statement (up to 105 chars).
 // Never show an unlabeled legacy mirror or synthesize replacement text here.
 return /^(?:I(?:['’]m|['’]ve|['’]ll|['’]d)?|My|Me|One deliberate step at a time carries me)\b/i.test(value)
        && !/daily mirror|grounding affirmation|\n|[.!?]\s+\S/i.test(value)
        && value.length<=105 ? value : '';
}
"""

def _install_grounding_view(root):
    path=root/"dashboard"/"member_home.js"
    script=path.read_text(encoding="utf-8")
    old="if(latest&&affirmationBox)renderDailyAffirmationParts(affirmationBox,latest.affirmation);"
    new=("if(latest&&affirmationBox){const checked=aneiraExactGrounding(latest.affirmation,latest.grounding_affirmation);"
         "if(affirmationBox.closest('.mh-exact-home'))affirmationBox.textContent=checked;"
         "else renderDailyAffirmationParts(affirmationBox,latest.affirmation);}")
    streak_hook=" if(streakCount)streakCount.textContent="
    if script.count(streak_hook)!=1:
        raise RuntimeError("Member homepage streak binding changed")
    line_end=script.index("\n",script.index(streak_hook))
    script=script[:line_end]+(
        "\n if(streakCount?.closest('.mh-exact-home'))"
        "streakCount.style.setProperty('--mh-count-size', Math.min(6.7, 16/streakCount.textContent.length)+'cqw');"
    )+script[line_end:]
    hook="function renderDailyAffirmationParts(target, original){"
    for required in (old,hook):
        if script.count(required)!=1:
            raise RuntimeError("Member homepage affirmation binding changed")
    script=script.replace(old,new,1).replace(hook,hook+(
        "\n if(target.closest('.mh-exact-home')){const checked=aneiraExactGrounding(original);"
        "if(checked)target.textContent=checked;return;}"),1)
    path.write_text(script+"\n"+_GROUNDING_VIEW,encoding="utf-8")


def install_champagne(root: Path, source: Path):
    html_path=root/"dashboard"/"index.html"
    css_path=root/"dashboard"/"member_home.css"
    html=html_path.read_text(encoding="utf-8")
    marker='data-member-home-champagne="20261217"'
    if marker in html:
        return
    start=html.index('<div class="am-master-stage am-horizontal-master am-garamond-master"')
    # The legacy account document and hidden records are retained, including
    # their independent view switch and legacy navigation.
    end=html.index('<div class="am-lower-master"',start)
    stage=html[start:end]
    aff=re.findall(r'<div id="am-affirmation"[^>]*>.*?</div>',stage,re.S)
    count=re.findall(r'<strong id="am-checkin-streak-count"[^>]*>.*?</strong>',stage,re.S)
    if len(aff)!=1 or len(count)!=1 or not stage.rstrip().endswith('</div>'):
        raise RuntimeError("Missing approved member-home dynamic fields")
    html=html[:start]+_render(aff[0],count[0])+html[end:]
    html,n=re.subn(r'(/dashboard/member_home\.css)(?:\?[^"<>]*)?',r'\1?v=20261218-viewport-fit',html,count=1)
    if n!=1:
        raise RuntimeError("Missing member-home stylesheet")
    # Let the browser keep device chrome outside the artwork; do not pad or stretch the header.
    html=html.replace("initial-scale=1,viewport-fit=cover", "initial-scale=1",1)
    target=root/"static"/"member-home"/"garamond-master"
    exact = target / "exact"
    exact.mkdir(parents=True, exist_ok=True)
    for asset in ("composition", "header", "affirmation", "daily-heading", "core-heading", "support-heading", "lotus"):
        shutil.copyfile(source/"exact"/f"{asset}.webp", exact/f"{asset}.webp")
    # Extend only the outermost source-pixel columns beside the independently
    # proportioned bands. Ornament and lettering are never resized or repeated.
    for name in ("header", "affirmation", "daily-heading", "core-heading", "support-heading", "lotus"):
        with Image.open(exact / f"{name}.webp") as band:
            w, h = band.size
            for side, x in (("left", 0), ("right", w - 1)):
                band.crop((x, 0, x+1, h)).save(exact / f"{name}-edge-{side}.png", format="PNG")
    for asset in (source/"exact").glob("mobile-bg-*.webp"):
        shutil.copyfile(asset,exact/asset.name)
    for asset in (source/"pieces").glob("*.webp"):
        destination=target/"pieces"/asset.name
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(asset,destination)
    shutil.copyfile(source/"eb-garamond-variable.woff2",target/"eb-garamond-variable.woff2")
    css_path.write_text(css_path.read_text(encoding="utf-8")+"\n"+(source/"champagne.css").read_text(encoding="utf-8"),encoding="utf-8")
    html=re.sub(r'(/dashboard/member_home\.js)(?:\?[^"<>]*)?', r'\1?v=20261218-viewport-fit',html,count=1)
    _install_grounding_view(root)
    html_path.write_text(html,encoding="utf-8")
