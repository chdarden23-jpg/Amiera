"""Exercise approval with the production PostgreSQL compatibility adapter, isolated CI DB."""
import json
import os
from datetime import date
from types import SimpleNamespace

import pytest
from cryptography.fernet import Fernet

from aneira_aai.approval import transaction, approve_draft
from test_structured_planning import plan


@pytest.mark.skipif(not os.getenv("ANEIRA_CI_POSTGRES_DSN"), reason="Disposable PostgreSQL required")
def test_postgres_encrypted_atomic_approval(monkeypatch):
    import psycopg
    from postgres_compat import connect
    dsn = os.environ["ANEIRA_CI_POSTGRES_DSN"]
    with psycopg.connect(dsn) as raw:
        raw.execute("CREATE TABLE IF NOT EXISTS aneira_migration_control(id bigint PRIMARY KEY,status text)")
        raw.execute("INSERT INTO aneira_migration_control VALUES(1,'verified') ON CONFLICT(id) DO NOTHING")
        raw.execute("CREATE TABLE IF NOT EXISTS records(id bigserial PRIMARY KEY,user_id bigint NOT NULL,kind text NOT NULL,item_key text NOT NULL,payload bytea NOT NULL,updated double precision NOT NULL,UNIQUE(user_id,kind,item_key))")
    monkeypatch.setenv("ANEIRA_DB_BACKEND","postgres")
    store=SimpleNamespace(FERNET=Fernet(Fernet.generate_key()),connect=lambda:connect(dsn))
    p=plan()
    p["target_date"]=None
    p["new_routines"]=[{"name":"Budget Review","steps":["Review balance"]}]
    with transaction(store, 101) as tx:
        tx.put("dashboard_daily_routine","r1",{"scope":"mainstream","name":"Existing","steps":[{"id":"s","text":"Record"}]})
        tx.put("dashboard_goal_achievement_draft","draft",{"scope":"mainstream","version":1,"response":p})
    with pytest.raises(RuntimeError):
        with transaction(store,101) as tx:
            tx.put("dashboard_goal","rollback",{"title":"Should not persist"})
            raise RuntimeError("synthetic rollback")
    result=approve_draft(store,101,"draft",1,["r1"],[0],today=date.today())
    gid=result["goal_id"]
    with transaction(store,101) as tx:
        assert tx.get("dashboard_goal","rollback") is None
        assert tx.get("dashboard_goal",gid)["steps"][0]["actions"][0]["done"] is False
        assert len(tx.list("dashboard_daily_routine"))==2
        assert tx.get("dashboard_goal_achievement_draft","draft")["approved_goal_id"]==gid
    assert approve_draft(store,101,"draft",1,["r1"],[0])["already_saved"] is True
    with transaction(store,102) as tx:
        assert tx.get("dashboard_goal",gid) is None
    with psycopg.connect(dsn) as raw:
        payload=raw.execute("SELECT payload FROM records WHERE user_id=101 AND kind='dashboard_goal' AND item_key=%s",(gid,)).fetchone()[0]
        assert b"Save for a car" not in bytes(payload)
        assert json.loads(store.FERNET.decrypt(bytes(payload)))["title"]=="Save for a car"
