"""Administrator-only visibility for the Diary and Chamber, without data migration."""
from pathlib import Path
import re

from fastapi import Request
from fastapi.responses import JSONResponse

TOOLS = (("/daily-reflections", "Daily Reflection Diary"),
         ("/disengagement-chamber/", "Disengagement Chamber"))

PRIVATE_PATHS = (
    "/daily-reflections", "/dashboard/daily-reflections",
    "/api/private-dashboard/daily-reflections", "/api/private-dashboard/diary-member-name",
    "/dashboard/aneira-diary-fonts", "/dashboard/aneira-diary-paper", "/dashboard/aneira-diary-assets",
    "/disengagement-chamber", "/static/css/disengagement_chamber.css",
    "/static/js/disengagement_engine.js",
)

def _admin(storage, request):
    token = request.cookies.get("aneira_session")
    profile = storage.identify_profile(token) if token else None
    return bool(profile and profile.get("role") == "admin" and not profile.get("disabled"))


def install_access(app, storage):
    @app.middleware("http")
    async def diary_chamber_staff_only(request: Request, call_next):
        route = request.scope.get("path", request.url.path)
        if any(route == path or route.startswith(path + "/") for path in PRIVATE_PATHS):
            if not _admin(storage, request):
                return JSONResponse({"detail": "Not Found"}, status_code=404,
                                    headers={"Cache-Control": "no-store"})
            response = await call_next(request)
            response.headers["Cache-Control"] = "private, no-store"
            return response
        return await call_next(request)


def admin_workspace_links(page, storage, request):
    if not _admin(storage, request):
        return page
    anchor = '<div class="stats" id="adminStats"'
    if page.count(anchor) != 1:
        raise RuntimeError("Administrator workspace anchor changed")
    links = " ".join(f'<a class="outlined" href="{url}">{label}</a>' for url, label in TOOLS)
    panel = '<section id="admin-private-tools" class="card"><h2>Private Tools</h2><p>' + links + '</p></section>'
    return page.replace(anchor, panel + "\n    " + anchor, 1)


def patch_admin_core(core):
    anchor = "def admin_page():\n"
    if core.count(anchor) != 1:
        raise RuntimeError("Administrator page route changed")
    start = core.index(anchor)
    end = core.index("\n@app.get('/admin/workspace.js')", start)
    section = core[start:end]
    found = " return HTMLResponse(page)\n"
    if section.count(found) != 1:
        raise RuntimeError("Administrator page response changed")
    section = section.replace(anchor, "def admin_page(request: Request):\n").replace(
        found, " from aneira_private_diary_chamber import admin_workspace_links\n"
        " return HTMLResponse(admin_workspace_links(page,storage,request))\n", 1)
    return core[:start] + section + core[end:]


def strip_member_patterns(root: Path):
    # Hide the old tool from views, not the member's existing data or exports.
    html = root / "dashboard/checkin_patterns.html"
    js = root / "dashboard/checkin_patterns.js"
    markup = html.read_text(encoding="utf-8")
    markup, n = re.subn(r'(?m)^.*<h3>Daily Reflections</h3>.*id="reflections-recorded".*\n', "", markup)
    if n != 1:
        raise RuntimeError("Daily Reflection activity anchor changed")
    script = js.read_text(encoding="utf-8")
    old = "  text('reflections-recorded',data.daily_reflections_recorded??0);\n"
    if script.count(old) != 1:
        raise RuntimeError("Daily Reflection activity binding changed")
    html.write_text(markup, encoding="utf-8")
    js.write_text(script.replace(old, "", 1), encoding="utf-8")
