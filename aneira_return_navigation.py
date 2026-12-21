"""Shared, plain-link return navigation for member screens with audited gaps."""
from html.parser import HTMLParser
from urllib.parse import parse_qs
import re

_DV_PREFIXES = (
    "/education", "/emotions", "/assessments", "/integrated-assessment",
    "/rcdi", "/ipsd", "/journal-studio", "/recovery-studio/triggered",
    "/recovery-studio/affirmations", "/i-feel-triggered", "/aneira-triggered",
)
# Match documents only. Application API, downloads and assets are never decorated.
_DOC_PREFIXES = {
    "/education": frozenset(("", "/index.html", "/hub", "/reader", "/module01",
                              "/module02", "/module03", "/module03/tool")),
    "/emotions": frozenset(("", "/index.html")),
    "/assessments": frozenset(("", "/index.html")),
    "/integrated-assessment": frozenset(("", "/index.html")),
    "/rcdi": frozenset(("", "/index.html")),
    "/ipsd": frozenset(("", "/index.html")),
}
NAV_STYLES = b'<link rel="stylesheet" href="/static/luxury/return-nav.css?v=20261221-signoff">'
_SESSIONS = frozenset(("/interactive-journaling", "/interactive-journaling/index.html"))


def nav_destination(path, query):
    path = path.rstrip("/")
    if path in _SESSIONS:
        via = parse_qs(query).get("via", [])
        return ("/dv-hub/", "DV Hub", "dv-sessions") if via == ["dv-hub"] else (
            "/interactive-journaling", "Sessions Hub", "active-sessions"
        )
    if path in ("/daily-reflections", "/dashboard/daily-reflections"):
        return (None, "", "diary-cover")
    if path in ("/recovery-studio", "/recovery-studio/index.html", "/build-your-future/index.html",
                "/stillness-key", "/betrayal-recovery", "/disengagement-chamber"):
        return (None, "", "legacy-member")
    if path == "/recovery-studio/ocean-night-sky" or path == "/recovery-studio/ocean-night-sky/index.html":
        return ("/recovery-studio/", "Recovery Studio", "recovery")
    for prefix in _DV_PREFIXES:
        if path == prefix or path.startswith(prefix + "/"):
            suffix = path[len(prefix):]
            allowed = _DOC_PREFIXES.get(prefix)
            education_tool = prefix == "/education" and re.fullmatch(r"/module03/tools/[a-z0-9-]+", suffix)
            if allowed is not None and suffix not in allowed and not education_tool:
                return None
            if allowed is None and "." in suffix and not suffix.endswith("/index.html"):
                return None
            return ("/dv-hub/", "DV Hub", "dv")
    return None


class _Slots(HTMLParser):
    """Find response slots without reserializing existing HTML, CSS or JS."""
    def __init__(self, source):
        super().__init__(convert_charrefs=False)
        self.source = source
        self.lines = [0]
        for i, c in enumerate(source):
            if c == "\n":
                self.lines.append(i + 1)
        self.head = None
        self.body = None
        self.header = None
        self.diary_dialog = None
        self.in_header = False
        self.template = 0
        self.anchor = None
        self.legacy = []

    def index(self):
        line, col = self.getpos()
        return self.lines[line - 1] + col

    def after_tag(self):
        return self.index() + len(self.get_starttag_text())

    def handle_starttag(self, tag, attrs):
        if tag == "template":
            self.template += 1
        if self.template:
            return
        props = dict(attrs)
        if tag == "dialog" and props.get("id") == "diary-name-dialog" and self.diary_dialog is None:
            self.diary_dialog = self.after_tag()
        if tag == "body" and self.body is None:
            self.body = self.after_tag()
        if tag == "header" and self.body is not None and self.header is None:
            self.in_header = True
        if tag == "a" and self.in_header:
            href = props.get("href") or ""
            if href.split("?", 1)[0].split("#", 1)[0].rstrip("/") in ("/dashboard", "/my-account"):
                self.anchor = (self.index(), props, [])

    def handle_data(self, data):
        if self.anchor:
            self.anchor[2].append(data.strip())

    def handle_endtag(self, tag):
        if tag == "template":
            self.template -= 1
        if self.template:
            return
        if tag == "head" and self.head is None:
            self.head = self.index()
        if tag == "a" and self.anchor:
            start, props, chunks = self.anchor
            # Drop only redundant explicit labels. Keep branded links and
            # every secondary tool and safety control where it was.
            text = " ".join(chunks).strip().lower()
            if not props.get("id") and text in ("home", "← home", "aneira home", "my account"):
                self.legacy.append(start)
            self.anchor = None
        if tag == "header" and self.in_header:
            self.in_header = False
            self.header = self.source.find(">", self.index()) + 1


def decorate_return_navigation(body, path, query, *, signed_in):
    destination = nav_destination(path, query) if signed_in else None
    if not destination or b'data-aneira-return-nav=' in body:
        return body
    hub, label, mode = destination
    # Latin-1 is used solely as a byte-preserving index over the original body.
    original = body.decode("latin-1")
    slots = _Slots(original)
    slots.feed(original)
    slots.close()
    if slots.head is None or slots.body is None:
        return body
    # On Sessions the stock header is hidden during art-based entries. Use a
    # separate sibling so the same nav survives all interactive states.
    sessions = mode.endswith("sessions")
    attach = slots.body if sessions else slots.header or slots.body
    nav = (
        f'<nav class="aneira-return-nav" data-aneira-return-nav="{mode}" aria-label="Return navigation">'
        '<a href="/dashboard/">Home</a>'
        + (f'<a href="{hub}">{label}</a>' if hub else "")
        +
        '<a href="/my-account">My Account</a></nav>'
    ).encode("ascii")
    patches = [(slots.head, NAV_STYLES), (attach, nav)]
    if mode == "diary-cover" and slots.diary_dialog is not None:
        patches.append((slots.diary_dialog, nav.replace(b'"diary-cover"', b'"diary-dialog"', 1)))
    if not sessions and mode != "diary-cover":
        patches.extend((offset + 2, b' data-aneira-return-redundant=""') for offset in slots.legacy)
    for offset, addition in sorted(patches, reverse=True):
        body = body[:offset] + addition + body[offset:]
    return body
