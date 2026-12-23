"""Authenticated-member visual contract integration; no application-engine edits."""
from pathlib import Path
import re
import subprocess
import sys
from shutil import copy2
from aneira_visual_standard import THEMES

ROOT = Path(__file__).parent
UI = ROOT / "luxury_ui"
HTML = re.compile(rb"<html\b[^>]*>", re.I)
HEAD = re.compile(rb"</head\s*>", re.I)
THEME_META = re.compile(rb"""<meta\b(?=[^>]*\sname\s*=\s*(?:"theme-color"|'theme-color'|theme-color(?=\s|/?>)))[^>]*>""", re.I)
OWNER = b'data-owner-four-originals="20261223"'
# Fixed external, administrative and infrastructure surfaces are not members'
# presentation destinations, even when a signed-in member follows their links.
EXCLUDED = ("/login", "/create-account", "/register", "/membership", "/contact",
            "/terms", "/privacy", "/terms-of-service", "/privacy-policy",
            "/organizations", "/organization", "/eap", "/employee-assistance",
            "/employee-assistance-programs", "/admin", "/preview", "/auth",
            "/api", "/member-account-static")

def member_visual_document(path, body, page_mode, frame_family):
    p = path.rstrip("/") or "/"
    lower = p.lower()
    if p == "/" or any(lower == x or lower.startswith(x + "/") for x in EXCLUDED):
        return False
    if lower.startswith("/static/") and any(x in lower for x in
            ("public_", "org_", "organization", "employee-assistance", "eap",
             "login", "register", "membership", "contact", "privacy", "terms")):
        return False
    if b'data-owner-public-home=' in body or page_mode(path, body) == "public":
        return False
    if not HTML.search(body) or not HEAD.search(body):
        return False
    # Existing route classifier and frame inventory define the known member
    # surface. Unknown legacy/admin documents are intentionally not guessed.
    return page_mode(path, body) != "legacy" or frame_family(path, body) is not None or p == "/dashboard/all-tools"

def decorate_member_visual(body, path, theme, page_mode, frame_family):
    match = HTML.search(body)
    if not match or OWNER in match.group():
        return body
    chosen = theme if theme in THEMES else "botanical"
    mode = page_mode(path, body)
    family = frame_family(path, body)
    tag = re.sub(rb'\sdata-aneira-(?:theme|mode|surface)="[^"]*"|\sdata-an-(?:family|member)="[^"]*"', b"", match.group(), flags=re.I)
    if b'data-aneira-luxury=' not in tag:
        tag = tag[:-1] + b' data-aneira-luxury="standard">'
    tag = tag[:-1] + b' ' + OWNER + f' data-aneira-theme="{chosen}" data-aneira-mode="{mode}" data-aneira-surface="standard"'.encode("ascii")
    if family:
        tag += f' data-an-family="{family}" data-an-member="1"'.encode("ascii")
    tag += b'>'
    body = body[:match.start()] + tag + body[match.end():]
    end = HEAD.search(body)
    if not end:
        return body
    head = body[:end.start()]
    # Remove only superseded global member-presentation transports, not local
    # functional controller scripts, tool assets or the native document body.
    old_names = (b"master.css", b"art.css", b"integration.css", b"universal.css",
                 b"royal_luxury_finish.css", b"plain.css", b"plain.js", b"universal.js")
    def old_transport(m):
        value = m.group()
        return b"" if any(b"/static/luxury/" + name in value for name in old_names) else value
    head = re.sub(rb'<link\b[^>]*>|<script\b[^>]*\bsrc=[^>]*>\s*</script\s*>', old_transport, head, flags=re.I)
    # Existing owner-specific coordinate systems are retired from the native
    # homepage. Its shortcut controller is kept.
    if b'data-owner-home="20261223"' in body and b'data-aneira-account-view=' not in tag:
        head = re.sub(rb'<link\b[^>]*href=["\']/static/member-home/owner-home/home\.css[^"\']*["\'][^>]*>', b'', head, flags=re.I)
        if b'/static/member-home/owner-home/home.js' not in head:
            head += b'<script defer src="/static/member-home/owner-home/home.js?v=20261223-owner-contract"></script>'
    head = THEME_META.sub(b"", head)
    head += b'<meta name="theme-color" content="' + THEMES[chosen]["edge"].encode("ascii") + b'">'
    head += b'<link rel="stylesheet" href="/static/luxury/fonts.css">'
    head += b'<link rel="stylesheet" href="/static/luxury/owner-visual-standard.css?v=20261223-owner-contract">'
    if family:
        head += b'<script defer src="/static/luxury/universal.js?v=20261223-owner-contract"></script>'
    head += b'<script defer src="/static/luxury/owner-native-roles.js?v=20261223-owner-contract"></script>'
    return head + body[end.start():]

def install_owner_visual(target):
    target = Path(target)
    # Execute the supplied generator, then compile verified native role
    # bindings into its one authoritative served presentation stylesheet.
    subprocess.run([sys.executable, str(ROOT / "aneira_visual_standard.py"), "--out", str(target)], check=True)
    css = target / "owner-visual-standard.css"
    with css.open("a", encoding="utf-8") as output:
        output.write("\n" + (UI / "owner-native.css").read_text(encoding="utf-8"))
    copy2(UI / "owner-native-roles.js", target / "owner-native-roles.js")
