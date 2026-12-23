"""Authenticated-member visual contract integration; no application-engine edits."""
from pathlib import Path
import re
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


# Clean internal layout boundary. No legacy presentation stylesheet is loaded.
# Preserve native HTML, controllers and inline hidden state; no replacement skin.
from html.parser import HTMLParser
import tinycss2

_DECORATIVE_ASSET = re.compile(
    r"(?:/static/member-home/(?:owner-home/ornaments|lower-master|garamond-master)/"
    r"|/static/luxury/frame/|/static/checkin-(?:master|themes)/"
    r"|/static/owner-checkin/|/static/patterns-checkin/"
    r"|/dashboard/aneira_luxe_assets/|/static/emotion-logic/approved-portrait\.webp"
    r"|/interactive-journaling/(?:brand\.png|avatar\.webp)"
    r"|/dashboard/aneira-diary-paper/)", re.I)
_STYLE_ATTR = re.compile(r"""\sstyle\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s>]+))""", re.I)
_PRESENTATION_ATTR = re.compile(r"""\s(?:bgcolor|background|border|align|valign)\s*=\s*(?:"[^"]*"|'[^']*'|[^\s>]+)""", re.I)

def _inline_state_only(match):
    source = next((x for x in match.groups() if x is not None), "")
    declarations = tinycss2.parse_declaration_list(source, skip_comments=True, skip_whitespace=True)
    kept = [d for d in declarations if d.type == "declaration" and
            ((d.lower_name == "display" and tinycss2.serialize(d.value).strip().lower() == "none") or
             (d.lower_name == "visibility" and tinycss2.serialize(d.value).strip().lower() in ("hidden", "collapse")))]
    value = tinycss2.serialize(kept)
    return ' style="' + value + '"' if value else ""

class CleanMemberHTML(HTMLParser):
    """Remove CSS transports and known decorative images, not functional nodes."""
    def __init__(self):
        super().__init__(convert_charrefs=False)
        self.output = []
        self.in_style = False

    def _start(self, tag, attrs):
        raw = self.get_starttag_text()
        data = dict(attrs)
        rel = (data.get("rel") or "").lower().split()
        if tag == "style":
            self.in_style = True
            return
        if tag == "link" and ("stylesheet" in rel or
            (data.get("as") or "").lower() == "style"):
            return
        if tag == "img" and _DECORATIVE_ASSET.search(
            (data.get("src") or "") + " " + (data.get("srcset") or "")):
            # Never remove a live ID or event-bound image. Drop only the paint.
            if data.get("id") or any(k.startswith("on") for k in data):
                raw = re.sub(r"""\s(?:src|srcset)\s*=\s*(?:"[^"]*"|'[^']*'|[^\s>]+)""", "", raw, flags=re.I)
            else:
                return
        if tag != "script":
            raw = _STYLE_ATTR.sub(_inline_state_only, raw)
            raw = _PRESENTATION_ATTR.sub("", raw)
        self.output.append(raw)

    def handle_starttag(self, tag, attrs):
        self._start(tag, attrs)

    def handle_startendtag(self, tag, attrs):
        self._start(tag, attrs)
        if tag == "style":
            self.in_style = False

    def handle_endtag(self, tag):
        if tag == "style":
            self.in_style = False
        elif not self.in_style:
            self.output.append("</" + tag + ">")

    def handle_data(self, data):
        if not self.in_style:
            self.output.append(data)

    def handle_entityref(self, name):
        if not self.in_style:
            self.output.append("&" + name + ";")

    def handle_charref(self, name):
        if not self.in_style:
            self.output.append("&#" + name + ";")

    def handle_comment(self, data):
        if not self.in_style:
            self.output.append("<!--" + data + "-->")

    def handle_decl(self, decl):
        self.output.append("<!" + decl + ">")

    def handle_pi(self, data):
        self.output.append("<?" + data + ">")

    def unknown_decl(self, data):
        self.output.append("<![" + data + "]>")

def strip_member_presentation(body):
    parser = CleanMemberHTML()
    parser.feed(body.decode("utf-8"))
    parser.close()
    return "".join(parser.output).encode("utf-8")

def decorate_member_visual(body, path, theme, page_mode, frame_family):
    """Serve the clean, unstyled internal document; retain navigation and controllers."""
    match = HTML.search(body)
    if not match:
        return body
    chosen = theme if theme in THEMES else "botanical"
    family = frame_family(path, body)
    mode = page_mode(path, body)
    tag = re.sub(rb'\sdata-aneira-(?:theme|mode|surface)="[^"]*"|\sdata-an-(?:family|member)="[^"]*"|\sdata-owner-four-originals="[^"]*"', b"", match.group(), flags=re.I)
    tag = tag[:-1] + b' ' + OWNER + f' data-aneira-theme="{chosen}" data-aneira-mode="{mode}" data-aneira-surface="clean"'.encode("ascii")
    if family:
        tag += f' data-an-family="{family}" data-an-member="1"'.encode("ascii")
    tag += b'>'
    body = body[:match.start()] + tag + body[match.end():]
    body = strip_member_presentation(body)
    # Remove previous skin-specific script transports. Keep functional home,
    # check-in, journal, player, assessment and API controllers.
    body = re.sub(rb'<script\b[^>]*\bsrc=["\'][^"\']*/static/luxury/(?:plain|universal|owner-native-roles)\.js[^"\']*["\'][^>]*>\s*</script\s*>', b"", body, flags=re.I)
    body = VIEWPORT_META.sub(b"", THEME_META.sub(b"", body))
    head = HEAD.search(body)
    if not head:
        return body
    inject = b'<meta name="viewport" content="width=device-width,initial-scale=1">'
    # Retain navigation / accessible role binding; these scripts do not load the retired shared CSS.
    if family:
        inject += b'<script defer src="/static/luxury/universal.js?v=20261223-clean-source"></script>'
    inject += b'<script defer src="/static/luxury/owner-native-roles.js?v=20261223-clean-source"></script>'
    if b'data-owner-home="20261223"' in body and b'/static/member-home/owner-home/home.js' not in body:
        inject += b'<script defer src="/static/member-home/owner-home/home.js?v=20261223-clean-source"></script>'
    return body[:head.start()] + inject + body[head.start():]

def install_owner_visual(target):
    """No generator, native stylesheet or decorative asset installation."""
    target = Path(target)
    target.mkdir(parents=True, exist_ok=True)
    copy2(UI / "owner-native-roles.js", target / "owner-native-roles.js")
    for name in ("owner-visual-standard.css", "owner-visual-standard.json"):
        (target / name).unlink(missing_ok=True)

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
