"""Presentation-only integration: a late same-origin stylesheet on HTML pages.
No route, authentication, entitlement, payment, intelligence, or content changes.
The user's global theme uses an independent existing encrypted record key.
"""
from __future__ import annotations
import logging
import re
from pathlib import Path
from shutil import copy2, copytree
from starlette.requests import Request
from urllib.parse import parse_qs
from starlette.concurrency import run_in_threadpool

LOG = logging.getLogger(__name__)
UI = Path(__file__).with_name("luxury_ui")
THEME_EDGE_COLORS = {"burgundy": b"#490615", "charcoal": b"#242427", "botanical": b"#102D23", "amethyst": b"#2D1133"}
THEMES = frozenset(THEME_EDGE_COLORS)
LINK = b'<link rel="stylesheet" href="/static/luxury/fonts.css"><link rel="stylesheet" href="/static/luxury/master.css?v=20261227-viewport-fit"><link rel="stylesheet" href="/static/luxury/art.css?v=20261220-final"><link rel="stylesheet" href="/static/luxury/integration.css?v=20261227-viewport-fit"><link rel="stylesheet" href="/static/luxury/public-safe.css?v=20261221-signoff">'
HTML = re.compile(rb"<html\b[^>]*>", re.I)
HEAD = re.compile(rb"</head\s*>", re.I)
ORG_BODY_START = re.compile(rb"<(?:body|main|div|section|header|form|h[1-6])\b", re.I)
THEME_COLOR_META = re.compile(
    rb"""<meta\b(?=[^>]*\sname\s*=\s*(?:"theme-color"|'theme-color'|theme-color(?=\s|/?>)))[^>]*>""",
    re.I,
)
HEAD_TOKENS = re.compile(
    rb"<!--.*?-->|<(script|style|template)\b[^>]*>.*?</\1\s*>|<meta\b[^>]*>",
    re.I | re.S,
)

def _remove_chrome_meta(head):
    return HEAD_TOKENS.sub(
        lambda tag: b"" if THEME_COLOR_META.fullmatch(tag.group()) else tag.group(),
        head,
    )

THEME_ATTR = re.compile(rb'\sdata-aneira-(?:theme|mode|surface)="[^"]*"', re.I)
PROTECTED = ("/grief-hub", "/dv-hub", "/assessments", "/education", "/emotions", "/rcdi", "/ipsd", "/integrated-assessment", "/aneira-triggered", "/i-feel-triggered", "/recovery-studio/triggered", "/recovery-studio/affirmations", "/journal-studio")
IMMERSIVE = ("/breathing-bubble", "/sleep-suite", "/recovery-studio/sleep-breathing-suite")
ARTWORK = ("/dashboard/daily-check-in", "/dashboard/daily-checkin", "/daily-check-in", "/interactive-journaling", "/daily-reflections", "/affirmations", "/dashboard/affirmation-calibrator", "/disengagement-chamber", "/stillness-key", "/betrayal-recovery")
PUBLIC = ("/login", "/create-account", "/register", "/membership", "/contact", "/terms", "/privacy", "/terms-of-service", "/privacy-policy", "/preview", "/organizations", "/organization")

def prefix(path, choices):
    return any(path == p or path.startswith(p + "/") for p in choices)

def load_global_theme(storage, user):
    if user is None:
        return "burgundy"
    saved = storage.load(user, "member_account_profile", "global_theme") or {}
    theme = saved.get("theme")
    return theme if theme in THEMES else "burgundy"

def page_mode(path, body):
    path = path.rstrip("/") or "/"
    lower = body.lower()
    if prefix(path, PROTECTED) or b'data-aneira-layout="dashboard-grief-hub"' in lower or b'data-aneira-layout="dv-hub-index"' in lower:
        return "specialized"
    if path == "/" or prefix(path, PUBLIC) or (prefix(path, ("/static",)) and any(x in path.lower() for x in ("login", "landing", "contact", "privacy", "terms", "membership"))):
        return "public"
    if path in ("/dashboard", "/app") or b"mh-exact-home" in lower:
        return "artwork"
    if prefix(path, IMMERSIVE) or any(x in lower for x in (b'class="breathing-hub',b'id="lotusstage"')):
        return "immersive"
    if prefix(path, ARTWORK) or any(x in lower for x in (b'class="mh-exact-home',b'id="dc-locked"',b'id="am-machine"',b'data-sessions-master=',b'class="lg-stage')):
        return "artwork"
    if prefix(path, ("/my-account", "/achievement-center", "/goals", "/dashboard/toolbox-routines", "/daily-routines", "/dashboard/check-in-patterns", "/dashboard/toolbox-goals")):
        return "native"
    # Unknown legacy pages inherit tokens and safe sizing, not blind palette
    # or control overrides: their native selector audit is still required.
    return "legacy"

