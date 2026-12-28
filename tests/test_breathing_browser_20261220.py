"""Independent browser smoke and responsive screenshot validation.

Runs against an isolated unpacked copy of the production application. No live
accounts, external calls, deployment, or user data are involved.
"""
import http.server
import json
import sys
import tempfile
import threading
from pathlib import Path

from playwright.sync_api import sync_playwright
from test_breathing_engine_repair_20261220 import REPO, unpack_original

sys.path.insert(0, str(REPO))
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
        from aneira_breathing_luxury import install_breathing_luxury
        from aneira_breathing_focus import install_breathing_focus

        install_breathing_luxury(root)
        install_breathing_focus(root)
        controller_path = root / "static/js/breathing_bubble_controller.js"
        controller = controller_path.read_text(encoding="utf-8")
        narrator = "const bbNarrator=createAffirmationNarrator(audio,notice,()=>s.status==='running',affirmationClip,ANEIRA_BREATH_RECORDING_VERSIONS);"
        assert controller.count(narrator) == 1, "Narrator test hook anchor changed"
        controller_path.write_text(
            controller.replace(narrator, narrator + "\nwindow.__qaNarrator=bbNarrator;", 1),
            encoding="utf-8",
        )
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
                    def fulfill_api(route):
                        payload = route.request.post_data_json or {}
                        route.fulfill(json={"preferences": payload, "session_id": 1, "summary": {}})
                    page.route("**/api/breathing/**", fulfill_api)
                    result = page.goto(base, wait_until="load")
                    assert result and result.status == 200, (name, "initial HTML")
                    assert page.locator("#bbBreatheBtn").count() == 1, name
                    assert page.locator("#bbSpokenBtn").count() == 1, name
                    page.wait_for_timeout(300)
                    assert not errors, (name, "JavaScript errors", errors)
                    spoken = page.get_by_role("checkbox", name="Spoken affirmations")
                    assert spoken.is_checked(), (name, "Spoken should default on")
                    assert page.evaluate("window.__qaNarrator.isEnabled()"), (name, "Narrator should default on")
                    spoken_label = spoken.locator("..")
                    voice_height = spoken_label.bounding_box()["height"]
                    spoken_label.click()
                    assert not spoken.is_checked(), name
                    assert not page.evaluate("window.__qaNarrator.isEnabled()"), name
                    spoken_label.click()
                    assert spoken.is_checked(), name
                    assert page.evaluate("window.__qaNarrator.isEnabled()"), name
                    if name == "phone-portrait":
                        print("PASS BROWSER SPOKEN default/on/off and narrator state", flush=True)
                        page.locator('[data-drawer="sound"]').click()
                        previews = page.locator("#bbDrawer [data-preview]").evaluate_all(
                            "buttons => buttons.map(button => button.dataset.preview)"
                        )
                        assert len(previews) == 7, previews
                        assert not {"cues_only", "chimes_only", "whale_dream"} & set(previews), previews
                        assert "Chimes Only" not in page.locator("#bbDrawer").inner_text()
                        assert "Whale Dream" not in page.locator("#bbDrawer").inner_text()
                        page.locator("#bbDrawerClose").click()
                        print("PASS BROWSER SOUND DRAWER seven active previews; retired sounds absent", flush=True)
                    for scene, label in [
                        ("golden_lotus", "Golden Lotus"),
                        ("purple_gold_shimmer", "Purple & Gold Shimmer"),
                    ]:
                        page.locator('[data-drawer="visual"]').click()
                        choice = page.locator(f'#bbDrawer [data-choice="{scene}"]')
                        assert label in choice.inner_text(), (name, scene, label)
                        choice.click()
                        page.locator("#bbStartSession").click()
                        page.wait_for_function("document.querySelector('#bbShell').dataset.bbView === 'session'")
                        assert page.locator("#bbLotusStage").get_attribute("data-visual") == scene, (name, scene)
                        metrics = page.evaluate("""() => {
                          const stage=document.getElementById('bbLotusStage').getBoundingClientRect();
                          const start=document.getElementById('bbBreatheBtn').getBoundingClientRect();
                          return {overflow:document.documentElement.scrollWidth-innerWidth,
                            stageW:stage.width,stageH:stage.height,
                            buttonH:start.height,
                            viewH:innerHeight,
                            documentH:document.documentElement.scrollHeight};
                        }""")
                        assert metrics["overflow"] <= 2, (name, scene, "horizontal overflow", metrics)
                        assert metrics["documentH"] <= height+2, (name, scene, "vertical overflow", metrics)
                        assert metrics["stageW"] >= 200 and metrics["stageH"] >= 180, (name, scene, metrics)
                        assert metrics["buttonH"] >= 36 and voice_height >= 36, (name, scene, metrics, voice_height)
                        file = CAPTURES / f"{name}-{scene}.png"
                        page.screenshot(path=str(file), full_page=True)
                        print("PASS RESPONSIVE", name, scene, metrics, "voiceH", voice_height, flush=True)
                        if name == "phone-portrait" and scene == "golden_lotus":
                            assert page.locator("#bbBreatheBtn").inner_text().strip() == "Pause"
                            page.locator("#bbBreatheBtn").click()
                            assert page.locator("#bbBreatheBtn").inner_text().strip() == "Resume"
                            page.locator("#bbBreatheBtn").click()
                            assert page.locator("#bbBreatheBtn").inner_text().strip() == "Pause"
                        page.locator("#bbStopBtn").click()
                        assert page.locator("#bbBreatheBtn").inner_text().strip() == "Begin Breathing"
                        assert not errors, (name, "interaction errors", errors)
                        page.locator("#bbReturnLibrary").click()
                    if name == "phone-portrait":
                        print("PASS BROWSER CONTROLS start/pause/resume/stop", flush=True)
                    page.close()
                browser.close()
        finally:
            server.shutdown()
            server.server_close()


if __name__ == "__main__":
    main()
