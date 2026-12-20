"""Independent browser smoke and responsive screenshot validation.

Runs against an isolated unpacked copy of the production application. No live
accounts, external calls, deployment, or user data are involved.
"""
import functools
import http.server
import json
import sqlite3
import sys
import tempfile
import threading
from pathlib import Path

from playwright.sync_api import sync_playwright
from test_breathing_engine_repair_20261220 import REPO, unpack_original

CAPTURES = REPO / "breathing-browser-repair-captures"
CAPTURES.mkdir(exist_ok=True)
VIEWPORTS = [
    ("phone-portrait", 390, 844),
    ("phone-landscape", 844, 390),
    ("tablet-portrait", 768, 1024),
    ("tablet-landscape", 1024, 768),
    ("desktop", 1440, 900),
]


def main():
    with tempfile.TemporaryDirectory(prefix="aneira-breathing-browser-") as temp:
        root = Path(temp)
        unpack_original(root)
        sys.path.insert(0, str(REPO))
        from aneira_breathing_luxury import install_breathing_luxury

        install_breathing_luxury(root)
        sys.path.insert(0, str(root))
        from breathing_hub.service import BreathingService

        service = BreathingService(str(root / "qa.sqlite3"), root / "static/audio/breath_cues")
        bootstrap = service.bootstrap(1)
        page_path = root / "breathing_hub/breathing_bubble.html"
        html = page_path.read_text(encoding="utf-8")
        assert "<!-- BB_BOOTSTRAP -->" in html
        html = html.replace("<!-- BB_BOOTSTRAP -->", json.dumps(bootstrap), 1)
        page_path.write_text(html, encoding="utf-8")

        class Handler(http.server.SimpleHTTPRequestHandler):
            def __init__(self, *args, **kwargs):
                super().__init__(*args, directory=str(root), **kwargs)
            def log_message(self, *args):
                pass

        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        worker = threading.Thread(target=server.serve_forever, daemon=True)
        worker.start()
        base = f"http://127.0.0.1:{server.server_port}/breathing_hub/breathing_bubble.html"
        try:
            with sync_playwright() as playwright:
                browser = playwright.chromium.launch(headless=True)
                for name, width, height in VIEWPORTS:
                    page = browser.new_page(viewport={"width": width, "height": height})
                    errors = []
                    page.on("pageerror", lambda exc: errors.append(str(exc)))
                    result = page.goto(base, wait_until="load")
                    assert result and result.status == 200, (name, "initial HTML")
                    assert page.locator("#bbBreatheBtn").count() == 1, name
                    assert page.locator("#bbSpokenBtn").count() == 1, name
                    page.wait_for_timeout(300)
                    assert not errors, (name, "JavaScript errors", errors)
                    for scene, label in [
                        ("golden_lotus", "Golden Lotus"),
                        ("starlight_veil", "Moonlight"),
                    ]:
                        if scene == "starlight_veil":
                            page.locator("#bbVisualPick").click()
                            page.locator(".bb-option-card").filter(has_text=label).first.click()
                            page.locator("#bbDrawerClose").click()
                        assert page.locator("#bbLotusStage").get_attribute("data-visual") == scene, (name, scene)
                        metrics = page.evaluate("""() => {
                          const stage=document.getElementById('bbLotusStage').getBoundingClientRect();
                          const start=document.getElementById('bbBreatheBtn').getBoundingClientRect();
                          const voice=document.getElementById('bbSpokenBtn').getBoundingClientRect();
                          return {overflow:document.documentElement.scrollWidth-innerWidth,
                            stageW:stage.width,stageH:stage.height,
                            buttonH:start.height, voiceH:voice.height,
                            viewH:innerHeight,
                            documentH:document.documentElement.scrollHeight};
                        }""")
                        assert metrics["overflow"] <= 2, (name, scene, "horizontal overflow", metrics)
                        assert metrics["documentH"] <= height+2, (name, scene, "vertical overflow", metrics)
                        assert metrics["stageW"] >= 200 and metrics["stageH"] >= 180, (name, scene, metrics)
                        assert metrics["buttonH"] >= 36 and metrics["voiceH"] >= 36, (name, scene, metrics)
                        file = CAPTURES / f"{name}-{scene}.png"
                        page.screenshot(path=str(file), full_page=True)
                        print("PASS RESPONSIVE", name, scene, metrics, flush=True)
                    # Exercise actual browser event wiring, not only DOM presence.
                    if name == "phone-portrait":
                        page.locator("#bbSpokenBtn").click()
                        assert page.locator("#bbSpokenBtn").get_attribute("aria-pressed") == "true"
                        page.locator("#bbBreatheBtn").click()
                        page.wait_for_timeout(220)
                        assert page.locator("#bbBreatheBtn").inner_text().strip() == "Pause"
                        page.locator("#bbBreatheBtn").click()
                        assert page.locator("#bbBreatheBtn").inner_text().strip() == "Resume"
                        page.locator("#bbBreatheBtn").click()
                        assert page.locator("#bbBreatheBtn").inner_text().strip() == "Pause"
                        page.locator("#bbStopBtn").click()
                        assert page.locator("#bbBreatheBtn").inner_text().strip() == "Begin Breathing"
                        assert not errors, (name, "interaction errors", errors)
                        print("PASS BROWSER CONTROLS start/pause/resume/stop/affirmation-toggle")
                    page.close()
                browser.close()
        finally:
            server.shutdown()
            server.server_close()


if __name__ == "__main__":
    main()
