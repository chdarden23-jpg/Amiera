"""Isolated PostgreSQL integration and fixture-driven API contract tests.
No production account, production credential, SQLite fallback, or mock runtime provider.
Run only against a disposable empty PostgreSQL database explicitly supplied by the operator.
"""
import copy
import os
from datetime import date
import uuid
from unittest.mock import patch
import pytest
import psycopg
from fastapi.testclient import TestClient
from achievement_center.adapters.intelligence_provider import register_intelligence_provider
from achievement_center.adapters.research import register_research_provider
from achievement_center.intelligence.engine import compute_quantitative_plan, parse_target_date, compute_goal_progress, routine_matches_date
from database import session_digest
from main import app

URL=os.getenv("ANEIRA_AC_TEST_DATABASE_URL")
pytestmark=pytest.mark.skipif(not URL,reason="Disposable PostgreSQL URL required.")

class FictionalContractProvider:
    """Only registered explicitly by this test. NOT a live Gemini test."""
    def decide_next_question(self, qa_history, extracted_facts):
        questions=[("starting_position","What is your verified current savings balance?"),
                   ("baseline_value","What is your numeric baseline in dollars?"),
                   ("target_value","What is your numeric target in dollars?"),
                   ("target_date","What local calendar deadline are you targeting?")]
        supplied={x["category_key"] for x in qa_history}
        for k,q in questions:
            if k not in supplied:return {"ready_to_generate":False,"category_key":k,"question_text":q,"is_required":True,"reason":"isolated contract fixture"}
        return {"ready_to_generate":True,"category_key":None,"question_text":None,"is_required":False,"reason":"isolated contract fixture"}

    def generate_strategy(self, qa_history, extracted_facts, quant_baseline, research_records):
        return {"goal_title":"Emergency Fund — Fictional Test Goal","exact_objective":qa_history[0]["answer_text"],
           "starting_position":"$1,200 known savings","completed_work":"Account opened","success_criteria":"Statement verifies $6,000",
           "target_date":quant_baseline["target_date"],"recommended_strategy":"Calculate the savings gap, schedule transfers, reconcile the monthly statement.",
           "rationale":"A verified balance is the outcome; transfers are activity.","resources_and_requirements":"Existing savings account and monthly transfer budget.",
           "milestones":[{"id":"m1","order_index":0,"title":"Confirm baseline","description":"Review the account statement","due_date":quant_baseline["start_date"],"prerequisites":[],"completion_criteria":"Statement balance recorded"},
                         {"id":"m2","order_index":1,"title":"Reach $6,000","description":"Accumulate verified savings","due_date":quant_baseline["target_date"],"prerequisites":["m1"],"completion_criteria":"Statement balance equals or exceeds $6,000"}],
           "actions":[{"id":"a1","milestone_id":"m1","title":"Review statement","deliverable":"Record verified current balance","scheduled_date":quant_baseline["start_date"],"dependency_ids":[]},
                      {"id":"a2","milestone_id":"m2","title":"Schedule transfer","deliverable":"Confirm monthly deposit","scheduled_date":quant_baseline["target_date"],"dependency_ids":["a1"]}],
           "routines":[{"id":"r1","name":"Monthly savings review","recurrence_rule":"DAILY","start_date":quant_baseline["start_date"],"steps":[{"title":"Record current balance","order_index":0}]}],
           "obstacles_and_contingencies":[{"obstacle":"Unexpected expense","contingency":"Recalculate the transfer amount."}],
           "measurements":[{"metric_name":"Balance","baseline_value":quant_baseline["baseline_value"],"target_value":quant_baseline["target_value"],"unit":"USD"}],
           "proposed_calendar":[{"type":"dated_action","title":"Review statement","date":quant_baseline["start_date"]}],
           "research_references":research_records,"intake_record":qa_history,"provider_mode":"TEST_ONLY_FICTIONAL_CONTRACT"}

    def reassess_strategy(self,current_plan,progress_snapshot,revision_request,research_records):
        assert isinstance(progress_snapshot,dict) and "progress" in progress_snapshot
        result=copy.deepcopy(current_plan)
        result["recommended_strategy"] += " | Reviewed instruction: "+revision_request
        result["research_references"]=research_records
        return result


