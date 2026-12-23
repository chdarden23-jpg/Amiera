"""Presentation-only integration: a late same-origin stylesheet on HTML pages.
No route, authentication, entitlement, payment, intelligence, or content changes.
The user's global theme uses an independent existing encrypted record key.
"""
from __future__ import annotations
import logging
import base64
import hashlib
import json
import re
from pathlib import Path
from shutil import copy2, copytree
from starlette.requests import Request
from starlette.concurrency import run_in_threadpool

LOG = logging.getLogger(__name__)
UI = Path(__file__).with_name("luxury_ui")
from aneira_authorized_palette import EDGE_COLORS as THEME_EDGE_COLORS
THEMES = frozenset(THEME_EDGE_COLORS)
_INTERNAL_SPEC = json.loads((UI / "owner-four-originals.json").read_text(encoding="utf-8"))
_INTERNAL_EDGE = {key: item["dark"].encode("ascii") for key, item in _INTERNAL_SPEC["themes"].items()}
PUBLIC_LINK = b'<link rel="stylesheet" href="/static/luxury/fonts.css"><link rel="stylesheet" href="/static/luxury/public-brand-master.css?v=20261223-restored"><link rel="stylesheet" href="/static/luxury/art.css?v=20261223-authorized-palettes"><link rel="stylesheet" href="/static/luxury/public-brand-integration.css?v=20261223-restored">'
LINK = b'<link rel="stylesheet" href="/static/luxury/fonts.css"><link rel="stylesheet" href="/static/luxury/internal-layout.css?v=20261223-reference-art2"><script defer src="/static/luxury/universal.js?v=20261223-reference-art2"></script>'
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
IMMERSIVE = ("/breathing-bubble", "/sleep-suite", "/rumination", "/rumination-hub", "/cognitive-shuffle", "/emotion-vs-logic", "/reality-check", "/recovery-studio/sleep-breathing-suite")
ARTWORK = ("/dashboard/daily-check-in", "/dashboard/daily-checkin", "/daily-check-in", "/interactive-journaling", "/daily-reflections", "/affirmations", "/dashboard/affirmation-calibrator", "/disengagement-chamber", "/stillness-key", "/betrayal-recovery")
PUBLIC = ("/login", "/create-account", "/register", "/membership", "/contact", "/terms", "/privacy", "/terms-of-service", "/privacy-policy", "/preview", "/organizations", "/organization")

def prefix(path, choices):
    return any(path == p or path.startswith(p + "/") for p in choices)

def load_global_theme(storage, user):
    if user is None:
        return "botanical"
    saved = storage.load(user, "member_account_profile", "global_theme") or {}
    theme = saved.get("theme")
    return theme if theme in THEMES else "botanical"

def page_mode(path, body):
    path = path.rstrip("/") or "/"
    lower = body.lower()
    if prefix(path, PROTECTED) or b'data-aneira-layout="dashboard-grief-hub"' in lower or b'data-aneira-layout="dv-hub-index"' in lower:
        return "specialized"
    if path == "/" or prefix(path, PUBLIC) or (prefix(path, ("/static",)) and any(x in path.lower() for x in ("login", "landing", "contact", "privacy", "terms", "membership"))):
        return "public"
    if path in ("/dashboard", "/app") or b"mh-exact-home" in lower:
        return "artwork"
    if prefix(path, IMMERSIVE) or any(x in lower for x in (b'class="breathing-hub',b'id="lotusstage"',b'class="rc-master',b'id="shuffle-stage"')):
        return "immersive"
    if prefix(path, ARTWORK) or any(x in lower for x in (b'class="mh-exact-home',b'id="dc-locked"',b'id="am-machine"',b'data-sessions-master=',b'class="lg-stage')):
        return "artwork"
    if prefix(path, ("/my-account", "/achievement-center", "/goals", "/dashboard/toolbox-routines", "/daily-routines", "/dashboard/check-in-patterns", "/dashboard/toolbox-goals")):
        return "native"
    # Unknown legacy pages inherit tokens and safe sizing, not blind palette
    # or control overrides: their native selector audit is still required.
    return "legacy"

