"""Private preview access: no member links, APIs or assets."""
from fastapi import FastAPI, APIRouter
from fastapi.testclient import TestClient
from types import SimpleNamespace
from stillness_key_integration import install as stillness
from betrayal_recovery.integration import install as betrayal
from aneira_member_directory import install_directory, _entry

def test_private_preview_routes_and_home(tmp_path):
    dashboard = tmp_path / "dashboard"
    dashboard.mkdir()
    home = dashboard / "index.html"
    original = '<section id="hubs" aria-label="Specialized Support Hubs"><a href="/grief-hub/">Grief Hub</a></section>'
    home.write_text(original)
    class Store:
        def identify_profile(self, token):
            return {"id": 1, "role": "admin"} if token == "admin" else ({"id": 2, "role": "member"} if token == "member" else None)
        def list_records(self, *args):
            return []
    app = FastAPI()
    store = Store()
    membership = SimpleNamespace(access=lambda uid: {"active": True})
    stillness(app, store, membership, tmp_path, admin_only=True)
    betrayal(app, store, membership, tmp_path, approved_name="Betrayal Recovery", admin_only=True)
    assert home.read_text() == original
    paths = ["/stillness-key", "/stillness-key/player.js", "/api/stillness-key/config",
             "/betrayal-recovery", "/betrayal-recovery/assets/lab.js", "/api/betrayal-recovery/catalog"]
    with TestClient(app) as client:
        assert client.get("/api/stillness-key/config").status_code == 401
        assert client.get("/api/betrayal-recovery/catalog").status_code == 401
        client.cookies.set("aneira_session", "member")
        for path in paths:
            assert client.get(path, follow_redirects=False).status_code == 403, path
        client.cookies.set("aneira_session", "admin")
        for path in paths:
            assert client.get(path, follow_redirects=False).status_code == 200, path

def test_private_preview_directory():
    router = APIRouter()
    items = [_entry("s", "The Stillness Key", "/stillness-key#rf", "Private", "resonance"),
             _entry("b", "Betrayal Recovery", "/betrayal-recovery/tool/identity", "Private", "betrayal"),
             _entry("c", "Daily Check-In", "/dashboard/daily-check-in", "Check in", "daily check in")]
    directory = install_directory(router, lambda request: 1, lambda request: True, catalog=items, hide_private_previews=True)
    assert "/stillness-key" not in str(directory.recommend("resonance"))
    assert "/betrayal-recovery" not in str(directory.recommend("betrayal"))
