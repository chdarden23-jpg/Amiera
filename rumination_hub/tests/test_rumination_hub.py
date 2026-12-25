import os
from pathlib import Path
import subprocess
import sys

from cryptography.fernet import Fernet


ROOT = Path(__file__).resolve().parents[2]


def test_hub_in_real_app(tmp_path):
    env = os.environ.copy()
    env.update(
        ANEIRA_DATABASE=str(tmp_path / "app.sqlite3"),
        ANEIRA_DB_BACKEND="sqlite",
        ANEIRA_ENCRYPTION_KEY=Fernet.generate_key().decode(),
        PYTHONDONTWRITEBYTECODE="1",
    )
    subprocess.run(
        [sys.executable, "-c", """
from html.parser import HTMLParser
from fastapi.testclient import TestClient
from aneira_home_champagne import _render
import main

class Assets(HTMLParser):
    def __init__(self):
        super().__init__()
        self.urls = []
        self.inline_scripts = 0

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'script':
            if 'src' in attrs:
                self.urls.append(attrs['src'])
            else:
                self.inline_scripts += 1
        if tag == 'link' and attrs.get('rel') == 'stylesheet':
            self.urls.append(attrs['href'])

home = _render('<div></div>', '0')
assert home.count('data-home-tool="rumination"') == 1
assert 'href="/rumination-hub/"' in home
assert 'Hypnosis, Cognitive Shuffle &amp; Emotion vs. Logic' in home

with TestClient(main.app) as client:
    assert client.get('/').status_code == 200
    for path in ('/rumination-hub/', '/rumination-hub/hypnosis/',
                 '/rumination-hub/cognitive-shuffle/', '/rumination-hub/emotion-logic/'):
        response = client.get(path, follow_redirects=False)
        assert response.status_code == 200, path
        assert "script-src 'self'" in response.headers['content-security-policy']
        assert response.headers['x-content-type-options'] == 'nosniff'
        assets = Assets()
        assets.feed(response.text)
        assert assets.inline_scripts == 0
        for url in assets.urls:
            asset = client.get(url, follow_redirects=False)
            assert asset.status_code == 200, url
            assert 'javascript' in asset.headers['content-type'] if url.endswith('.js') else 'text/css' in asset.headers['content-type']
    for path in ('/rumination-hub/hypnosis/static/audio_engine.js',
                 '/static/js/aneira_hypnosis_audio.js',
                 '/static/aneira_master_tokens.css',
                 '/rumination-hub/cognitive-shuffle/static/audio_engine.js',
                 '/static/js/aneira_cognitive_shuffle_audio.js',
                 '/static/aneira_master_tokens.css',
                 '/rumination-hub/hypnosis/api/tracks',
                 '/rumination-hub/cognitive-shuffle/api/session'):
        assert client.get(path).status_code == 200, path
"""],
        cwd=ROOT, env=env, check=True, timeout=120,
    )
