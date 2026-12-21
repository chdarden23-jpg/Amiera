"""Isolated real ANEIRA app and browser acceptance; synthetic accounts only."""
import os
import sys
import tempfile
import threading
import time
from pathlib import Path
from cryptography.fernet import Fernet
import httpx
import uvicorn
from playwright.sync_api import sync_playwright, expect

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
with tempfile.TemporaryDirectory() as tmp:
    os.environ.update(ANEIRA_DB_BACKEND="sqlite",ANEIRA_DATABASE=str(Path(tmp)/"synthetic.sqlite3"),
                      ANEIRA_ENCRYPTION_KEY=Fernet.generate_key().decode(),ANEIRA_INSECURE_LOCAL="1",ANEIRA_MIGRATION_MODE="off")
    for k in ("ANEIRA_POSTGRES_DSN","DATABASE_URL","ANEIRA_DEMO_MODE","STRIPE_SECRET_KEY","STRIPE_API_KEY","GEMINI_API_KEY"):
        os.environ.pop(k,None)
    import main as application
    mod=sys.modules["aneira_app_membership"]
    server=uvicorn.Server(uvicorn.Config(application.app,host="127.0.0.1",port=8765,log_level="warning"))
    thread=threading.Thread(target=server.run,daemon=True)
    thread.start()
    base="http://127.0.0.1:8765"
    try:
        for _ in range(160):
            try:
                if httpx.get(base+"/health",timeout=1).status_code==200:break
            except httpx.HTTPError: pass
            if not thread.is_alive():raise RuntimeError("Application boot failed")
            time.sleep(.25)
        else:raise RuntimeError("Application not ready")
        email="acoustic-qa@example.invalid"
        password="Synthetic-Acoustic-4217!"
        mod.storage.register(email,password)
        token=mod.storage.login(email,password)
        uid=int(mod.storage.identify(token))
        with mod.storage.connect() as db:
            db.execute("INSERT OR IGNORE INTO aneira_complimentary_memberships(user_id,created_at,granted_by) VALUES(?,?,?)",(uid,time.time(),uid))
        with httpx.Client(base_url=base,cookies={"aneira_session":token},follow_redirects=True,timeout=20) as c:
            assert mod.membership.access(uid)["active"]
            hub=c.get("/rumination-hub")
            assert hub.status_code==200 and "Cognitive Shuffle" in hub.text and "Emotion vs. Logic" in hub.text and "/rumination-hub/acoustic/" in hub.text and "Acoustic Hypnosis" in hub.text and "Acoustic Reset" not in hub.text,hub.status_code
            for path in ["/rumination-hub/acoustic/","/rumination-hub/emotion-vs-logic","/api/rumination-engine/presets","/api/rumination-engine/scripts/standard"]:
                r=c.get(path)
                assert r.status_code==200,(path,r.status_code,r.text[:160])
            cues=c.get("/api/rumination-engine/scripts/standard").json()["cues"]
            assert cues[2]["text"]=="Let your attention rest on the sound. With every easy breath, allow your body to relax a little more."
            for cue in cues:
                assert cue["audio_url"],cue
                r=c.get(cue["audio_url"])
                assert r.status_code==200 and r.headers["content-type"].startswith("audio/mpeg") and len(r.content)>1000,(cue,r.status_code)
            r=c.post("/api/rumination-engine/sdit-words",json={"count":10})
            assert r.status_code==200 and len(r.json()["words"])==10
            r=c.post("/api/rumination-engine/sessions",json={"user_id":"wrong","preset_key":"acute","hardware_profile":"speaker","duration_sec":180,"words_shown":15})
            assert r.status_code==200 and r.json()["user_id"]==str(uid),(r.status_code,r.text)
            assert c.get("/api/rumination-engine/sessions/wrong").status_code==403
            assert httpx.get(base+"/api/rumination-engine/presets").status_code in (401,403)
            print("PASS actual app authenticated routes, five MP3s, existing hub navigation and session ownership")
        with sync_playwright() as playwright:
            browser=playwright.chromium.launch(headless=True,args=["--no-sandbox","--autoplay-policy=no-user-gesture-required"])
            try:
                for theme in ("botanical","amethyst"):
                  mod.storage.save(uid,"member_account_profile","global_theme",{"theme":theme})
                  for width,height in ((320,568),(375,667),(390,844),(430,932),(768,1024),(1280,800),(812,375)):
                    context=browser.new_context(viewport={"width":width,"height":height})
                    context.add_cookies([{"name":"aneira_session","value":token,"url":base}])
                    page=context.new_page()
                    errors=[]
                    word_requests=[]
                    page.on("request",lambda request: word_requests.append(request.url) if "/sdit-words" in request.url else None)
                    page.on("pageerror",lambda error:errors.append(str(error)))
                    page.on("console",lambda message: errors.append(message.text) if message.type=="error" and ("Content Security Policy" in message.text or "Refused to execute" in message.text) else None)
                    response=page.goto(base+"/rumination-hub/acoustic/",wait_until="networkidle")
                    assert response.status==200
                    expect(page.locator("h1")).to_have_text("Acoustic Hypnosis")
                    assert page.title()=="ANEIRA — Acoustic Hypnosis"
                    assert page.locator("html").get_attribute("data-aneira-theme")==theme
                    assert page.locator("meta[name=theme-color]").get_attribute("content")==("#102D27" if theme=="botanical" else "#210B35")
                    assert page.locator(".hyp-chrome").is_visible() and page.locator(".hyp-footer").is_visible()
                    assert page.locator("#beatDisplay").is_hidden()
                    assert page.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--an-depth-color').trim()").lower()==("#102d27" if theme=="botanical" else "#210b35")
                    assert page.evaluate("getComputedStyle(document.body).backgroundImage.includes('gradient')")
                    assert page.evaluate("getComputedStyle(document.querySelector('.hyp-stage')).backgroundImage.includes('gradient')")
                    assert page.evaluate("getComputedStyle(document.querySelector('.hyp-title h1')).fontFamily.includes('Playfair Display')")
                    assert page.evaluate("getComputedStyle(document.body).fontFamily.includes('Inter')")
                    assert page.locator("#sditWord,#cadenceSelect,.sdit-word").count()==0
                    assert "SDIT" not in page.locator("body").inner_text()
                    for selector in ("#startBtn","#pauseBtn","#interruptBtn","#stopBtn","#profileSelect","#durationSelect","#volume"):
                        assert page.locator(selector).is_visible(),(width,height,selector)
                    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth+1"),(width,height,"horizontal")
                    assert page.evaluate("document.documentElement.scrollHeight <= innerHeight+1"),(width,height,"vertical",page.evaluate("document.documentElement.scrollHeight"))
                    page.locator("#durationSelect").select_option("acute")
                    page.locator("#profileSelect").select_option("speaker")
                    with page.expect_response(lambda response: "/rumination-hub/acoustic/audio/1.mp3" in response.url and response.status == 200,timeout=12000):
                        page.locator("#startBtn").click()
                    expect(page.locator("#phaseLabel")).to_have_text("INTERRUPTION",timeout=12000)
                    page.wait_for_timeout(1200)
                    page.locator("#pauseBtn").click()
                    expect(page.locator("#pauseBtn")).to_have_text("Resume",timeout=12000)
                    paused=page.locator("#timeDisplay").inner_text()
                    page.wait_for_timeout(1200)
                    assert page.locator("#timeDisplay").inner_text()==paused
                    page.locator("#pauseBtn").click()
                    expect(page.locator("#pauseBtn")).to_have_text("Pause",timeout=12000)
                    page.locator("#profileSelect").select_option("headphones")
                    page.locator("#interruptBtn").click()
                    page.locator("#stopBtn").click()
                    expect(page.locator("#phaseLabel")).to_have_text("READY",timeout=12000)
                    assert page.locator("#timeDisplay").inner_text()=="00:00 / 03:00"
                    assert not word_requests,word_requests
                    assert not errors,(width,height,errors)
                    print("PASS real app Chromium viewport",theme,width,height,"both profiles start/pause/resume/interrupt/stop")
                    context.close()
            finally:
                browser.close()
    finally:
        server.should_exit=True
        thread.join(timeout=5)