ARTWORK_VIEWPORT_SCRIPT = b'<script defer src="/static/luxury/artwork-viewport.js?v=20261227-viewport-fit"></script>'

def _artwork_viewport_resources(body: bytes, stylesheet: bytes) -> bytes:
    """Only known single-screen raster boards receive the shared measurement.
    Update that page's stylesheet version to avoid a stale mobile cache."""
    if not HEAD.search(body):
        return body
    pattern = rb'(href=["\']' + re.escape(stylesheet) + rb')(?:\?[^"\']*)?(["\'])'
    body = re.sub(pattern, lambda m: m.group(1) + b'?v=20261227-viewport-fit' + m.group(2), body, count=1)
    if ARTWORK_VIEWPORT_SCRIPT not in body:
        body = HEAD.sub(lambda m: ARTWORK_VIEWPORT_SCRIPT + m.group(), body, count=1)
    return body

def decorate_html(body: bytes, path: str, theme: str) -> bytes:
    match = HTML.search(body)
    end = HEAD.search(body)
    # Owner-approved exact-image entry pages already contain their full UI.
    entry_path = path.rstrip("/") or "/"
    if match and b'data-aneira-approved-entry="true"' in match.group() and entry_path in ("/", "/login", "/static/approved-public/home.html", "/static/approved-public/signin.html"):
        if entry_path in ("/login", "/static/approved-public/signin.html") and b'class="entry-login' in body and b'member-signin' in body:
            return _artwork_viewport_resources(body, b"/static/approved-public/entry.css")
        return body
    if match and b'data-aneira-approved-tools="true"' in match.group() and entry_path == "/all-tools":
        if b'body class="mat-page"' in body and b'mat-board' in body:
            return _artwork_viewport_resources(body, b"/static/approved-member/home.css")
        return body
    # Member Breathing Bubble owns its library and immersive presentation.
    if match and b'data-aneira-breathing-library="true"' in match.group() and entry_path == "/breathing-bubble":
        chosen = theme if theme in ("charcoal","amethyst","botanical") else "charcoal"
        tag = THEME_ATTR.sub(b"", match.group())
        tag = tag[:-1] + f' data-aneira-theme="{chosen}">'.encode("ascii")
        body=body[:match.start()]+tag+body[match.end():]
        palette={"charcoal":b"#080808","amethyst":b"#2d1133","botanical":b"#102d23"}
        return body.replace(b'<meta name="theme-color" content="#2D1E3E">',b'<meta name="theme-color" content="'+palette[chosen]+b'">',1)
    # Daily Check-In uses its own verified native charcoal presentation.
    # Do not inject global theme, artwork, or CSS into this marked page.
    if match and b'data-aneira-daily-checkin-native="true"' in match.group() and entry_path in ("/dashboard/daily-check-in", "/dashboard/daily-checkin", "/daily-check-in", "/dashboard/daily_checkin.html"):
        return body
    # The scoped Achievement Center owns its complete stylesheet and fixed palette.
    if match and b'data-aneira-achievement-shell="true"' in match.group() and prefix(entry_path, ("/achievement-center",)):
        return body
    # The approved native Daily Check-Off has its own full-scoped sheet, including dialogs.
    # Only the installed exact routine page qualifies; unrelated themes and routes are unchanged.
    if match and entry_path in ("/daily-routines", "/dashboard/toolbox-routines", "/dashboard/toolbox-routines.html") and b'id="aneira-routines-luxe-css"' in body and b'data-toolbox="routines"' in body:
        tag = THEME_ATTR.sub(b"", match.group())
        tag = tag[:-1] + b' data-aneira-theme="charcoal">'
        return body[:match.start()] + tag + body[match.end():]
    # The two original organization forms are full documents that omit optional
    # HTML/head tags. Preserve every original byte of content and script.
    # Add only an explicit document tag for these known routes.
    org_form = path.rstrip("/") in ("/organizations/admin", "/organizations/enroll")
    if not match and org_form:
        doctype = re.match(rb"\s*(?:<!doctype\s+html[^>]*>)?", body, re.I)
        offset = doctype.end()
        body = body[:offset] + b"<html>" + body[offset:]
        match = HTML.search(body)
    if not match or (end and match.end() >= end.start()):
        return body
    if not end and not org_form:
        return body
    if entry_path in ("/daily-routines","/dashboard/toolbox-routines","/dashboard/toolbox-routines.html"):
        theme = "charcoal"
    mode = page_mode(path, body)
    theme = theme if theme in THEMES else "burgundy"
    # Specialized tools retain their original colors irrespective of selection.
    chosen = "protected" if mode == "specialized" else theme
    tag = THEME_ATTR.sub(b"", match.group())
    if b"data-aneira-luxury=" not in tag.lower():
        tag = tag[:-1] + b' data-aneira-luxury="standard">'
    clean=path.rstrip("/") or "/"
    surface="standard"
    if clean=="/" or clean=="/static/public_landing.html":surface="landing"
    elif clean in ("/login","/static/public_login.html"):surface="login"
    elif clean in ("/contact","/static/contact.html"):surface="contact"
    elif prefix(clean,("/organizations","/organization")):surface="organization"
    elif clean=="/build-your-future/index.html":surface="future"
    elif clean=="/recovery-studio/index.html":surface="recovery-index"
    tag = tag[:-1] + f' data-aneira-theme="{chosen}" data-aneira-mode="{mode}" data-aneira-surface="{surface}">'.encode("ascii")
    body = body[:match.start()] + tag + body[match.end():]
    # Only the actual member homepage opts into the iOS safe area. Existing
    # viewport directives (including accessibility/zoom settings) are retained.
    if chosen in THEMES and clean in ("/dashboard", "/app") and b"mh-exact-home" in body and b"data-aneira-account-view" not in tag:
        meta = re.compile(rb"<meta\b[^>]*>", re.I)
        viewport_name = re.compile(rb"\bname\s*=\s*(['\"])viewport\1", re.I)
        content_attr = re.compile(rb"(\bcontent\s*=\s*)(['\"])(.*?)\2", re.I)
        found_viewport = False
        def home_meta(m):
            nonlocal found_viewport
            value = m.group()
            if viewport_name.search(value):
                attr = content_attr.search(value)
                if attr:
                    found_viewport = True
                    directives = [x.strip() for x in attr.group(3).split(b",") if x.strip()]
                    directives = [x for x in directives if not re.match(rb"viewport-fit\s*=", x, re.I)]
                    new_content = b", ".join(directives + [b"viewport-fit=cover"])
                    return value[:attr.start(3)] + new_content + value[attr.end(3):]
            return value
        body = meta.sub(home_meta, body)
        if not found_viewport:
            additions = b'<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">'
            body = HEAD.sub(lambda m: additions + m.group(), body, count=1)
    if chosen in THEMES and b'aneira-luxe-diary' in body:
        for name in ("cover","open-book"):
            original=f'/dashboard/aneira-diary-assets/approved-{name}.jpg'.encode()
            derivative=f'/static/luxury/art/{chosen}/diary-approved-{name}.webp'.encode()
            # Only replace SVG image href attributes, not controller scripts.
            body=body.replace(b'<image href="'+original+b'"',b'<image href="'+derivative+b'"')
    if LINK not in body:
        if HEAD.search(body):
            body = HEAD.sub(lambda m: LINK + m.group(), body, count=1)
        else:
            # Stylesheet links are body-ok. For omitted head tags, append
            # after all existing styling but before the optional document end.
            closing = re.search(rb"</body\s*>|</html\s*>", body, re.I)
            offset = closing.start() if closing else len(body)
            body = body[:offset] + LINK + body[offset:]
    # Keep browser/system chrome aligned on every themed document. Never
    # override a protected hub, change the viewport, or edit its body/content.
    if chosen in THEMES:
        chrome = b'<meta name="theme-color" content="' + THEME_EDGE_COLORS[chosen] + b'">'
        head_end = HEAD.search(body)
        if head_end:
            prefix_bytes = body[:head_end.start()]
            # Only parse the head: application markup and JS literals stay intact.
            body = _remove_chrome_meta(prefix_bytes) + chrome + body[head_end.start():]
        elif org_form:
            # The two organization documents rely on the HTML implicit head.
            root_end = HTML.search(body).end()
            first_body = ORG_BODY_START.search(body, root_end)
            implicit_head_end = first_body.start() if first_body else root_end
            body = (body[:root_end] + chrome + _remove_chrome_meta(body[root_end:implicit_head_end])
                    + body[implicit_head_end:])
    if prefix(entry_path, ("/rumination-hub",)) and b"onyx-viewport" in body and b"onyx_artwork.css" in body:
        body = _artwork_viewport_resources(body, b"/rumination-hub/static/onyx_artwork.css")
    return body

