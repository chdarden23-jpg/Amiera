"""Exercise the full ANEIRA production-app startup with restored breathing assets."""
import os,sys,tempfile
from pathlib import Path
sys.path.insert(0,str(Path.cwd()))
os.environ.setdefault("ANEIRA_DATABASE",str(Path(tempfile.gettempdir())/"aneira_breathing_startup_ci.sqlite3"))
os.environ.setdefault("ANEIRA_DB_BACKEND","sqlite")
from cryptography.fernet import Fernet
os.environ["ANEIRA_ENCRYPTION_KEY"]=Fernet.generate_key().decode("ascii")
import main
roots=list(Path(tempfile.gettempdir()).glob("aneira_membership_*/breathing_hub/breathing_bubble.html"))
assert roots,"Missing extracted breathing page"
page=max(roots,key=lambda p:p.stat().st_mtime)
h=page.read_text(encoding="utf-8")
c=(page.parents[1]/"static/css/breathing_bubble.css").read_text(encoding="utf-8")
j=(page.parents[1]/"static/js/breathing_bubble_controller.js").read_text(encoding="utf-8")
assert "ANEIRA_BREATHING_LUXURY_V1" in h and "ANEIRA_RESTORED_BREATHING_V2" in c
assert "Moonlit Phoenix" in j and "Breathing Pattern" in h
from fastapi.testclient import TestClient
with TestClient(main.app) as client:
 for url in ("/breathing-bubble/","/breathing-bubble","/api/breathing/bootstrap","/"):
  response=client.get(url,follow_redirects=False)
  print("BREATHING_HTTP",url,response.status_code,response.headers.get("location"),flush=True)
  assert response.status_code not in (404,500,502,503)
print("PASS complete ANEIRA startup and breathing paths")
print("PASS Breathing Bubble installation active in unpacked app")
