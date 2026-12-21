"""Use supplied Organization masters while preserving existing form and routes."""
import re
from pathlib import Path
from shutil import copyfile

_RELEASE = "aneira-org-approved-private-tools-20261219"
_ASSETS = ("overview.jpg", "tools.jpg", "licensing.webp", "master.css", "support.js")

def install_organization_masters(root: Path) -> None:
    from aneira_admin_mobile import install_admin_mobile
    install_admin_mobile(root)
    packaged = Path(__file__).with_name("org_access_ui")
    public = root / "static" / "org-access-approved"
    public.mkdir(exist_ok=True)
    for name in _ASSETS:
        copyfile(packaged / name, public / name)
    target = root / "static" / "org_v2.html"
    original = target.read_text(encoding="utf-8")
    if _RELEASE in original:
        return
    # Copy the live organization fields and legal dialog without rewriting their content or IDs.
    details = re.search(r'(<label class="field organization-field" for="organizationName">.*?</form>)', original, re.S)
    dialog = re.search(r'(<dialog class="msa-modal" id="msaDialog".*?</dialog>)', original, re.S)
    end_head = original.index("</head>")
    assert details and dialog, "Organization form contract changed; refusing to replace it"
    old_head = original[:end_head]
    if 'src="/static/org_v2.js?' not in old_head:
        raise RuntimeError("Existing organization checkout controller is missing")
    html = (packaged / "template.html").read_text(encoding="utf-8")
    html = html.replace("__EXISTING_DETAILS__", details[1].removesuffix("</form>"))
    html = html.replace("__EXISTING_DIALOG__", dialog[1])
    links = (
        f'<link rel="stylesheet" href="/static/org-access-approved/master.css?v={_RELEASE}">'
        f'<script defer src="/static/org-access-approved/support.js?v={_RELEASE}"></script>'
    )
    target.write_text(old_head + links + "</head><body>" + html + "</body></html>", encoding="utf-8")