def fictional_research(query,objective,domain):
    return {"provider_name":"TEST_ONLY_FICTIONAL_CONTRACT","query_text":query,"synthesis":"Synthetic research record for persistence testing only.",
            "limitations":"No live sources queried in this test.","sources":[],"is_fixture":True}


def prepare_database():
    with psycopg.connect(URL) as c:
        existing=c.execute("SELECT count(*) FROM pg_tables WHERE schemaname='public'").fetchone()[0]
        assert existing == 0, "The Achievement Center integration test requires an empty disposable database."
        c.execute("CREATE TABLE users(id BIGINT GENERATED BY DEFAULT AS IDENTITY PRIMARY KEY,email TEXT NOT NULL,password_hash TEXT NOT NULL,created DOUBLE PRECISION NOT NULL,role TEXT NOT NULL DEFAULT 'user',disabled INTEGER NOT NULL DEFAULT 0)")
        c.execute("CREATE TABLE sessions(token_hash TEXT PRIMARY KEY,user_id BIGINT NOT NULL REFERENCES users(id),expires DOUBLE PRECISION NOT NULL)")
        for name in ("a","b","not_entitled","expired"):
            mid=c.execute("INSERT INTO users(email,password_hash,created) VALUES(%s,'not_a_password',0) RETURNING id",(name+"@example.test",)).fetchone()[0]
            c.execute("INSERT INTO sessions(token_hash,user_id,expires) VALUES(%s,%s,%s)",(session_digest(name+"-synthetic-token"),mid,0 if name=="expired" else 9999999999))
        c.execute("CREATE TABLE aneira_complimentary_memberships(user_id bigint primary key)")
        c.execute("INSERT INTO aneira_complimentary_memberships SELECT id FROM users WHERE email IN ('a@example.test','b@example.test','expired@example.test')")


def sign_in(c, name):
    c.cookies.clear()
    c.cookies.set("aneira_session",name+"-synthetic-token")
    r=c.get("/api/achievement/entry-state")
    if r.status_code==200:c.headers["X-ANEIRA-CSRF"]=c.cookies.get("aneira_csrf")
    return r


def ok(r):
    assert r.status_code==200,(r.status_code,r.text[:1000])
    return r.json()