def decorate_support_mobile(body: bytes, path: str, query: str = "") -> bytes:
    """Apply the narrow, fixed palette for each protected support room."""
    match = HTML.search(body)
    head_end = HEAD.search(body)
    if not match or not head_end or b'data-aneira-support-edge=' in match.group():
        return body
    family = b"grief" if prefix(path, ("/grief-hub",)) else b"dv"
    via_dv = path.rstrip("/") in ("/interactive-journaling", "/interactive-journaling/index.html") and parse_qs(query).get("via") == ["dv-hub"]
    if not prefix(path, PROTECTED) and not via_dv:
        return body
    tagged = match.group()[:-1] + b' data-aneira-support-edge="' + family + b'">'
    body = body[:match.start()] + tagged + body[match.end():]
    head_end = HEAD.search(body)
    edge = b"#400119" if family == b"grief" else b"#190724"
    head = _remove_chrome_meta(body[:head_end.start()])
    links = (b'<meta name="theme-color" content="' + edge + b'">'
             b'<link rel="stylesheet" href="/static/luxury/protected-mobile.css?v=20261221-1">')
    return head + links + body[head_end.start():]


class LuxuryHTMLMiddleware:
    """Only transform complete, uncompressed, successful HTML GET responses.
    Other messages, cookies, CSP and status are passed through. No body parser,
    JavaScript rewriting, production calls, or authorization decision.
    """
    def __init__(self, app, storage):
        self.app, self.storage = app, storage

    async def __call__(self, scope, receive, send):
        path = scope.get("path", "")
        if scope["type"] != "http" or scope.get("method") != "GET" or prefix(path, ("/api", "/admin", "/member-account-static")) or (prefix(path, ("/static",)) and not path.lower().endswith(".html")):
            return await self.app(scope, receive, send)
        pending = None
        chunks = []
        size = 0
        async def forward(message):
            nonlocal pending, size
            if message["type"] == "http.response.start":
                headers = dict(message["headers"])
                if (message["status"] == 200 and b"text/html" in headers.get(b"content-type", b"").lower()
                    and not headers.get(b"content-encoding") and not headers.get(b"content-range")
                    and b"attachment" not in headers.get(b"content-disposition",b"").lower()):
                    pending = message
                    return
            if pending is None:
                return await send(message)
            if message["type"] != "http.response.body":
                await send(pending)
                pending = None
                for old in chunks:
                    await send(old)
                chunks.clear()
                return await send(message)
            chunks.append(message)
            size += len(message.get("body", b""))
            # Fail open for unexpectedly large or streaming documents.
            if size > 8 * 1024 * 1024:
                await send(pending)
                pending = None
                for old in chunks:
                    await send(old)
                chunks.clear()
                return
            if message.get("more_body", False):
                return
            original = b"".join(x.get("body", b"") for x in chunks)
            theme = "burgundy"
            user = None
            try:
                token = Request(scope).cookies.get("aneira_session")
                if token:
                    user = await run_in_threadpool(self.storage.identify, token)
                    if user is not None:
                        theme = await run_in_threadpool(load_global_theme, self.storage, user)
            except Exception:
                LOG.warning("Global appearance could not be loaded; using default")
            body = decorate_html(original, path, theme)
            body = decorate_support_mobile(body, path, scope.get("query_string", b"").decode("latin-1"))
            if body != original:
                headers = [(k,v) for k,v in pending["headers"] if k.lower() not in (b"content-length",b"etag",b"last-modified",b"cache-control")]
                headers.extend([(b"content-length",str(len(body)).encode()),(b"cache-control",b"private, no-store")])
                pending = {**pending, "headers":headers}
            await send(pending)
            pending = None
            chunks.clear()
            await send({"type":"http.response.body","body":body,"more_body":False})
        # Uvicorn sends file bodies normally. Suppress pathsend optimisation so
        # file-backed HTML gets the same injection as HTMLResponse templates.
        adjusted = dict(scope)
        adjusted["extensions"] = {k:v for k,v in scope.get("extensions",{}).items() if k != "http.response.pathsend"}
        await self.app(adjusted, receive, forward)

def install_luxury_presentation(app, storage, root):
    target = Path(root) / "static" / "luxury"
    target.mkdir(parents=True, exist_ok=True)
    for name in ("master.css","fonts.css","lotus-gilt.svg","integration.css","public-safe.css","protected-mobile.css","artwork-viewport.js"):
        copy2(UI / name, target / name)
    copytree(UI / "fonts", target / "fonts", dirs_exist_ok=True)
    from aneira_luxury_art import build_art
    build_art(root, target)
    app.add_middleware(LuxuryHTMLMiddleware, storage=storage)
