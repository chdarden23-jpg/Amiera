"""ANEIRA Chamber restored audio integration test against unpacked running app."""
import os,tempfile,glob,sys
from pathlib import Path
sys.path.insert(0,str(Path.cwd()))
os.environ.setdefault("ANEIRA_DATABASE",str(Path(tempfile.gettempdir())/"aneira_chamber_ci.sqlite3"))
os.environ.setdefault("ANEIRA_DB_BACKEND","sqlite")
from cryptography.fernet import Fernet
os.environ["ANEIRA_ENCRYPTION_KEY"]=Fernet.generate_key().decode("ascii")
import main
from aneira_disengagement_original import ORIGINAL_AUDIO_ENGINE
assets=list(Path(tempfile.gettempdir()).glob("aneira_membership_*/static/js/disengagement_engine.js"))
assert assets, "No extracted Chamber JS was found in initialized application"
target=max(assets,key=lambda p:p.stat().st_mtime)
text=target.read_text(encoding="utf-8")
assert text.count(ORIGINAL_AUDIO_ENGINE)==1, "Live unpacked app does not contain historical audio engine"
assert "const consentLayer=" in text
assert "fetch('/disengagement-chamber/api/modes')" in text
paths=[getattr(route,"path","") for route in main.app.routes]
print("ROUTE_INSPECTION total",len(paths),"first",paths[:55],"chamber",[path for path in paths if "disengagement" in path],flush=True)
for rr in main.app.routes:
 if not getattr(rr,"path","") or "chamber" in str(getattr(rr,"name","")).lower() or "disengag" in str(getattr(rr,"endpoint","")).lower():
  print("ROUTE_DETAIL",type(rr).__name__,repr(getattr(rr,"path","")),repr(getattr(rr,"name","")),repr(getattr(rr,"endpoint",None)),flush=True)
from fastapi.testclient import TestClient
with TestClient(main.app) as client:
 for url in ("/disengagement-chamber/","/disengagement-chamber/api/modes"):
  response=client.get(url,follow_redirects=False)
  print("CHAMBER_HTTP",url,response.status_code,response.headers.get("location"),flush=True)
  assert response.status_code not in (404,500), "Chamber route is inaccessible"
print("PASS Chamber routes via actual HTTP ASGI client")
print("PASS full ANEIRA application startup installed historical Chamber AudioEngine")
print("PASS Chamber router, consent, and mode loader still present")