def test_complete_isolated_workflow():
    prepare_database()
    with patch.dict(os.environ,{"DATABASE_URL":URL,"GEMINI_API_KEY":""}), TestClient(app) as c:
        assert app.state.achievement_center_engine is not None
        assert c.get("/health").status_code==200
        assert c.get("/api/achievement/entry-state",headers={"X-ANEIRA-Member-Id":"1"}).status_code==401
        assert sign_in(c,"expired").status_code==401
        assert sign_in(c,"not_entitled").status_code==403
        assert ok(sign_in(c,"a"))["goals"]==[]
        assert c.get("/achievement-center").status_code==200
        assert "design-system.js" not in c.get("/achievement-center").text
        c.headers["X-ANEIRA-CSRF"]="bad"
        assert c.post("/api/achievement/drafts",json={}).status_code==403
        ok(sign_in(c,"a"))
        d=ok(c.post("/api/achievement/drafts",json={"timezone":"Pacific/Auckland"}));did=d["draft_id"];q=d["next_question"]
        data={"category_key":q["category_key"],"question_text":q["question_text"],"answer_text":"Save $6,000 in an emergency fund"}
        # A genuine missing-key failure, without making up a question or saving a fake response.
        assert c.post(f"/api/achievement/drafts/{did}/answer",json=data).status_code==503
        assert ok(c.get(f"/api/achievement/drafts/{did}"))["qa_history"]==[]
        register_intelligence_provider(FictionalContractProvider())
        r=ok(c.post(f"/api/achievement/drafts/{did}/answer",json=data))
        # Enter four adaptive questions supplied only by the test provider.
        for answer in ("$1,200 already saved","1200","6000","2030-06-30"):
            q=r["next_question"];r=ok(c.post(f"/api/achievement/drafts/{did}/answer",json={"category_key":q["category_key"],"question_text":q["question_text"],"answer_text":answer}))
        assert r["next_question"]["ready_to_generate"]
        assert len(ok(c.get(f"/api/achievement/drafts/{did}"))["qa_history"])==5
        key="same-ac-test-key"
        g=ok(c.post(f"/api/achievement/drafts/{did}/generate",json={"approved_start_date":"2027-01-01","idempotency_key":key}))
        gid, pid=g["goal_id"],g["proposal_id"]
        quant=g["payload"]["quantitative_analysis"]
        assert quant["target_date"]=="2030-06-30" and quant["target_gap"]==4800
        assert ok(c.post(f"/api/achievement/drafts/{did}/generate",json={"idempotency_key":key}))["proposal_id"]==pid
        before=ok(c.get(f"/api/achievement/goals/{gid}"));assert not before["milestones"] and not before["actions"]
        assert c.post(f"/api/achievement/goals/{gid}/research",json={"query_text":"Savings account terms"}).status_code==503
        # Explicitly fixture-only research contract for persistence tests.
        register_research_provider(fictional_research)
        assert ok(c.post(f"/api/achievement/goals/{gid}/research",json={"query_text":"Fictional research test"}))["is_fixture"] is True
        for action in ("add_milestone","break_down","adjust_timeline","explore_strategy","curate_routines"):
            rev=ok(c.post(f"/api/achievement/goals/{gid}/proposals/{pid}/revise",json={"revision_action":action,"notes":"Test revision "+action}))
            assert rev["proposal_id"]!=pid and rev["review"]["passed"]
            pid=rev["proposal_id"]
        ap=ok(c.post(f"/api/achievement/goals/{gid}/approve",json={"proposal_id":pid}))
        assert ap["status"]=="approved"
        assert ok(c.post(f"/api/achievement/goals/{gid}/approve",json={"proposal_id":pid}))["status"]=="already_approved"
        w=ok(c.get(f"/api/achievement/goals/{gid}"))
        assert len(w["milestones"])==3 and len(w["actions"])==2 and len(w["routines"])==1
        assert all(x["id"] not in ("m1","m2","a1","a2","r1") for x in w["milestones"]+w["actions"]+w["routines"])
        assert w["actions"][0]["milestone_id"] in {x["id"] for x in w["milestones"]}
        assert w["progress"]["execution_completion_pct"]==0
        assert w["routines"][0]["scheduled_today"] is True
        assert w["calendar"]
        for typ,item in (("milestone",w["milestones"][0]),("dated_action",w["actions"][0]),("routine_step",w["routines"][0]["steps"][0])):
            assert ok(c.post(f"/api/achievement/goals/{gid}/complete",json={"item_type":typ,"item_id":item["id"],"completed":True}))["completed"]
            changed=ok(c.get(f"/api/achievement/goals/{gid}"))
            if typ=="milestone":
                assert changed["progress"]["execution_completed"]==1 and changed["progress"]["execution_completion_pct"]==20
                assert changed["progress"]["task_completion_pct"]==0
                assert any(e["status"]=="completed" and item["title"] in e["title"] for e in changed["calendar"])
            if typ=="dated_action":
                assert changed["progress"]["execution_completion_pct"]==40
                assert changed["progress"]["task_completion_pct"]==50
            if typ=="routine_step":
                assert changed["progress"]["execution_completion_pct"]==40
                assert changed["routines"][0]["steps"][0]["completed"]
        ok(c.post(f"/api/achievement/goals/{gid}/complete",json={"item_type":"milestone","item_id":w["milestones"][0]["id"],"completed":False}))
        assert ok(c.get(f"/api/achievement/goals/{gid}"))["progress"]["execution_completion_pct"]==20
        ok(c.post(f"/api/achievement/goals/{gid}/complete",json={"item_type":"milestone","item_id":w["milestones"][0]["id"],"completed":True}))
        ok(c.post(f"/api/achievement/goals/{gid}/notes",json={"content":"Test note <script>unaltered text</script>"}))
        ok(c.post(f"/api/achievement/goals/{gid}/measurements",json={"metric_name":"Balance","current_value":1350,"unit":"USD"}))
        ok(c.post(f"/api/achievement/goals/{gid}/milestones",json={"title":"Additional verified check","completion_criteria":"Statement reconciliation","due_date":"2030-01-01"}))
        updated=ok(c.get(f"/api/achievement/goals/{gid}"))
        assert updated["progress"]["actions_completed"]==1 and updated["progress"]["milestones_completed"]==1
        assert updated["progress"]["routine_step_completions"]==1
        assert updated["progress"]["execution_completion_pct"]==33.3
        assert len(updated["measurements"])>=2 and all("recorded_at" in m for m in updated["measurements"])
        assert updated["notes"][0]["content"]=="Test note <script>unaltered text</script>"
        assert any(m["current_value"]==1350 for m in updated["measurements"])
        pdfs=[]
        for kind in ("complete_overview","intake_qa","approved_strategy","research_report","milestone_detail"):
            pdf=c.get(f"/api/achievement/goals/{gid}/exports/{kind}")
            assert pdf.status_code==200 and pdf.content[:4]==b"%PDF";pdfs.append(pdf.content)
        assert len(set(pdfs))==5
        for status in ("paused","active","completed","archived"):
            assert ok(c.patch(f"/api/achievement/goals/{gid}/status",json={"status":status}))["status"]==status
        ok(sign_in(c,"b"))
        for path in (f"/api/achievement/goals/{gid}",f"/api/achievement/drafts/{did}",f"/api/achievement/goals/{gid}/exports/complete_overview"):
            assert c.get(path).status_code==404
        assert c.post(f"/api/achievement/goals/{gid}/notes",json={"content":"cross member"}).status_code==404
        assert c.post(f"/api/achievement/goals/{gid}/approve",json={"proposal_id":pid}).status_code==404
        assert c.get("/api/daily-routines/day").status_code==404
        # No shared Daily Check-Off schema created.
        with psycopg.connect(URL) as conn:
            assert not conn.execute("SELECT tablename FROM pg_tables WHERE schemaname='public' AND tablename LIKE 'dc_%'").fetchall()
            assert conn.execute("SELECT count(*) FROM ac_goals").fetchone()[0]==1
            assert conn.execute("SELECT count(*) FROM ac_document_exports").fetchone()[0]==5
        # Same client idempotency key may be used independently by another member.
        other=ok(c.post("/api/achievement/drafts",json={"timezone":"America/Los_Angeles"}))
        other_id=other["draft_id"]
        for value in ("Save a separate fictional fund","$1,200 already saved","1200","6000","2030-06-30"):
            q=other["next_question"]
            other=ok(c.post(f"/api/achievement/drafts/{other_id}/answer",json={"category_key":q["category_key"],"question_text":q["question_text"],"answer_text":value}))
        second=ok(c.post(f"/api/achievement/drafts/{other_id}/generate",json={"idempotency_key":key}))
        assert second["goal_id"]!=gid and second["proposal_id"]!=pid
        ok(c.post(f"/api/achievement/goals/{second['goal_id']}/approve",json={"proposal_id":second["proposal_id"]}))
        second_workspace=ok(c.get(f"/api/achievement/goals/{second['goal_id']}"))
        first_ids={x["id"] for x in w["milestones"]+w["actions"]+w["routines"]}
        second_ids={x["id"] for x in second_workspace["milestones"]+second_workspace["actions"]+second_workspace["routines"]}
        assert first_ids.isdisjoint(second_ids)
        for ident in first_ids|second_ids:uuid.UUID(ident)
        assert ok(c.patch(f"/api/achievement/goals/{second['goal_id']}/status",json={"status":"deleted"}))["status"]=="deleted"
        assert c.get(f"/api/achievement/goals/{second['goal_id']}").status_code==404
        assert ok(c.get("/api/achievement/entry-state"))["goals"]==[]
        assert ok(sign_in(c,"a"))["goals"][0]["id"]==gid
        assert parse_target_date("2032-02-29",date(2027,1,1)).isoformat()=="2032-02-29"

