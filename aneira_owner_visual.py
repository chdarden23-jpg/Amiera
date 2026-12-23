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
VIEWPORT_META = re.compile(rb"""<meta\b(?=[^>]*\sname\s*=\s*(?:"viewport"|'viewport'|viewport(?=\s|/?>)))[^>]*>""", re.I)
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
    return True


# Source-level retirement transport for legacy member presentation only.
# No public/admin route passes through decorate_member_visual. Local CSS is
# retained as a lower-priority legacy layer; functional inline styles and
# interactive script/event bindings are never touched.
_MEMBER_LINK = re.compile(rb"<link\b[^>]*>", re.I)
_MEMBER_STYLE = re.compile(rb"(<style\b[^>]*>)(.*?)(</style\s*>)", re.I | re.S)
_MEMBER_HREF = re.compile(rb"""\bhref\s*=\s*(["'])(.*?)\1""", re.I | re.S)
_MEMBER_MEDIA = re.compile(rb'\bmedia\s*=\s*(["\'])((?:[^"\'])*)\1', re.I)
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
            return b""  # Retire artwork-only transports; native controller supplies interaction.
        if b"/static/luxury/fonts.css" in url or b"/static/luxury/owner-visual-standard.css" in url:
            return tag
        if b'"' in url or b"<" in url or b">" in url:
            return tag
        media = _MEMBER_MEDIA.search(tag)
        condition = b" " + media.group(2) if media and media.group(2) and not re.search(rb'[<>{};]', media.group(2)) else b""
        return b'<style data-an-legacy-link>@import url("' + url + b'") layer(aneira-legacy)' + condition + b';</style>'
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
            head += b'<script defer src="/static/member-home/owner-home/home.js?v=20261223-unified-layout"></script>'
    # The same chosen palette is exposed to browser chrome before any script.
    # viewport-fit=cover lets native safe-area insets use the colored root.
    head = VIEWPORT_META.sub(b"", THEME_META.sub(b"", head))
    meta = (b'<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">'
            b'<meta name="theme-color" content="' + THEMES[chosen]["edge"].encode("ascii") + b'">')
    head = re.sub(rb'(<head\b[^>]*>)', lambda m:m.group(1)+meta, head, count=1, flags=re.I)
    head += b'<link rel="stylesheet" href="/static/luxury/fonts.css">'
    head += b'<link rel="stylesheet" href="/static/luxury/owner-visual-standard.css?v=20261223-owner-390-contract">'
    if family:
        head += b'<script defer src="/static/luxury/universal.js?v=20261223-owner-390-contract"></script>'
    head += b'<script defer src="/static/luxury/owner-native-roles.js?v=20261223-owner-390-contract"></script>'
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
    head = _RETIRED_LINK.sub(b"",head)
    # All remaining local CSS is structural after source retirement. Put it
    # in the already-declared legacy layer so it cannot outrank the single
    # master contract simply because it was loaded as an unlayered link.
    head = _layer_internal_member_head(head)
    return head + remainder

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


# The embedded ANEIRA distribution is unpacked at startup. Retire presentation
# declarations in those source documents before their routes serve them. This
# is not an additional response middleware and never rewrites API or engine files.
import tinycss2

_VISUAL_PROPERTIES = re.compile(r'^(?:background(?:-.+)?|color|font(?:-.+)?|text-shadow|box-shadow|border(?:-.+)?|outline(?:-.+)?|text-decoration(?:-.+)?|filter|backdrop-filter|mask(?:-.+)?|-webkit-mask(?:-.+)?|-webkit-text-fill-color|-webkit-text-stroke(?:-.+)?|fill|stroke(?:-.+)?|letter-spacing)$',re.I)
_GRAPHIC_SELECTOR = re.compile(r'(?:\bcanvas\b|\bsvg\b|chart|sparkline|histogram|meter-ring|progress-fill|progress-bar|ar-track|ar-fill|lg-live-track|lg-live-fill|visualizer|waveform|playhead|scrubber|seekbar|blackout|range|checkbox|radio|focus-visible|sr-only|visually-hidden)',re.I)
_IMMERSIVE_SELECTOR = re.compile(r'(?:bubble|orb|lotus|breathe|breath-ring|scene|parallax|starfield|visual|shuffle-stage|hypnosis|acoustic|pulse|wave|ambient|progress|timer)',re.I)
_RETIRED_LINK = re.compile(rb'<link\b[^>]*(?:/static/aneira_(?:desktop|responsive|theme_tokens)\.css|/static/theme\.css|/static/luxury/(?:master|art|integration|universal|royal_luxury_finish|plain)\.css)[^>]*>',re.I)