FRAME_LAYOUTS = {
    "dashboard-index": "dashboard", "dashboard-daily-checkin": "checkin",
    "dashboard-checkin-patterns": "patterns", "dashboard-toolbox-routines": "routines",
    "dashboard-toolbox-goals": "dv-goals", "dv-hub-index": "dv-home",
    "dashboard-grief-hub": "grief", "assessments-index": "assessments",
    "static-education-hub": "education", "static-reader": "reader",
    "static-reader-module02": "reader", "static-reader-module03": "reader",
    "static-module03-tool": "education-tool", "interactive-journal": "sessions",
    "emotions-index": "emotions", "integrated-assessment-index": "assessment",
    "rcdi-index": "assessment", "ipsd-index": "assessment", "journal-studio-index": "atelier",
    "aneira-triggered-index": "triggered", "aneira-triggered-studio": "recovery",
    "aneira-affirmations-index": "dv-affirmations", "recovery-studio-index": "recovery-index",
    "recovery-studio-ocean-night-sky-index": "ocean", "breathing-hub-breathing-bubble": "breathing",
    "sleep-suite-index": "sleep", "static-public-landing": "public-home",
    "static-public-login": "login", "static-contact": "contact", "create-account": "registration",
    "static-privacy-policy": "legal", "static-terms-of-service": "legal",
    "static-org-v2": "org", "static-org-admin-v2": "org-form", "static-org-enroll-v2": "org-form",
    "organization-index": "organization", "build-your-future-index": "future",
    "static-admin": "admin", "static-index": "legacy-home", "membership-index":"membership",
    "dashboard-toolbox-reflections":"diary",
}

def frame_family(path, body):
    p = path.rstrip("/") or "/"
    if p in ("/dashboard", "/app", "/dashboard/index.html") and b'data-owner-home="20261223"' in body and b'data-aneira-account-view=' not in body:
        return None
    if p == "/dashboard/all-tools" and b'data-owner-tools="20261223"' in body:
        return "all-tools"
    if p == "/my-account" or b'data-aneira-account-view=' in body:
        return "account"
    if p == "/achievement-center":
        return "achievement-home"
    if prefix(p, ("/achievement-center", "/goals")):
        return "achievement"
    if prefix(p, ("/rumination-hub/acoustic",)):
        return "acoustic"
    if p in ("/rumination-hub/emotion-vs-logic","/emotion-vs-logic","/emotion-versus-logic"):
        return "reality"
    if p in ("/rumination","/rumination-hub"):
        return "rumination"
    if p in ("/dashboard/daily-check-in","/dashboard/daily-checkin","/daily-check-in") and b'id="dc-locked"' in body:
        return "checkin"
    if prefix(p, ("/affirmations",)) or (p=="/dashboard/affirmation-calibrator" and b'id="am-v2"' in body):
        return "affirmation"
    if prefix(p, ("/education/module03/tools",)):
        return "education-tool"
    if p == "/stillness-key":
        return "stillness"
    if prefix(p, ("/betrayal-recovery",)):
        return "betrayal"
    if prefix(p, ("/disengagement-chamber",)):
        return "chamber"
    if p == "/daily-reflections":
        return "diary"
    if p in ("/organizations/admin","/organizations/enroll","/static/org_admin_v2.html","/static/org_enroll_v2.html"):
        return "org-form"
    if p in ("/dashboard","/app") and b"mh-exact-home" in body:
        return "dashboard"
    match = re.search(rb'data-aneira-layout="([^"]+)"', body)
    if match:
        return FRAME_LAYOUTS.get(match.group(1).decode("ascii",errors="ignore"))
    return None

