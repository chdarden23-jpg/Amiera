"""Reflow existing administrative controls; never change access or actions."""
from hashlib import sha256
from pathlib import Path
import re

TABLES = {
    "inquiryRows": ("Received", "Organization", "Contact", "Inquiry", "Status"),
    "organizationList": ("Organization", "Plan", "Seats", "Issued", "Subscription"),
    "phoenixRows": ("Invitation", "Recipient", "Purpose", "Organization", "Created", "Redeemed by", "Status", "Actions"),
}


def _replace(s, old, new):
    if s.count(old) != 1:
        raise RuntimeError("Admin mobile template contract changed")
    return s.replace(old, new, 1)


def patch_admin_layout(html, script):
    for body_id, labels in TABLES.items():
        header = "".join(f"<th>{label}</th>" for label in labels)
        tag = f'</tr></thead><tbody id="{body_id}"'
        old = "<table><thead><tr>" + header + tag
        new = ('<table class="am-admin-stack" role="table">'
               '<thead role="rowgroup"><tr role="row">' +
               "".join(f'<th scope="col" role="columnheader">{label}</th>' for label in labels) +
               f'</tr></thead><tbody id="{body_id}" role="rowgroup"')
        html = _replace(html, old, new)
        prefix = f"el('{body_id}').innerHTML="
        at = script.index(prefix)
        start = script.index("`<tr>", at) + 1
        end = script.index("</td></tr>", start) + len("</td></tr>")
        row = script[start:end]
        if row.count("<td") != len(labels):
            raise RuntimeError(f"Admin mobile labels do not match {body_id}")
        it = iter(labels)
        row = re.sub(r"<td(?=\s|>)", lambda _: f'<td role="cell" data-mobile-label="{next(it)}"', row)
        row = row.replace("<tr>", '<tr role="row">', 1)
        # Fields, status values, and native click/change handlers stay as-is.
        script = script[:start] + row + script[end:]
    return html, script


# Temporarily hide the two Google login buttons until OAuth is launch-ready.
# This only removes presentation markup; the provider routes and setup stay intact.
def hide_google_signin(static):
    launch_hold = {
        "public_login.html": ('<div class="divider">or</div>'
                              '<a class="btn outline" href="/auth/google">Continue with Google</a>'),
        "admin.html": '<p><a class="primary" href="/auth/google">Sign in with Google</a></p>',
    }
    for name, button_markup in launch_hold.items():
        page = static / name
        original = page.read_text(encoding="utf-8")
        hidden = original.replace(button_markup, "", 1)
        if hidden != original:
            page.write_text(hidden, encoding="utf-8")


def install_admin_mobile(root):
    static = Path(root) / "static"
    hide_google_signin(static)
    admin = static / "admin.html"
    script = static / "admin.js"
    org = static / "org_admin_v2.html"
    css = Path(__file__).with_name("aneira_admin_mobile.css").read_bytes()
    revision = sha256(css).hexdigest()[:12]
    link = f'<link rel="stylesheet" href="/static/aneira_admin_mobile.css?v={revision}">'
    html = admin.read_text(encoding="utf-8")
    if link in html:
        return
    html, js = patch_admin_layout(html, script.read_text(encoding="utf-8"))
    admin.write_text(_replace(html, "</head>", link + "</head>"), encoding="utf-8")
    script.write_text(js, encoding="utf-8")
    # This is the signed-in license owner console, never the public Enrollment.
    bar = ('<nav class="am-org-member-nav" aria-label="Return navigation">'
           '<a href="/dashboard/">Home</a><a href="/organizations">Organizations</a>'
           '<a href="/my-account">My Account</a></nav>')
    org.write_text(_replace(org.read_text(encoding="utf-8"), "<main>", link + bar + "<main>"),
                   encoding="utf-8")
    (static / "aneira_admin_mobile.css").write_bytes(css)
