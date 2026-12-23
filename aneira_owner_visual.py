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


# Source-level retirement transport for legacy member presentation only.
# No public/admin route passes through decorate_member_visual. Local CSS is
# retained as a lower-priority legacy layer; functional inline styles and
# interactive script/event bindings are never touched.
_MEMBER_LINK = re.compile(rb"<link\b[^>]*>", re.I)
_MEMBER_STYLE = re.compile(rb"(<style\b[^>]*>)(.*?)(</style\s*>)", re.I | re.S)
_MEMBER_HREF = re.compile(rb"""\bhref\s*=\s*(["'])(.*?)\1""", re.I | re.S)
_MEMBER_REL = re.compile(rb"""\brel\s*=\s*(["'])[^"']*\bstylesheet\b[^"']*\1|\brel\s*=\s*stylesheet\b""", re.I)
_MEMBER_CSS_PRIORITY = re.compile(r"!\s*important\b", re.I)
_MEMBER_PROTECTED_CSS = re.compile(
    r"\[hidden\]|aria-hidden|\.sr-only|\.visually-hidden|prefers-reduced-motion|"
    r"#sleepBlackoutWake|@keyframes|@-webkit-keyframes", re.I
)

def _strip_member_decorative_priority(css):
    """Remove decorative legacy priorities, respecting comments and strings."""
    out = []
    i = 0
    quote = ""
    comment = False
    while i < len(css):
        c = css[i]
        nxt = css[i+1:i+2]
        if comment:
            if c == "*" and nxt == "/":
                out.append("*/")
                i += 2
                comment = False
            else:
                out.append(c)
                i += 1
            continue
        if quote:
            out.append(c)
            if c == "\\":
                out.append(nxt)
                i += 2
                continue
            if c == quote:
                quote = ""
            i += 1
            continue
        if c == "/" and nxt == "*":
            out.append("/*")
            i += 2
            comment = True
            continue
        if c in ("'", '"'):
            quote = c
            out.append(c)
            i += 1
            continue
        match = _MEMBER_CSS_PRIORITY.match(css, i) if c == "!" else None
        if match:
            i = match.end()
            continue
        out.append(c)
        i += 1
    return "".join(out)