def decorate_html(body: bytes, path: str, theme: str, authenticated: bool = False) -> bytes:
    # Only the two owner-authorized external pages bypass shared member styling.
    if (path.rstrip("/") or "/") in ("/login", "/static/public_login.html"):
        from aneira_public_home_approved import decorate_external_login
        return decorate_external_login(body)
    # The public owner-approved image is a fixed presentation, never a member theme.
    # Keep its controls and assets isolated from all member palette selection.
    if (path.rstrip("/") in ("", "/static/public_landing.html")
            and b'data-owner-public-home="20261223"' in body):
        body = re.sub(
            rb'<link\b[^>]*\bhref=["\']/static/aneira_(?:responsive|desktop)\.css(?:\?[^"\']*)?["\'][^>]*>',
            b"", body, flags=re.I)
        from aneira_public_home_approved import external_viewport
        return external_viewport(body)
    match = HTML.search(body)
    end = HEAD.search(body)
    # The two original organization forms are full documents that omit optional
    # HTML/head tags. Preserve every original byte of content and script.
    # Add only an explicit document tag for these known routes.
    org_form = path.rstrip("/") in ("/organizations/admin", "/organizations/enroll", "/static/org_admin_v2.html", "/static/org_enroll_v2.html")
    if not match and org_form:
        doctype = re.match(rb"\s*(?:<!doctype\s+html[^>]*>)?", body, re.I)
        offset = doctype.end()
        body = body[:offset] + b"<html>" + body[offset:]
        match = HTML.search(body)
    if not match or (end and match.end() >= end.start()):
        return body
    if not end and not org_form:
        return body
    mode = page_mode(path, body)
    theme = theme if theme in THEMES else "botanical"
    # Every internal destination, including Grief and Domestic Violence,
    # inherits the selected palette. "specialized" identifies functional
    # structure only; it is never an appearance override.
    # Public sign-in and organization/EAP surfaces use fixed ANEIRA branding.
    # Account preferences apply only to member-facing presentation.
    clean_path = path.rstrip("/") or "/"
    fixed_login = clean_path in ("/login", "/static/public_login.html")
    fixed_org = prefix(clean_path, ("/organizations", "/organization")) or clean_path in (
        "/static/org_v2.html", "/static/org_enroll_v2.html", "/static/org_admin_v2.html")
    if fixed_login or fixed_org:
        mode = "public"
    chosen = "amethyst" if mode == "public" else theme
    tag = re.sub(rb'\sdata-an-(?:family|member)="[^"]*"', b"", THEME_ATTR.sub(b"", match.group()), flags=re.I)
    if b"data-aneira-luxury=" not in tag.lower():
        tag = tag[:-1] + b' data-aneira-luxury="standard">'
    clean=path.rstrip("/") or "/"
    surface="standard"
    if clean=="/" or clean=="/static/public_landing.html":surface="landing"
    elif clean in ("/login","/static/public_login.html"):surface="login"
    elif clean in ("/contact","/static/contact.html"):surface="contact"
    elif fixed_org:surface="organization"
    elif clean=="/build-your-future/index.html":surface="future"
    elif clean=="/recovery-studio/index.html":surface="recovery-index"
    tag = tag[:-1] + f' data-aneira-theme="{chosen}" data-aneira-mode="{mode}" data-aneira-surface="{surface}">'.encode("ascii")
    # Public landing, authentication, enrollment and legal pages retain the pre-rollout presentation.
    family = None if mode == "public" else frame_family(path, body)
    presentation_link = PUBLIC_LINK if mode == "public" else LINK
    if mode != "public" and b'data-owner-four-originals=' not in tag:
        tag = tag[:-1] + b' data-owner-four-originals="20261223">'
    owner_home = clean in ("/dashboard", "/app", "/dashboard/index.html") and b'data-owner-home="20261223"' in body and b'data-aneira-account-view=' not in body
    if authenticated and mode != "public" and not owner_home and not family:
        family = "native"
    if owner_home:
        presentation_link += b'<script defer src="/static/member-home/owner-home/home.js?v=20261223-global"></script>'
    if family=="checkin" and b'data-owner-checkin="20261223"' in body:
        presentation_link = presentation_link.replace(b"universal.js?v=20261223-native-player-controls",b"universal.js?v=20261223-owner-checkin")
        presentation_link += b'<link rel="stylesheet" href="/static/owner-checkin/owner.css?v=20261223-authorized-palettes">'
    owner_frame = ((family=="all-tools" and b'data-owner-tools="20261223"' in body) or
                   (family=="checkin" and b'data-owner-checkin="20261223"' in body))
    if owner_home or owner_frame:
        # Paint the actual root canvas before external sheets execute;
        # Safari uses this canvas and theme-color for its surrounding chrome.
        # Preserve any pre-existing inline style and scope to owner art only.
        edge = _INTERNAL_EDGE[chosen]
        style = b'--owner-viewport-edge:' + edge + b';background-color:' + edge + b'!important;background-image:none!important;color-scheme:dark!important;'
        existing_style = re.search(rb"\sstyle\s*=\s*(['\"])(.*?)\1", tag, re.I|re.S)
        if existing_style:
            tag = tag[:existing_style.end(2)] + b';' + style + tag[existing_style.end(2):]
        else:
            tag = tag[:-1] + b' style="' + style + b'">'
        tag = tag[:-1] + b' data-owner-viewport="1">'
        presentation_link += b'<link rel="stylesheet" href="/static/owner-tools/frame-mobile.css?v=20261223-responsive-viewport2">'
    if owner_frame:
        presentation_link = presentation_link.replace(b"universal.js?v=20261223-native-player-controls",b"universal.js?v=20261223-owner-viewport").replace(b"universal.js?v=20261223-owner-checkin",b"universal.js?v=20261223-owner-viewport")
    if family:
        tag = tag[:-1] + f' data-an-family="{family}" data-an-member="{int(authenticated)}">'.encode("ascii")
    body = body[:match.start()] + tag + body[match.end():]
    # Browser-managed safe areas for owner-selected artwork; no extra insets. Existing
    # viewport directives (including accessibility/zoom settings) are retained.
    if chosen in THEMES and (owner_frame or (clean in ("/dashboard", "/app", "/dashboard/index.html") and (b"mh-exact-home" in body or b'data-owner-home="20261223"' in body) and b"data-aneira-account-view" not in tag)):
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
                    new_content = b", ".join(directives + [b"viewport-fit=auto"])
                    return value[:attr.start(3)] + new_content + value[attr.end(3):]
            return value
        body = meta.sub(home_meta, body)
        if not found_viewport:
            additions = b'<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=auto">'
            body = HEAD.sub(lambda m: additions + m.group(), body, count=1)
    if chosen in THEMES and b'aneira-luxe-diary' in body:
        for name in ("cover","open-book"):
            original=f'/dashboard/aneira-diary-assets/approved-{name}.jpg'.encode()
            derivative=f'/static/luxury/art/{chosen}/diary-approved-{name}.webp'.encode()
            # Only replace SVG image href attributes, not controller scripts.
            body=body.replace(b'<image href="'+original+b'"',b'<image href="'+derivative+b'"')
    if family=="checkin" and owner_frame:
        body=body.replace(b'/static/checkin-themes/appearance.js?v=approved-1536',b'/static/checkin-themes/appearance.js?v=20261223-owner-viewport')
    if family=="checkin":
        # The original result image is preloaded before the form is used.
        # Keep that behavior for the actual account-colored derivative as
        # well, rather than showing an unpainted result on the first reveal.
        original=b'/static/checkin-master/mirror-complete.png'
        derivative=f'/static/luxury/art/{chosen}/checkin-mirror-complete.webp'.encode("ascii")
        for attr in (b'href',b'src'):
            body=body.replace(attr+b'="'+original+b'"',attr+b'="'+derivative+b'"')
    if presentation_link not in body:
        if HEAD.search(body):
            body = HEAD.sub(lambda m: presentation_link + m.group(), body, count=1)
        else:
            # Stylesheet links are body-ok. For omitted head tags, append
            # after all existing styling but before the optional document end.
            closing = re.search(rb"</body\s*>|</html\s*>", body, re.I)
            offset = closing.start() if closing else len(body)
            body = body[:offset] + presentation_link + body[offset:]
    # Keep browser/system chrome aligned on every themed document. Never
    # override a protected hub, change the viewport, or edit its body/content.
    if chosen in THEMES:
        edge = THEME_EDGE_COLORS[chosen] if mode == "public" else _INTERNAL_EDGE[chosen]
        chrome = b'<meta name="theme-color" content="' + edge + b'">'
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
    return body