def retire_css(css, *, immersive=False, toolbox=False):
    """Strip nonfunctional skin declarations; retain state, layout and media controls."""
    def rules(items):
        out=[]
        for rule in items:
            if rule.type in ('comment','whitespace'):
                out.append(rule);continue
            if rule.type=='at-rule':
                if rule.lower_at_keyword=='layer' and rule.content is not None:
                    out.extend(rules(tinycss2.parse_rule_list(rule.content,skip_comments=False,skip_whitespace=False)));continue
                if rule.lower_at_keyword in ('font-face','keyframes','-webkit-keyframes'):
                    if rule.lower_at_keyword!='font-face':out.append(rule)
                    continue
                if rule.lower_at_keyword=='import':continue
                if rule.content is not None and rule.lower_at_keyword in ('media','supports','container'):
                    if rule.lower_at_keyword=='media' and 'print' in tinycss2.serialize(rule.prelude).lower():out.append(rule);continue
                    rule.content=tinycss2.parse_component_value_list(tinycss2.serialize(rules(tinycss2.parse_rule_list(rule.content))))
                out.append(rule);continue
            if rule.type!='qualified-rule':continue
            selector=tinycss2.serialize(rule.prelude)
            graphic=bool(_GRAPHIC_SELECTOR.search(selector) or (immersive and _IMMERSIVE_SELECTOR.search(selector)))
            if "bb-visual-pick" in selector:
                graphic=False
            pseudo=bool(re.search(r'::?(?:before|after)\b',selector))
            decl=[]
            for d in tinycss2.parse_declaration_list(rule.content,skip_comments=True,skip_whitespace=True):
                if d.type!='declaration':continue
                prop=d.lower_name;value=tinycss2.serialize(d.value).strip()
                # Document-root geometry belongs to the shared application
                # shell, not to page-specific full-viewport art systems.
                compact_selectors=[re.sub(r'/\*.*?\*/','',x,flags=re.S).strip() for x in selector.split(',')]
                root_target=all(re.fullmatch(r'(?:html|body)(?:[.#][\w-]+|\[[^\]]+\]|:not\([^)]*\)|:has\([^)]*\))*',x) or x=='.unified-body' for x in compact_selectors if x) and bool(compact_selectors)
                if root_target and not re.search(r'fullscreen|blackout|no-scroll|modal|dialog|open\]',selector,re.I):
                    if prop in ('height','min-height','max-height','overflow','overflow-y','padding','padding-top','padding-bottom','margin','margin-top','margin-bottom') and (re.search(r'100(?:[dsl]?vh|%)|env\(safe-area|overflow',value,re.I) or prop in ('overflow','overflow-y') and value in ('hidden','auto','scroll')):continue
                if toolbox and not graphic and not pseudo:
                    targets=[x.strip().split()[-1] if x.strip() else '' for x in selector.split(',')]
                    if targets and all(x in ('.shell','.tool-nav','.tool-nav>a','.routine-item','.routine-history','.card','h1','h2','h3','main','header','.heading','.mode-list','#setup') or x in ('a',) and '.tool-nav' in selector for x in targets):
                        if prop in ('margin','margin-top','margin-bottom','padding','padding-top','padding-bottom','gap','flex','flex-basis','max-width') or ('.tool-nav' in selector and prop in ('display','flex-wrap','grid-template-columns')):continue
                if "bb-visual-pick" in selector and prop in ("height","min-height","padding","margin","margin-top"):
                    continue
                if prop.startswith('--') and not prop.startswith('--an-'):
                    # Retire decorative source tokens but preserve geometry and dependent functional state.
                    if not graphic and re.search(r'#(?:[0-9a-f]{3,8})\b|(?:rgba?|hsla?|(?:linear|radial|conic)-gradient|url)\(',value,re.I):continue
                if not graphic and (_VISUAL_PROPERTIES.match(prop) or (pseudo and prop=='content')):
                    # Existing canonical contract tokens are not a legacy skin.
                    if 'var(--an-' not in value:continue
                    if 'url(' in value:continue
                decl.append(d)
            if decl:
                rule.content=tinycss2.parse_component_value_list(tinycss2.serialize(decl));out.append(rule)
        return out
    return tinycss2.serialize(rules(tinycss2.parse_stylesheet(css)))


