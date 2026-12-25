import os
from pathlib import Path
import subprocess
import sys

from cryptography.fernet import Fernet


ROOT = Path(__file__).resolve().parents[1]


def test_app_starts_without_legacy_rumination(tmp_path):
    env = os.environ.copy()
    env.update(
        ANEIRA_DATABASE=str(tmp_path / "app.sqlite3"),
        ANEIRA_DB_BACKEND="sqlite",
        ANEIRA_ENCRYPTION_KEY=Fernet.generate_key().decode(),
        PYTHONDONTWRITEBYTECODE="1",
    )
    subprocess.run(
        [sys.executable, "-c", """
import sys
from pathlib import Path
from fastapi.testclient import TestClient
import main

root = Path(sys.modules['aneira_app_membership'].__file__).parent
for suffix in ('.py', '.html', '.js', '.css'):
    assert not (root / 'dashboard' / ('rumination_hub' + suffix)).exists()
routes = {getattr(route, 'path', '') for route in main.app.routes}
assert not routes.intersection({
    '/rumination', '/rumination-hub', '/cognitive-shuffle',
    '/emotion-vs-logic', '/reality-check',
})
with TestClient(main.app) as client:
    assert client.get('/').status_code == 200
    assert client.get('/disengagement-chamber/', follow_redirects=False).status_code == 404
    for path in ('/cognitive-shuffle', '/emotion-vs-logic', '/reality-check'):
        assert client.get(path, follow_redirects=False).status_code == 404
    assert client.get('/rumination-hub/').status_code == 200
"""],
        cwd=ROOT, env=env, check=True, timeout=120,
    )


def test_shared_theme_has_no_legacy_shuffle_selectors():
    for name in ("integration.css", "master.css", "public-safe.css"):
        css = (ROOT / "luxury_ui" / name).read_text(encoding="utf-8")
        assert "#panel-shuffle" not in css
        assert ".rumination-tool-nav" not in css