def test_live_provider_transport_contract_without_external_credentials():
    """Exercise live adapter request/response contract, not real external service acceptance."""
    import asyncio, json
    from urllib.error import HTTPError
    from sqlalchemy.util.concurrency import greenlet_spawn
    from achievement_center.adapters import gemini
    from achievement_center.adapters.research import ResearchProviderNotConfiguredError
    observed=[]
    def transport(model,key,payload):
        observed.append((model,payload))
        if len(observed)==1:
            raise HTTPError(None,404,"test-only model missing",{},None)
        if payload.get("tools"):
            return {"candidates":[{"content":{"parts":[{"text":"Synthetic response for protocol validation."}]},"finishReason":"STOP",
                "groundingMetadata":{"webSearchQueries":["test protocol"],"groundingChunks":[{"web":{"title":"Test source","uri":"https://example.test/source"}}]}}]}
        return {"candidates":[{"content":{"parts":[{"text":json.dumps({"ready_to_generate":True,"category_key":None,"question_text":None,"is_required":False,"reason":"fixture"})}]},"finishReason":"STOP"}]}
    async def check():
        with patch.dict(os.environ,{"GEMINI_API_KEY":"TEST_ONLY_NON_SECRET","GEMINI_MODEL":"gemini-3.5-flash-lite"}), patch.object(gemini,"_transport",transport):
            response=await greenlet_spawn(gemini.GeminiAchievementProvider().decide_next_question,[{"category_key":"outcome","answer_text":"test"}],{})
            assert response["ready_to_generate"] is True
            assert observed[0][0]=="gemini-3.5-flash-lite" and observed[1][0]=="gemini-3.1-flash-lite"
            result=await greenlet_spawn(gemini.grounded_research,"protocol test","fictional goal","general")
            assert result["sources"][0]["url"]=="https://example.test/source"
            assert observed[-1][0]=="gemini-2.5-flash-lite"
            assert observed[-1][1]["tools"]==[{"googleSearch":{}}]
        def quota_error(*args):
            raise HTTPError(None,429,"test-only response",{},None)
        with patch.dict(os.environ,{"GEMINI_API_KEY":"TEST_ONLY_NON_SECRET"}), patch.object(gemini,"_transport",quota_error):
            with pytest.raises(ResearchProviderNotConfiguredError, match="HTTP 429"):
                await greenlet_spawn(gemini.grounded_research,"test","test","test")
        attempted=[]
        def legacy_not_available(model,key,payload):
            attempted.append(model)
            raise HTTPError(None,404,"test-only eligibility response",{},None)
        with patch.dict(os.environ,{"GEMINI_API_KEY":"TEST_ONLY_NON_SECRET"}), patch.object(gemini,"_transport",legacy_not_available):
            with pytest.raises(ResearchProviderNotConfiguredError, match="HTTP 404"):
                await greenlet_spawn(gemini.grounded_research,"test","test","test")
            assert attempted==["gemini-2.5-flash-lite"]
        with patch.dict(os.environ,{"GEMINI_API_KEY":""}):
            with pytest.raises(ResearchProviderNotConfiguredError):
                await greenlet_spawn(gemini.grounded_research,"test","test","test")
    asyncio.run(check())

def test_execution_progress_and_archive_recurrence():
    m=[{"status":"completed"},{"status":"pending"}]
    a=[{"status":"pending"},{"status":"pending"}]
    observed=compute_goal_progress(m,a,12,[])
    assert observed["execution_completion_pct"]==25
    assert observed["task_completion_pct"]==0
    assert observed["routine_step_completions"]==12
    assert observed["outcome_verified"] is False
    assert compute_goal_progress([],[],0,[])["execution_completion_pct"] is None
    assert routine_matches_date("WEEKENDS","2027-01-01",date(2027,1,2))
    assert not routine_matches_date("WEEKENDS","2027-01-03",date(2027,1,2))
    assert not routine_matches_date("MON,WED,FRI",None,date(2027,1,2))
    assert routine_matches_date("MON,WED,FRI",None,date(2027,1,4))