def plain_presentation(body: bytes, path: str = "") -> bytes:
    """Attach the internal native layout marker and design system; public brand is excluded."""
    root = HTML.search(body)
    if path and (page_mode(path, body) == "public" or path.rstrip("/") in ("/static/org_v2.html", "/static/org_admin_v2.html", "/static/org_enroll_v2.html")):
        return body
    if not root or b'data-an-plain=' in root.group() or b'data-owner-public-home=' in root.group() or b'data-aneira-mode="public"' in root.group():
        return body
    tag = root.group()[:-1] + b' data-an-plain="1">'
    if b'data-owner-four-originals=' not in tag:
        tag = tag[:-1] + b' data-owner-four-originals="20261223">'
    if b'data-aneira-theme=' not in tag:
        tag = tag[:-1] + b' data-aneira-theme="botanical">'
    body = body[:root.start()] + tag + body[root.end():]
    links = b'<link rel="stylesheet" href="/static/luxury/owner-four-originals.css?v=20261223-reference-art3"><script defer src="/static/luxury/internal-labels.js?v=20261223-reference-art3"></script>'
    end = HEAD.search(body)
    if end:
        return body[:end.start()] + links + body[end.start():]
    return body + links

class LuxuryHTMLMiddleware:
    """Only transform complete, uncompressed, successful HTML GET responses.
    Other messages, cookies, CSP and status are passed through. No body parser,
    JavaScript rewriting, production calls, or authorization decision.
    """
    def __init__(self, app, storage):
        self.app, self.storage = app, storage

    async def __call__(self, scope, receive, send):
        path = scope.get("path", "")
        if scope["type"] != "http" or scope.get("method") != "GET" or prefix(path, ("/api", "/member-account-static")) or (prefix(path, ("/static",)) and not path.lower().endswith(".html")):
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
            theme = "botanical"
            authenticated = False
            try:
                token = Request(scope).cookies.get("aneira_session")
                if token:
                    user = await run_in_threadpool(self.storage.identify, token)
                    if user is not None:
                        authenticated = True
                        theme = await run_in_threadpool(load_global_theme, self.storage, user)
            except Exception:
                LOG.warning("Global appearance could not be loaded; using default")
            body = plain_presentation(decorate_html(original, path, theme, authenticated), path)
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

