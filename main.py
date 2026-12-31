from pathlib import Path
import json
from fastapi import FastAPI
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from grief_routes import router as grief_router

app = FastAPI(title="ANEIRA", docs_url=None, redoc_url=None, openapi_url=None)
app.include_router(grief_router)
ROOT = Path(__file__).parent
ROUTES = json.loads((ROOT / "routes.json").read_text())

@app.get("/health")
@app.get("/healthz")
def health():
    return {"status": "ok", "mode": "foundation"}

@app.post("/api/billing/stripe/webhook")
def billing_unavailable():
    return JSONResponse({"detail": "Billing integration temporarily unavailable"}, status_code=503)

@app.get("/assets/css/design-system.css", include_in_schema=False)
def design_system_stylesheet():
    return FileResponse(ROOT / "assets" / "css" / "design-system.css", media_type="text/css")

def page_handler(spec, has_id=False):
    def page():
        # Private operational pages remain closed until verified role authentication is implemented.
        if spec["access"] not in ("public", "member"):
            return HTMLResponse("Authentication required", status_code=401, headers={"Cache-Control": "no-store"})
        return HTMLResponse((ROOT / spec["file"]).read_text(), headers={"Cache-Control": "no-store", "X-ANEIRA-Access": spec["access"]})
    if not has_id:
        return page

    def page_with_id(id: str):
        return page()

    return page_with_id

for route, spec in ROUTES.items():
    if route.startswith("/admin/partners/"):
        spec = {**spec, "access": "partner-administration"}
    app.add_api_route(route, page_handler(spec, "{id}" in route), methods=["GET"], name=route)
