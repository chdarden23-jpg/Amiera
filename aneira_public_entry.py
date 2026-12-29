"""Install owner-approved public entry artwork and reconcile the authorized price.
No changes to authentication, membership entitlement, Stripe architecture,
existing breathing engine, global theme persistence, or unrelated pages.
"""
from hashlib import sha256
from pathlib import Path
from shutil import copyfile
from fastapi.responses import HTMLResponse
from aneira_luxury_presentation import load_global_theme

SOURCE = Path(__file__).with_name("public_entry")
ASSET_DIGESTS = {
    "homepage-approved.jpg": "595c26d5b45f294ad6fb1695b5b4019b37be0d8c93630a3892a0436db3f1c19b",
    "member-signin-approved.jpg": "6708dd456512863dab9d17090273c434a3295b7921687ba0b3aba1d531122529",
    "member-signin-charcoal.jpg": "fcd009d9914fd8024df321ee1405af64384c101b53d656ba372935fe208bb1a4",
}
# Both supplied sign-in masters are preserved exactly. Existing default remains.
APPROVED_SIGNIN = {"burgundy": "member-signin-approved.jpg", "amethyst": "member-signin-approved.jpg", "charcoal": "member-signin-charcoal.jpg"}
OLD_MONTHLY_PRICE = "price_1UcGYj2Ei05ZtJegkeN774bM"
NEW_MONTHLY_PRICE = "price_1UpfF42Ei05ZtJegtBkYAkCw"


def _once(text, before, after, label):
    if text.count(before) != 1:
        raise RuntimeError("Approved public entry anchor changed: " + label)
    return text.replace(before, after, 1)


def install_public_entry(root):
    destination = Path(root) / "static" / "approved-public"
    destination.mkdir(parents=True, exist_ok=True)
    for name in (*ASSET_DIGESTS, "home.html", "signin.html", "signin.js", "entry.css", "home.js", "breathing.html", "breathing-shell.css", "tool-demos.html", "tool-demos.css"):
        source = SOURCE / name
        if name in ASSET_DIGESTS and sha256(source.read_bytes()).hexdigest() != ASSET_DIGESTS[name]:
            raise RuntimeError("Approved artwork digest changed: " + name)
        target = destination / name
        copyfile(source, target)
        if name in ASSET_DIGESTS and sha256(target.read_bytes()).hexdigest() != ASSET_DIGESTS[name]:
            raise RuntimeError("Approved artwork transfer failed: " + name)
    # Owner confirmed the pre-existing $12.99 Stripe price and authorized this
    # exact catalog/reference correction. Existing subscription records,
    # annual price, code redemption, checkout safeguards and algorithms remain intact.
    membership_path = Path(root) / "membership.py"
    text = membership_path.read_text(encoding="utf-8")
    text = _once(text, "'individual_monthly': {'name':'Individual Monthly','cents':700",
                 "'individual_monthly': {'name':'Individual Monthly','cents':1299", "monthly catalog")
    text = _once(text, "os.environ.get('ANEIRA_STRIPE_MONTHLY_PRICE_ID','" + OLD_MONTHLY_PRICE + "')",
                 "os.environ.get('ANEIRA_STRIPE_MONTHLY_PRICE_ID','" + NEW_MONTHLY_PRICE + "')",
                 "legacy monthly checkout fallback")
    membership_path.write_text(text, encoding="utf-8")


def patch_public_core(core):
    core = _once(core, "page=(ROOT/'static/public_landing.html').read_text(encoding='utf-8')",
                 "page=(ROOT/'static/approved-public/home.html').read_text(encoding='utf-8')",
                 "public homepage")
    core = _once(core, " return FileResponse(ROOT/'static/public_login.html')",
                 " if request.query_params.get('mode') in ('forgot','reset'):\n"
                 "  return FileResponse(ROOT/'static/public_login.html')\n"
                 " from aneira_public_entry import member_signin_response\n"
                 " return member_signin_response(ROOT, storage, request)",
                 "member sign-in presentation")
    core = _once(core, "'individual_monthly': ('ANEIRA_STRIPE_MONTHLY_PRICE_ID', '" + OLD_MONTHLY_PRICE + "')",
                 "'individual_monthly': ('ANEIRA_STRIPE_MONTHLY_PRICE_ID', '" + NEW_MONTHLY_PRICE + "')",
                 "monthly registration checkout fallback")
    core = core.replace("@app.get('/contact')\n", "@app.get('/tool-demos', include_in_schema=False)\ndef public_tool_demos():return FileResponse(ROOT/'static/approved-public/tool-demos.html')\n@app.get('/contact')\n", 1)
    return core


def member_signin_response(root, storage, request):
    # Reuse the existing session-backed global preference lookup. Anonymous
    # requests have no member identity and retain the approved default.
    try:
        user=storage.identify(request.cookies.get("aneira_session")) if request.cookies.get("aneira_session") else None
        theme=load_global_theme(storage,user) if user else request.cookies.get("aneira_visual_theme","burgundy")
    except Exception:
        theme = "burgundy"  # Same presentation-only fallback as the existing theme middleware.
    image = APPROVED_SIGNIN.get(theme, APPROVED_SIGNIN["burgundy"])
    page = (Path(root) / "static" / "approved-public" / "signin.html").read_text(encoding="utf-8")
    if image != APPROVED_SIGNIN["burgundy"]:
        page = page.replace(APPROVED_SIGNIN["burgundy"], image, 1)
        page = page.replace('<body class="entry-login">','<body class="entry-login" data-entry-theme="charcoal">',1)
        page = page.replace('<meta name="theme-color" content="#3c112c">','<meta name="theme-color" content="#101010">',1)
    return HTMLResponse(page)
