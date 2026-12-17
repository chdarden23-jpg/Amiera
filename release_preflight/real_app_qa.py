"""Real ANEIRA HTTP + disposable PostgreSQL + Chromium/WebKit release QA.

No production connection or real member data. All records are synthetic.
"""
import os
import re
import tempfile
import time
import threading
from pathlib import Path

from cryptography.fernet import Fernet
import httpx
import uvicorn
from playwright.sync_api import sync_playwright, expect

def prepare_verified_database(dsn, directory):
    """Build a real synthetic SQLite application snapshot, then migrate and reconcile it."""
    import subprocess
    import sys
    from migration import migrate, snapshot
    import psycopg
    directory=Path(directory)
    main_path=directory/"aneira.sqlite3"
    education_path=directory/"aneira_education.sqlite3"
    env=dict(os.environ, ANEIRA_DB_BACKEND="sqlite", ANEIRA_DATABASE=str(main_path))
    env.pop("ANEIRA_POSTGRES_DSN",None)
    env.pop("DATABASE_URL",None)
    env["ANEIRA_MIGRATION_MODE"]="off"
    subprocess.run([sys.executable,"-c", 
        "import main; from fastapi.testclient import TestClient; "
        "c=TestClient(main.app); c.__enter__(); "
        "assert c.get('/health').status_code==200; c.__exit__(None,None,None)"],
        env=env,check=True,timeout=120)
    if not main_path.is_file() or not education_path.is_file():
        raise RuntimeError("Expected actual SQLite app and education databases: "+str(list(directory.iterdir())))
    m=directory/"main_snapshot.sqlite3"
    e=directory/"education_snapshot.sqlite3"
    snapshot.snapshot(main_path,m)
    snapshot.snapshot(education_path,e)
    report=migrate.inspect_both(m,e)
    manifest={"format":"aneira-sqlite-backup-v1","sources":{
        k:{"sha256":v["sha256"],"tables":{t:{"count":x["count"],"digest":x["digest"]} for t,x in v["tables"].items()}}
        for k,v in report.items()}}
    migrate.verify_manifest(report,manifest)
    verified=migrate.copy_to_pg(report,m,e,dsn,"public",create_schema=False)
    assert verified and all(v["digest_match"] for v in verified.values())
    with psycopg.connect(dsn) as conn:
        assert conn.execute("SELECT status FROM aneira_migration_control WHERE id=1").fetchone()==("verified",)
    print(f"PASS canonical migration of {len(verified)} synthetic tables",flush=True)

