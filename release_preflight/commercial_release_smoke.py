"""Combined release verification. Disposable database only; no real transactions."""
import os,sys,tempfile
from pathlib import Path
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient
from release_preflight.real_app_qa import prepare_verified_database

def run():
    dsn=os.environ["ANEIRA_CI_POSTGRES_DSN"]
    assert dsn.startswith("postgresql://test_user:") and "@localhost:5432/aneira_test" in dsn
    with tempfile.TemporaryDirectory() as d:
        os.environ.update(ANEIRA_DB_BACKEND="postgres",ANEIRA_POSTGRES_DSN=dsn,
            ANEIRA_DATABASE=str(Path(d)/"isolated.sqlite"),ANEIRA_ENCRYPTION_KEY=Fernet.generate_key().decode(),ANEIRA_INSECURE_LOCAL="1")
        os.environ.pop("ANEIRA_DEMO_MODE",None)
        prepare_verified_database(dsn,d)
        import main
        mod=sys.modules["aneira_app_membership"]
        with TestClient(main.app) as c:
            assert c.get("/health").status_code==200
            for path in ("/","/login","/create-account","/contact"):
                res=c.get(path); assert res.status_code==200,(path,res.status_code)
            users=[]
            for i in range(2):
                email=f"release-smoke-{i}@example.invalid"
                password="Synthetic-Release-Only-2489"
                mod.storage.register(email,password)
                token=mod.storage.login(email,password)
                uid=int(mod.storage.identify(token))
                with mod.storage.connect() as db:
                    db.execute("INSERT OR IGNORE INTO aneira_complimentary_memberships(user_id,created_at,granted_by) VALUES(?,?,?)",(uid,1,uid))
                assert mod.membership.access(uid)["active"]
                users.append((uid,token))
            c.cookies.set("aneira_session",users[0][1])
            for path in ("/dashboard/","/my-account","/dashboard/daily-check-in","/daily-routines","/achievement-center","/affirmations","/sleep-suite","/breathing-bubble","/interactive-journaling","/rumination-hub","/grief-hub","/dv-hub/"):
                res=c.get(path);assert res.status_code==200,(path,res.status_code)
                assert "/static/luxury/master.css" in res.text,path
            headers={"Origin":"http://testserver"}
            pref=c.patch("/api/member-account/preferences",json={"global_theme":"amethyst"},headers=headers)
            assert pref.status_code==200,pref.text
            assert 'data-aneira-theme="amethyst"' in c.get("/my-account").text
            assert 'data-aneira-theme="protected"' in c.get("/grief-hub").text
            assert 'data-aneira-theme="protected"' in c.get("/dv-hub/").text
            assert c.get("/api/private-dashboard/affirmation-unified/catalog").status_code==200
            assert c.get("/api/private-dashboard/affirmation-workspace/identity").status_code==200
            boot=c.get("/api/sleep/bootstrap");assert boot.status_code==200,boot.text
            data=boot.json();assert len(data["environments"])==66
            env=data["environments"][0]["id"]
            mix=c.post("/api/sleep/mixes",json={"name":"Synthetic release mix","base_environment_id":env,"mix":{"primary":.4}},headers=headers)
            assert mix.status_code==201,mix.text
            mid=mix.json()["mix"]["id"];assert mid is not None
            edited=c.patch(f"/api/sleep/mixes/{mid}",json={"name":"Renamed release mix"},headers=headers);assert edited.status_code==200,edited.text
            c.cookies.set("aneira_session",users[1][1])
            assert not c.get("/api/sleep/mixes").json()["custom_mixes"]
            assert c.patch(f"/api/sleep/mixes/{mid}",json={"name":"Unauthorized"},headers=headers).status_code==404
            assert c.get("/api/member-account/preferences").json()["global_theme"]=="botanical"
            c.cookies.set("aneira_session",users[0][1])
            assert c.delete(f"/api/sleep/mixes/{mid}",headers=headers).status_code==200
            print("PASS: actual combined PostgreSQL runtime, synthetic login, member access, route delivery, theme persistence, specialist palette isolation, adaptive API and Sleep Suite CRUD/isolation",flush=True)
if __name__=="__main__":run()