def _correct_amethyst_frame(source, destination):
    """Chromatic derivative only: preserve frame pixels outside rose hues,
    alpha, intrinsic dimensions, ornamental gold and all original geometry."""
    import numpy as np
    from PIL import Image
    from aneira_luxury_art import THEMES as ART_THEMES

    with Image.open(source) as opened:
        rgba = opened.convert("RGBA")
        original = np.array(rgba)
        hsv = np.array(rgba.convert("RGB").convert("HSV"))
        hue = hsv[..., 0].astype(np.float32) * (360 / 255)
        saturation = hsv[..., 1].astype(np.float32) / 255
        value = hsv[..., 2].astype(np.float32) / 255
        # Affect only violet-to-red/blush pixels, with a smooth edge.
        # The existing gold and champagne hues (yellow/orange) are untouched.
        def smooth(x):
            x = np.clip(x, 0, 1)
            return x * x * (3 - 2 * x)

        weight = np.maximum(smooth((hue - 278) / 12),
                            np.where(hue <= 12, smooth((12 - hue) / 8), 0))
        weight *= smooth((saturation - .01) / .04)
        target_hue, target_saturation = ART_THEMES["amethyst"]
        mapped = hsv.copy()
        mapped[..., 0] = round(target_hue * 255)
        mapped[..., 1] = np.minimum(mapped[..., 1], round(target_saturation * 255))
        purple = np.asarray(Image.fromarray(mapped, "HSV").convert("RGB"), dtype=np.float32)
        # Reuse the approved champagne highlight (#FFF0C4) for pale blush
        # reflections, retaining the original per-pixel brightness gradient.
        pale = smooth((value - .65) / .25) * smooth((.34 - saturation) / .22)
        champagne = value[..., None] * np.array([255, 240, 196], dtype=np.float32)
        themed = purple * (1 - pale[..., None]) + champagne * pale[..., None]
        corrected = original.copy()
        corrected[..., :3] = np.rint(original[..., :3] * (1 - weight[..., None])
                                     + themed * weight[..., None]).astype(np.uint8)
        # Unaffected pixels, including all existing gold hues, remain exact.
        assert np.array_equal(corrected[weight == 0], original[weight == 0])
        assert np.array_equal(corrected[..., 3], original[..., 3])
        Image.fromarray(corrected, "RGBA").save(destination, format="WEBP", lossless=True, method=2)
        with Image.open(destination) as verified:
            assert verified.size == rgba.size