def retire_internal_sources(root, vault_stage):
    root=Path(root)
    external=('static/public','static/org','static/owner-public','static/contact','static/privacy','static/terms','static/membership','static/admin','organization/','membership/','static/aneira_responsive','static/aneira_desktop','static/aneira_theme_tokens','static/theme.css','static/luxury/')
    native=('dashboard/daily_checkin.css','static/owner-checkin/owner.css','sessions_master_visual/master.css','static/affirmation-machine-v2/approved_v2.css','static/css/sleep_suite.css')
    for path in root.rglob('*.css'):
        rel=path.relative_to(root).as_posix()
        if rel.startswith(external) or rel in native:continue
        immersive=any(k in rel for k in ('sleep','breathing','acoustic','rumination','disengagement'))
        path.write_text(retire_css(path.read_text(encoding='utf-8'),immersive=immersive,toolbox=(rel in ('dashboard/toolbox.css','interactive_journal.css'))),encoding='utf-8')
    for path in Path(vault_stage).rglob('*.css'):
        path.write_text(retire_css(path.read_text(encoding='utf-8'),immersive=True),encoding='utf-8')
    for path in root.rglob('*.html'):
        rel=path.relative_to(root).as_posix()
        if rel.startswith(external):continue
        src=path.read_bytes();src=_RETIRED_LINK.sub(b'',src)
        src=re.sub(rb'<style\b([^>]*)>(.*?)</style\s*>',lambda m:b'<style'+m.group(1)+b'>'+retire_css(m.group(2).decode('utf-8'),immersive=any(k in rel for k in ('sleep','breathing','rumination','disengagement'))).encode('utf-8')+b'</style>',src,flags=re.S|re.I)
        # Existing internal HTML occasionally carried unlayered hardcoded
        # paint in style attributes. Retire only literal nonfunctional visual
        # declarations; retain positioning, display state, progress geometry,
        # therapeutic media, SVG/canvas/functional graphics and canonical tokens.
        def retire_inline(match):
            tag=match.group(0)
            attr=re.search(rb'\bstyle\s*=\s*(["\'])(.*?)\1',tag,flags=re.S|re.I)
            if not attr:return tag
            prefix=tag[:attr.start()].decode('utf-8','replace')
            if re.search(r'\b(?:canvas|svg|img|video|audio)\b',prefix,re.I) or _GRAPHIC_SELECTOR.search(prefix) or _IMMERSIVE_SELECTOR.search(prefix) or any(k in rel for k in ('sleep','breathing','rumination','disengagement')):return tag
            kept=[]
            for d in tinycss2.parse_declaration_list(attr.group(2).decode('utf-8','replace'),skip_comments=True,skip_whitespace=True):
                if d.type!='declaration':continue
                value=tinycss2.serialize(d.value)
                if _VISUAL_PROPERTIES.match(d.lower_name) and 'var(--an-' not in value:continue
                kept.append(d)
            value=tinycss2.serialize(kept).encode('utf-8')
            return tag[:attr.start()]+(b'style='+attr.group(1)+value+attr.group(1) if value else b'')+tag[attr.end():]
        src=re.sub(rb'<[A-Za-z][^<>]*\bstyle\s*=[^<>]*>',retire_inline,src,flags=re.I|re.S)
        # Decorative illustrations have no therapeutic, chart or playback function.
        # Existing diary color choices remain as labeled native radio controls.
        src=re.sub(rb'<img\b[^>]*(?:/static/member-home/lower-master/|/static/emotion-logic/approved-portrait\.webp|/interactive-journaling/brand\.png|/dashboard/aneira-diary-paper/)[^>]*>',b'',src,flags=re.I)
        if rel=='interactive_journal.html':
            src=re.sub(rb'<button id="portrait-open"[^>]*>.*?</button>',b'',src,flags=re.S)
            src=re.sub(rb'<dialog id="freestyle-portrait-dialog"[^>]*>.*?</dialog>',b'',src,flags=re.S)
        path.write_bytes(src)
    # Existing scroll-to-top actions remain functional when the internal body is
    # the native scrolling region. Exempt public/organization scripts untouched.
    for path in root.rglob('*.js'):
        rel=path.relative_to(root).as_posix()
        if rel.startswith(external):continue
        source=path.read_text(encoding='utf-8',errors='replace')
        if 'window.scrollTo(' in source:
            source=source.replace('window.scrollTo(', '(document.documentElement.hasAttribute("data-owner-four-originals") ? document.body : window).scrollTo(')
            path.write_text(source,encoding='utf-8')
    journal=root/'interactive_journal.js'
    if journal.is_file():
        source=journal.read_text()
        source=re.sub(r"const avatar=document.createElement\('img'\);avatar.className='freestyle-avatar';avatar.src='/interactive-journaling/avatar.webp';avatar.alt='[^']*';",'',source)
        source=source.replace('wrapper.append(avatar);','').replace('thinking.append(avatar,text);','thinking.append(text);')
        source=re.sub(r"^\s*\$\('portrait-(?:open|close)'\)\.onclick=.*?$",'',source,flags=re.M)
        journal.write_text(source)
    # These asset directories are exclusively retired internal skins.
    # Never touch the sleep environments, acoustic media, external artwork,
    # audio-control assets, public brand, data or any user storage.
    asset_dirs=('static/checkin-themes','static/checkin-master','static/member-home/garamond-master','static/member-home/lower-master','static/patterns-checkin','dashboard/aneira_luxe_assets','sessions_master_visual')
    for name in asset_dirs:
        for path in (root/name).rglob('*'):
            if path.is_file() and path.suffix.lower() in ('.jpg','.jpeg','.png','.webp','.svg','.gif'):
                path.unlink()