def _layer_internal_member_head(head):
    # Only authenticated member response heads are processed by this caller.
    # Import preserves relative URLs within the original CSS source.
    def link_to_legacy(match):
        tag = match.group()
        if not _MEMBER_REL.search(tag):
            return tag
        href = _MEMBER_HREF.search(tag)
        if not href:
            return tag
        url = href.group(2)
        if not url.startswith(b"/") or url.startswith(b"//"):
            return tag
        if b"/static/owner-checkin/owner.css" in url or b"/static/checkin-master/" in url or b"/static/checkin-themes/" in url:
            return tag  # Functional artwork and controls retain original cascade.
        if b"/static/luxury/fonts.css" in url or b"/static/luxury/owner-visual-standard.css" in url:
            return tag
        if b'"' in url or b"<" in url or b">" in url:
            return tag
        return b'<style data-an-legacy-link>@import url("' + url + b'") layer(aneira-legacy);</style>'
    head = _MEMBER_LINK.sub(link_to_legacy, head)
    def layer_embedded(match):
        opener, css, closer = match.groups()
        if b"data-an-legacy-link" in opener or b"data-an-css-order" in opener:
            return match.group()
        if b"@layer aneira-legacy" in css or b"@import" in css:
            return match.group()
        # Preserve functional visibility, motion and accessibility declarations.
        lines = []
        for line in css.decode("utf-8", "replace").splitlines(keepends=True):
            lines.append(line if _MEMBER_PROTECTED_CSS.search(line)
                         else _strip_member_decorative_priority(line))
        return opener + b"@layer aneira-legacy {\n" + "".join(lines).encode("utf-8") + b"\n}" + closer
    head = _MEMBER_STYLE.sub(layer_embedded, head)
    head_tag = re.search(rb"<head\b[^>]*>", head, re.I)
    if head_tag:
        head = (head[:head_tag.end()] +
                b'<style data-an-css-order>@layer aneira-reset, aneira-legacy, aneira-tokens, aneira-owner-native, aneira-utilities;</style>' +
                head[head_tag.end():])
    return head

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
    native_home = b'data-owner-home="20261223"' in body and b'data-aneira-account-view=' not in tag
    if native_home:
        head = re.sub(rb'<link\b[^>]*href=["\']/static/member-home/owner-home/home\.css[^"\']*["\'][^>]*>', b'', head, flags=re.I)
        # Source-level retirement of the previous Dashboard presentation.
        # Its functional JS, streak field and affirmation controller remain.
        head = re.sub(
            rb"""<link\b[^>]*\bhref=["']/dashboard/(?:dashboard|member_home)\.css(?:\?[^"']*)?["'][^>]*>""",
            b"", head, flags=re.I)
        if b'/static/member-home/owner-home/home.js' not in head:
            head += b'<script defer src="/static/member-home/owner-home/home.js?v=20261223-owner-contract"></script>'
    head = THEME_META.sub(b"", head)
    head += b'<meta name="theme-color" content="' + THEMES[chosen]["edge"].encode("ascii") + b'">'
    head += b'<link rel="stylesheet" href="/static/luxury/fonts.css">'
    head += b'<link rel="stylesheet" href="/static/luxury/owner-visual-standard.css?v=20261223-owner-contract">'
    if family:
        head += b'<script defer src="/static/luxury/universal.js?v=20261223-owner-contract"></script>'
    head += b'<script defer src="/static/luxury/owner-native-roles.js?v=20261223-owner-contract"></script>'
    # Owner-specific decorative dashboard CSS is appended below the head
    # by its older renderer. Retire that unlayered competing presentation.
    remainder = body[end.start():]
    def layer_dashboard_decorative_link(match):
        tag = match.group()
        if b"/rumination-assets/dashboard-card.css" not in tag:
            return tag
        if native_home:
            return b""  # Retired decoration for hidden legacy My Recent panel.
        framed = _layer_internal_member_head(b"<head>" + tag + b"</head>")
        framed = framed.replace(b"<head>", b"").replace(b"</head>", b"")
        return framed.replace(
            b'<style data-an-css-order>@layer aneira-reset, aneira-legacy, aneira-tokens, aneira-owner-native, aneira-utilities;</style>', b"")
    remainder = _MEMBER_LINK.sub(layer_dashboard_decorative_link, remainder)
    return _layer_internal_member_head(head) + remainder

def install_owner_visual(target):
    target = Path(target)
    # Execute the supplied generator, then compile verified native role
    # bindings into its one authoritative served presentation stylesheet.
    subprocess.run([sys.executable, str(ROOT / "aneira_visual_standard.py"), "--out", str(target)], check=True)
    css = target / "owner-visual-standard.css"
    with css.open("a", encoding="utf-8") as output:
        output.write("\n" + (UI / "owner-native.css").read_text(encoding="utf-8"))
    copy2(UI / "owner-native-roles.js", target / "owner-native-roles.js")
    # The legacy cognitive exercise renderer builds its CSS into the runtime
    # bundle before presentation installation. Its two old page-wide plum
    # backgrounds must not paint the inactive Rumination Hub menu in other
    # selected themes. Restrict only these decorative backgrounds to the
    # ACTIVE exercise; leave all exercise controls and functional positioning
    # selectors unchanged. No cognitive engine source is modified.
    exercise_css = target.parents[1] / "aneira_golden_vault" / "static" / "vault.css"
    if exercise_css.is_file():
        exercise_source = exercise_css.read_text(encoding="utf-8")
        old_body = "body:has(#panel-shuffle) {"
        new_body = "body:has(#panel-shuffle:not([hidden])) {"
        old_canvas = "html:has(body #panel-shuffle) {background:#210326!important;}"
        new_canvas = ("html:has(body #panel-shuffle:not([hidden])) "
                      "{background:#210326!important;}")
        if exercise_source.count(old_body) == 2 and old_canvas in exercise_source:
            exercise_retired = exercise_source.replace(old_body, new_body)
            exercise_retired = exercise_retired.replace(old_canvas, new_canvas)
            exercise_css.write_text(exercise_retired, encoding="utf-8")
        elif new_body not in exercise_source:
            raise RuntimeError("Unexpected Rumination CSS; refusing unsafe replacement")