def install_owner_reference_art(target):
    """Copy original-reference component assets, with fail-closed integrity checks."""
    source = UI / "reference-art"
    destination = target / "reference-art"
    manifest = json.loads((source / "manifest.json").read_text(encoding="utf-8"))
    expected = {f"{theme}-{part}.webp" for theme in THEMES
                for part in ("left", "right", "divider", "landscape", "cartouche", "footer", "satin")}
    expected.update(("universal-frame.webp", "universal-action.webp"))
    if set(manifest["assets"]) != expected:
        raise RuntimeError("ANEIRA owner reference component set is incomplete")
    # Validate all assets before publishing any of them.
    verified = {}
    for name, spec in manifest["assets"].items():
        data = (source / name).read_bytes()
        if len(data) != spec["bytes"] or hashlib.sha256(data).hexdigest() != spec["sha256"]:
            raise RuntimeError(f"ANEIRA owner reference asset checksum differs: {name}")
        verified[name] = data
    destination.mkdir(parents=True, exist_ok=True)
    for name, data in verified.items():
        (destination / name).write_bytes(data)
    copy2(source / "manifest.json", destination / "manifest.json")


def install_luxury_presentation(app, storage, root):
    target = Path(root) / "static" / "luxury"
    target.mkdir(parents=True, exist_ok=True)
    for name in ("fonts.css","lotus-gilt.svg","satin-gilt-wave.svg","universal.js","public-brand-master.css","public-brand-integration.css","internal-layout.css","internal-labels.js","owner-four-originals.css","owner-four-originals.json"):
        copy2(UI / name, target / name)
    copytree(UI / "fonts", target / "fonts", dirs_exist_ok=True)
    install_owner_reference_art(target)
    # Lossless transport of owner-approved graphical assets. Their source
    # bytes and hashes are retained in the versioned manifest.
    frame = target / "frame"
    frame.mkdir(exist_ok=True)
    assets = json.loads((UI / "frame-assets.json").read_text(encoding="utf-8"))
    expected = {"brand.png", "lotus.png"} | {f"{part}-{theme}.webp" for part in ("header", "footer") for theme in THEMES if theme != "burgundy"}
    if set(assets) != expected:
        raise RuntimeError("ANEIRA approved graphical frame manifest is incomplete")
    for name, asset in assets.items():
        data = base64.b64decode(asset["base64"], validate=True)
        if hashlib.sha256(data).hexdigest() != asset["sha256"]:
            raise RuntimeError(f"ANEIRA approved graphical frame checksum differs: {name}")
        (frame / name).write_bytes(data)
    for part in ("header", "footer"):
        _correct_amethyst_frame(frame / f"{part}-amethyst.webp", frame / f"{part}-amethyst-purple.webp")
    from aneira_authorized_palette import burgundy_derivative
    for part in ("header", "footer"):
        burgundy_derivative(frame / f"{part}-amethyst.webp", frame / f"{part}-burgundy.webp")
    from aneira_luxury_art import build_art
    build_art(root, target)
    app.add_middleware(LuxuryHTMLMiddleware, storage=storage)
