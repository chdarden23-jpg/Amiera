from fastapi import FastAPI
from fastapi.responses import HTMLResponse, JSONResponse

app = FastAPI(title='ANEIRA', docs_url=None, redoc_url=None, openapi_url=None)

@app.get('/health')
@app.get('/healthz')
def health():
    return {'status': 'ok', 'mode': 'empty-shell'}

@app.get('/', response_class=HTMLResponse)
def home():
    return '<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>ANEIRA</title></head><body></body></html>'

@app.post('/api/billing/stripe/webhook')
def billing_unavailable():
    return JSONResponse({'detail': 'Billing integration temporarily unavailable'}, status_code=503)
