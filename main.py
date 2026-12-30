from pathlib import Path
import json
from fastapi import FastAPI
from fastapi.responses import HTMLResponse, JSONResponse

app = FastAPI(title="ANEIRA", docs_url=None, redoc_url=None, openapi_url=None)
ROOT = Path(__file__).parent
ROUTES = json.loads((ROOT / "routes.json").read_text())

@app.get("/health")
@app.get("/healthz")
def health():
    return {"status": "ok", "mode": "structural-shell"}

@app.post("/api/billing/stripe/webhook")
def billing_unavailable():
    return JSONResponse({"detail": "Billing integration temporarily unavailable"}, status_code=503)

def page_handler(spec):
    def page():
        # Only public structural placeholders are available until authentication is rebuilt.
        if spec["access"] != "public":
            return HTMLResponse((ROOT / spec["file"]).read_text(), status_code=503, headers={"Cache-Control": "no-store", "X-ANEIRA-Access": spec["access"]})
        return HTMLResponse((ROOT / spec["file"]).read_text())
    return page

for route, spec in ROUTES.items():
    app.add_api_route(route, page_handler(spec), methods=["GET"], name=route)