def run():
    dsn=os.environ.get("ANEIRA_CI_POSTGRES_DSN", "")
    if not dsn.startswith("postgresql://test_user:") or "@localhost:5432/aneira_test" not in dsn:
        raise RuntimeError("Only the disposable CI PostgreSQL service is authorized")
    with tempfile.TemporaryDirectory() as d:
        os.environ["ANEIRA_POSTGRES_DSN"]=dsn
        os.environ["ANEIRA_DB_BACKEND"]="postgres"
        os.environ["ANEIRA_DATABASE"]=str(Path(d)/"isolated.sqlite")
        os.environ["ANEIRA_ENCRYPTION_KEY"]=Fernet.generate_key().decode()
        os.environ["ANEIRA_INSECURE_LOCAL"]="1"
        os.environ.pop("ANEIRA_DEMO_MODE",None)
        prepare_verified_database(dsn,d)
        import main
        import sys
        mod=sys.modules["aneira_app_membership"]
        config=uvicorn.Config(main.app,host="127.0.0.1",port=8765,log_level="warning")
        server=uvicorn.Server(config)
        thread=threading.Thread(target=server.run,daemon=True)
        thread.start()
        try:
            url="http://127.0.0.1:8765"
            for _ in range(120):
                try:
                    if httpx.get(url+"/health",timeout=1).status_code==200:break
                except httpx.HTTPError:pass
                if not thread.is_alive():raise RuntimeError("ANEIRA boot failed")
                time.sleep(.25)
            else:raise RuntimeError("ANEIRA health did not become ready")
            users=[]
            for index in range(3):
                email=f"betrayal-ci-{index}@example.invalid"
                password="Synthetic-test-only-4132"
                mod.storage.register(email,password)
                token=mod.storage.login(email,password)
                uid=int(mod.storage.identify(token))
                if index<2:
                    with mod.storage.connect() as db:
                        db.execute("INSERT OR IGNORE INTO aneira_complimentary_memberships(user_id,created_at,granted_by) VALUES(?,?,?)",(uid,time.time(),uid))
                    assert mod.membership.access(uid)["active"] is True
                users.append((uid,token))
            def client(index):
                return httpx.Client(base_url=url,cookies={"aneira_session":users[index][1]},headers={"Origin":url,"X-Betrayal-Opt-In":"true"},timeout=15)
            api="/api/betrayal-recovery"
            with client(0) as a,client(1) as b,client(2) as inactive:
                assert inactive.get(api+"/catalog").status_code==403
                for c in (a,b):
                    res=c.post(api+"/consent",json={"granted":True})
                    assert res.status_code==200,res.text
                res=a.post(api+"/sessions",json={"engine":"equity","before":7.,"after":4.,"elapsed_seconds":30.,"consent":True})
                assert res.status_code==200,res.text
                res=b.post(api+"/daily",json={"date":"2026-12-17","distress":6.,"consent":True})
                assert res.status_code==200,res.text
                assert a.get(api+"/progress").json()["session_count"]==1
                assert b.get(api+"/progress").json()["session_count"]==0
                assert a.get(api+"/progress").json()["observations"]==[]
                assert b.get(api+"/progress").json()["observations"][0]["distress"]==6
                import psycopg
                with psycopg.connect(dsn) as conn:
                    with conn.cursor() as cur:
                        cur.execute("SELECT user_id,kind,count(*) FROM records WHERE kind LIKE 'betrayal_recovery_%%' GROUP BY user_id,kind ORDER BY user_id,kind")
                        rows=cur.fetchall()
                        assert (users[0][0],"betrayal_recovery_session",1) in rows,rows
                        assert (users[1][0],"betrayal_recovery_daily",1) in rows,rows
                for values in ([9,4,3,2],[9,8,7,6]):
                    measured=a.post(api+"/measure/latency",json={"times":[0,30,60,90],"values":values,"threshold":4,"dwell":60,"save":True})
                    assert measured.status_code==200,measured.text
                curve=a.get(api+"/progress").json()["recovery_latency"]
                assert sum(x["recovered"] for x in curve)==1 and sum(x["censored"] for x in curve)==1,curve
                assert b.get(api+"/progress").json()["recovery_latency"]==[]
                print("PASS original Kaplan-Meier estimator wired to member-scoped observed and censored latency",flush=True)
                assert a.delete(api+"/data").status_code==200
                assert a.get(api+"/progress").json()["session_count"]==0
                assert len(b.get(api+"/progress").json()["observations"])==1
                print("PASS real PostgreSQL member isolation, persistence, consent and deletion",flush=True)
            with sync_playwright() as p:
                for browser_type in (p.chromium,p.webkit):
                    browser=browser_type.launch(headless=True)
                    try:
                        for width,height in ((390,844),(1440,900)):
                            context=browser.new_context(viewport={"width":width,"height":height})
                            context.add_cookies([{"name":"aneira_session","value":users[0][1],"url":url}])
                            page=context.new_page()
                            page.goto(url+"/dashboard/",wait_until="domcontentloaded")
                            left=page.locator("#stillness-key-nav")
                            right=page.locator("#betrayal-recovery-nav")
                            left.wait_for(state="visible")
                            right.wait_for(state="visible")
                            l=left.bounding_box();r=right.bounding_box()
                            assert l and r and l["x"]+l["width"]<=r["x"]+1,(browser_type.name,width,l,r)
                            assert abs(l["y"]+l["height"]-r["y"]-r["height"])<=3,(l,r)
                            assert l["x"]>=-1 and r["x"]+r["width"]<=width+1,(l,r)
                            assert left.get_attribute("href")=="/stillness-key"
                            right.click()
                            page.wait_for_url("**/betrayal-recovery")
                            page.locator("#toolLinks a").last.wait_for()
                            assert page.locator("#toolLinks a").count()==8
                            page.locator("#toolLinks a").filter(has_text="Cognitive Reentry").click()
                            page.wait_for_url("**/betrayal-recovery/tool/cognition")
                            expect(page.locator("#engine")).to_have_value("cognition")
                            expect(page.locator("#condition")).to_have_value("spectral_field")
                            expect(page.locator("#pageTitle")).to_have_text("Cognitive Reentry")
                            expect(page.locator("body")).not_to_contain_text("Valkyrie experimental technology")
                            # Exercise actual controls and observe HTTP responses/DOM state.
                            # No wait_for_function or evaluated strings: retain strict CSP.
                            with page.expect_response(lambda r: r.url.endswith(api+"/consent") and r.request.method=="POST") as granted:
                                page.locator("#consent").check()
                            assert granted.value.ok and granted.value.json()["granted"] is True
                            expect(page.locator("#consent")).to_be_enabled()
                            page.locator("#audio").check()
                            page.locator("#motion").check()
                            page.locator("#condition").select_option("convergence_regular")
                            with page.expect_response(lambda r: r.url.endswith("/audio/convergence_regular.wav")) as wav:
                                page.locator("#play").click()
                            assert wav.value.ok and wav.value.body()[:4]==b"RIFF"
                            expect(page.locator("#clock")).to_contain_text(re.compile(r"Audio-clock elapsed (?:0\.[2-9][0-9]|[1-9][0-9]*\.[0-9]{2})s"),timeout=20000)
                            page.locator("#stop").click()
                            expect(page.locator("#clock")).to_have_text("Stopped")
                            if browser_type.name=="chromium" and width==390:
                                page.locator("#blocks").select_option("3")
                                with page.expect_response(lambda r:r.url.endswith(api+"/audio/render"),timeout=35000) as rendered:
                                    page.locator("#play").click()
                                assert rendered.value.ok and rendered.value.body()[:4]==b"RIFF"
                                assert rendered.value.headers.get("x-aneira-seed")=="82"
                                expect(page.locator("#clock")).to_contain_text(re.compile(r"Audio-clock elapsed 2[0-9]\.[0-9]{2}s"),timeout=35000)
                                page.locator("#stop").click()
                                expect(page.locator("#clock")).to_have_text("Stopped")
                                print("PASS real browser original DSP continuation, scheduled transition and stop",flush=True)
                            if width==390:
                                page.locator("#condition").select_option("spatial_foa")
                                expect(page.locator("#blocks")).to_have_value("1")
                                with page.expect_response(lambda r:r.url.endswith("/audio/spatial-reference"),timeout=35000) as spatial:
                                    page.locator("#play").click()
                                assert spatial.value.ok and spatial.value.body()[:4]==b"RIFF"
                                expect(page.locator("#details")).to_contain_text("Generic HRTF rendered stereo",timeout=45000)
                                expect(page.locator("#clock")).to_contain_text(re.compile(r"Audio-clock elapsed (?:0\.[2-9][0-9]|[1-9][0-9]*\.[0-9]{2})s"),timeout=30000)
                                page.locator("#stop").click()
                                expect(page.locator("#clock")).to_have_text("Stopped")
                                print(f"PASS {browser_type.name} actual four-channel source decoded to HRTF stereo and played",flush=True)
                            with page.expect_response(lambda r: r.url.endswith(api+"/consent") and r.request.method=="POST") as revoked:
                                page.locator("#consent").uncheck()
                            assert revoked.value.ok and revoked.value.json()["granted"] is False
                            expect(page.locator("#consent")).not_to_be_checked()
                            print(f"PASS {browser_type.name} {width}x{height}: real homepage adjacent bubbles, navigation, tool selection, actual WAV playback and stop",flush=True)
                            if browser_type.name=="chromium" and width==390:
                                page.goto(url+"/betrayal-recovery/tool/identity",wait_until="domcontentloaded")
                                expect(page.locator("#pageTitle")).to_have_text("Identity Evidence Graph")
                                with page.expect_response(lambda r:r.url.endswith(api+"/consent") and r.request.method=="POST") as granted_again:
                                    page.locator("#consent").check()
                                assert granted_again.value.ok
                                expect(page.locator("#consent")).to_be_enabled()
                                page.locator("#skill").fill("coding")
                                page.locator("#skillaction").fill("write")
                                page.locator("#addIdentityPair").click()
                                page.locator(".identity-pair [data-part=skill]").fill("planning")
                                page.locator(".identity-pair [data-part=action]").fill("schedule")
                                page.locator("#runExercise").click()
                                expect(page.locator("#result")).to_contain_text("linked nodes: 2")
                                print("PASS actual browser multi-edge identity graph",flush=True)
                            context.close()
                    finally:
                        browser.close()
        finally:
            server.should_exit=True
            thread.join(timeout=10)

if __name__=="__main__":
    run()
