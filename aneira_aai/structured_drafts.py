"""Authenticated, member-scoped draft planning over the existing Gemini transport.

Does not approve or mutate goals or routines. Drafts are distinct from active goals.
No second API key, model configuration, or transport is introduced.
"""
from __future__ import annotations

import uuid
import json
from copy import deepcopy
from datetime import date
from typing import Any

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field, ConfigDict

from .structured_planning import generate, validate_response, InvalidPlan, PlanningUnavailable
from .approval import approve_draft, save_draft_revision, transaction
from .ai_usage import provider_call, usage_scope, record_success, summary
from .goal_research import automatic_research
from .workload_intelligence import assess_workload, explicit_daily_minutes

KIND = "dashboard_goal_achievement_draft"


def gemini_provider(system: str, member_data: str) -> str:
    # Identical underlying call used by aneira_reality_check_engine._generate.
    # Keep prompts, storage, and member context independent of other tools.
    from interactive_journal_engine import _generate_journal_payload
    stage = "independent_review" if "CURRENT ROLE: strategic quality reviewer" in system else "planning_or_synthesis"
    data = provider_call(_generate_journal_payload,{
        "systemInstruction": {"parts": [{"text": system}]},
        "contents": [{"role": "user", "parts": [{"text": member_data}]}],
        "generationConfig": {"temperature": 0.25, "responseMimeType": "application/json"},
    }, stage=stage, timeout=25, retry=False)
    candidates = data.get("candidates") or []
    if not candidates:
        raise PlanningUnavailable("No Gemini planning response.")
    candidate = candidates[0]
    if candidate.get("finishReason") not in (None, "STOP"):
        raise PlanningUnavailable("Gemini planning response incomplete.")
    parts = (candidate.get("content") or {}).get("parts") or []
    result = "".join(p.get("text", "") for p in parts
                     if isinstance(p, dict) and not p.get("thought", False))
    if not result.strip():
        raise PlanningUnavailable("No Gemini planning text.")
    return result


class DraftInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    goal: str = Field(min_length=1, max_length=1200)
    local_date: date
    checkin_opt_in: bool = False
    # Compatibility only: obsolete client controls are ignored.
    public_research_topic: str = Field(default="",max_length=240)
    analytical_inputs: dict[str, Any] = Field(default_factory=dict,max_length=9)


class DraftAnswers(BaseModel):
    model_config = ConfigDict(extra="forbid")
    answers: dict[str, str]
    version: int = Field(ge=1)
    public_research_topic: str = Field(default="",max_length=240)

class DraftResearch(BaseModel):
    model_config = ConfigDict(extra="forbid")
    version: int = Field(ge=1)
    public_research_topic: str = Field(min_length=1,max_length=240)


class DraftRevision(BaseModel):
    model_config = ConfigDict(extra="forbid")
    revision: str = Field(min_length=1, max_length=4000)
    version: int = Field(ge=1)


class DraftApproval(BaseModel):
    model_config = ConfigDict(extra="forbid")
    version: int = Field(ge=1)
    existing_routine_ids: list[str] = Field(default_factory=list, max_length=100)
    new_routine_indices: list[int] = Field(default_factory=list, max_length=30)


def install_structured_drafts(router: APIRouter, storage: Any, member: Any, protect: Any) -> None:
    def read(uid, draft_id):
        row = storage.load(uid, KIND, draft_id)
        if not row or row.get("scope") != "mainstream":
            raise HTTPException(404, "Draft not found.")
        return row

    def get_context(uid, row):
        routines = [
            {"id": r["key"], "name": r["data"].get("name", "Routine"), "steps": [s.get("text","") for s in r["data"].get("steps",[]) if isinstance(s,dict)]}
            for r in storage.list_records(uid, "dashboard_daily_routine")
            if r.get("key") and r.get("data", {}).get("scope", "mainstream") == "mainstream"
        ]
        checkin = None
        if row["checkin_opt_in"]:
            checkin = next((
                r["data"] for r in storage.list_records(uid, "dashboard_checkin")
                if r.get("data", {}).get("scope", "mainstream") == "mainstream"
                and str(r["data"].get("local_date") or r["data"].get("entry_date") or "")[:10]
                == row["local_date"]
            ), None)
        return routines, checkin

    def calculate(uid, row, revision=None):
        routines, checkin = get_context(uid, row)
        try:
            def research(topics):
                # Never send member records, routines or check-in data to a public search adapter.
                report=automatic_research(topics)
                row["public_research"]=report
                return report
            with usage_scope(storage,uid,"strategic_revision" if revision is not None else "goal_planning"):
                return generate(gemini_provider, goal=row["goal"], answers=row["answers"],
                            routines=routines, checkin=checkin,
                            checkin_authorized=row["checkin_opt_in"], today=date.today(),
                            prior={**row["response"],"saved_research":row.get("research_library",[])} if row.get("response") else None, revision=revision if revision is not None else row.get("member_revision"),
                            research=row.get("public_research"), researcher=research)
        except PlanningUnavailable:
            raise HTTPException(503, "ANEIRA could not reach the planning service. Your answers are still here. Select Continue to retry. No goal or routine was changed.") from None
        except InvalidPlan:
            raise HTTPException(422, "ANEIRA could not finish a reliable plan after reviewing it. Your answers are still here. Select Continue to retry or adjust an answer. No goal or routine was changed.") from None

    def response(draft_id, row):
        # Internal research and diagnostics are retained in the encrypted draft, not the member UI.
        visible={k:v for k,v in row["response"].items() if k not in ("research_topics","evidence_report","analysis_requests")}
        return {"draft_id": draft_id, "version": row["version"],
                "generation_source": "gemini", "response": visible,
                "approved_goal_id":row.get("approved_goal_id"), "research_library":row.get("research_library",[]), "original_goal":row.get("goal"), "intake_answers":list((row.get("answers") or {}).values()), "pending_answers":row.get("pending_answers",{})}

    @router.get("/api/achievement/drafts")
    def unfinished_drafts(request:Request):
        uid=member(request)
        rows=storage.list_records(uid,KIND)
        return {"drafts":[{"draft_id":r["key"],"goal":r["data"].get("goal","Unfinished goal")}
                          for r in rows if r.get("data",{}).get("scope")=="mainstream"
                          and not r["data"].get("approved_goal_id")]}

    @router.get("/api/achievement/ai-usage")
    def member_usage(request:Request):
        return summary(storage,member(request))

    @router.post("/api/achievement/goals/draft")
    def start(payload: DraftInput, request: Request):
        uid = member(request)
        protect(request)
        if not payload.goal.strip():
            raise HTTPException(422, "Enter a goal.")
        if abs((payload.local_date - date.today()).days) > 1:
            raise HTTPException(422, "Invalid local date.")
        draft_id = uuid.uuid4().hex
        row = {"scope": "mainstream", "goal": payload.goal.strip(),
               "local_date": payload.local_date.isoformat(), "checkin_opt_in": payload.checkin_opt_in,
               "answers": {}, "version": 1}
        row["response"] = calculate(uid, row)
        with transaction(storage,uid) as tx:
            tx.put(KIND,draft_id,row)
            if row["response"].get("status")=="proposal":
                record_success(tx,"new_goals",draft_id)
        return response(draft_id, row)

    @router.get("/api/achievement/goals/draft/{draft_id}")
    def get_draft(draft_id: str, request: Request):
        return response(draft_id, read(member(request), draft_id))

    @router.delete("/api/achievement/goals/draft/{draft_id}")
    def delete_draft(draft_id: str, request: Request):
        uid = member(request)
        protect(request)
        # Only unfinished drafts owned by this member may be discarded.
        # An approved draft remains part of the canonical goal's provenance.
        with transaction(storage, uid) as tx:
            row = tx.get(KIND, draft_id)
            if not row or row.get("scope") != "mainstream":
                raise HTTPException(404, "Draft not found.")
            if row.get("approved_goal_id"):
                raise HTTPException(409, "Delete the approved goal through Goal Management.")
            tx.erase(KIND, draft_id)
        return {"deleted": True}

    @router.put("/api/achievement/goals/draft/{draft_id}/partial-answers")
    def save_partial_answers(draft_id:str,payload:DraftAnswers,request:Request):
        uid=member(request);protect(request)
        with transaction(storage,uid) as tx:
            row=tx.get(KIND,draft_id)
            if not row or row.get("scope")!="mainstream":raise HTTPException(404,"Draft not found.")
            if row.get("approved_goal_id") or row["version"]!=payload.version or row["response"].get("status")!="questions":raise HTTPException(409,"Draft changed.")
            allowed={q["id"] for q in row["response"]["questions"]}
            if not set(payload.answers)<=allowed or any(len(v)>4000 for v in payload.answers.values()):raise HTTPException(422,"Invalid draft answers.")
            row["pending_answers"]=payload.answers
            tx.put(KIND,draft_id,row)
        return {"saved":True}

    @router.post("/api/achievement/goals/draft/{draft_id}/respond")
    def respond(draft_id: str, payload: DraftAnswers, request: Request):
        uid = member(request)
        protect(request)
        row = read(uid, draft_id)
        if row.get("approved_goal_id") or row["version"] != payload.version:
            raise HTTPException(409, "This draft changed. Reopen the latest version.")
        previous = row["response"]
        if previous["status"] != "questions":
            raise HTTPException(409, "No follow-up questions are awaiting answers.")
        allowed = {q["id"] for q in previous["questions"]}
        if not payload.answers or set(payload.answers) != allowed:
            raise HTTPException(422, "Answer the questions in this draft.")
        if any(not v.strip() or len(v) > 4000 for v in payload.answers.values()):
            raise HTTPException(422, "Enter valid answers.")
        # Include the actual question alongside each response, not only a transient ID.
        questions = {q["id"]: q["text"] for q in previous["questions"]}
        answers = dict(row["answers"])
        for key, value in payload.answers.items():
            answers[f"{row['version']}:{key}"[:80]] = (questions[key] + "\nMember answer: " + value)[:5200]
        if len(answers) > 40:
            raise HTTPException(422, "This draft has reached its conversation limit.")
        updated = {**row, "answers": answers, "pending_answers":{}, "version": row["version"] + 1}
        updated["response"] = calculate(uid, updated)
        save_draft_revision(storage, uid, draft_id, payload.version, updated)
        return response(draft_id, updated)

    @router.post("/api/achievement/goals/draft/{draft_id}/research")
    def refresh_research(draft_id: str, payload: DraftResearch, request: Request):
        uid=member(request)
        protect(request)
        row=read(uid,draft_id)
        if row.get("approved_goal_id") or row["version"]!=payload.version:
            raise HTTPException(409,"This draft changed. Reopen the latest version.")
        if row["response"].get("status")!="proposal":
            raise HTTPException(409,"Finish the current question round first.")
        # Cached clients may still call this endpoint; do not transmit their raw topic.
        updated={**row,"version":row["version"]+1,"public_research":None}
        updated["response"]=calculate(uid,updated)
        save_draft_revision(storage,uid,draft_id,payload.version,updated)
        return response(draft_id,updated)

    @router.post("/api/achievement/goals/draft/{draft_id}/revise")
    def revise(draft_id: str, payload: DraftRevision, request: Request):
        uid = member(request)
        protect(request)
        row = read(uid, draft_id)
        if row.get("approved_goal_id") or row["version"] != payload.version:
            raise HTTPException(409, "This draft changed. Reopen the latest version.")
        if not payload.revision.strip():
            raise HTTPException(422, "Enter the change you want.")
        updated = {**row, "version": row["version"] + 1, "member_revision": payload.revision.strip()}
        updated["response"] = calculate(uid, updated, payload.revision.strip())
        save_draft_revision(storage, uid, draft_id, payload.version, updated,usage_category="strategic_revisions")
        return response(draft_id, updated)

    # A proposed revision is separate from the member's saved draft.
    # Each independently selectable group is revalidated together before commit.
    groups = {
        "strategy": ("strategy", "success_criteria"),
        "schedule": ("target_date", "milestones"),
        "measurements": ("measurements",),
        "routines": ("existing_routine_ids", "new_routines"),
        "guidance": ("constraints", "resources", "barriers", "contingencies", "tips"),
    }

    def editable(uid, draft_id, version):
        row = read(uid, draft_id)
        if row.get("approved_goal_id") or row["version"] != version or row["response"].get("status") != "proposal":
            raise HTTPException(409, "Reopen the latest unapproved plan.")
        return row

    def checked(uid, row, proposal):
        routines, _ = get_context(uid, row)
        try:
            validated = validate_response(json.dumps(proposal, ensure_ascii=False), {r["id"] for r in routines}, date.today())
        except InvalidPlan as exc:
            raise HTTPException(422, "These changes conflict with a deadline, dependency, or plan requirement. Review the selection.") from exc
        if validated["status"] != "proposal":
            raise HTTPException(422, "A complete proposal is required.")
        return {**proposal, **validated,
                "workload_assessment":assess_workload(validated,date.today(),explicit_daily_minutes(row["goal"],row["answers"]))}

    @router.post("/api/achievement/goals/draft/{draft_id}/refinement")
    def refinement(draft_id: str, payload: DraftRevision, request: Request):
        uid = member(request)
        protect(request)
        row = editable(uid, draft_id, payload.version)
        prior = {**row["response"],"tips":row["response"].get("tips",[])}
        work = deepcopy(row)
        work["response"] = calculate(uid, work, "Refine only the requested parts of the existing proposal. Preserve all unaffected fields, IDs, actions, and dependencies. Do not change the member goal title. Member request: " + payload.revision.strip())
        candidate = checked(uid, row, work["response"])
        if candidate["goal_title"] != prior["goal_title"]:
            candidate["goal_title"] = prior["goal_title"]
        changes = {name: {k: candidate[k] for k in keys} for name,keys in groups.items() if any(candidate[k]!=prior[k] for k in keys)}
        if not changes:
            return {"changes": {}, "version": row["version"]}
        token = uuid.uuid4().hex
        with transaction(storage,uid) as tx:
            tx.put("dashboard_goal_draft_refinement", token, {"scope":"mainstream","draft_id":draft_id,"version":row["version"],"changes":changes})
            import hashlib
            key=f"{draft_id}:{row['version']}:"+hashlib.sha256(payload.revision.strip().encode()).hexdigest()
            record_success(tx,"strategic_revisions",key)
        return {"id":token,"changes":changes,"version":row["version"]}

    @router.post("/api/achievement/goals/draft/{draft_id}/apply-refinement")
    def apply_refinement(draft_id: str, payload: dict, request: Request):
        uid=member(request)
        protect(request)
        row=editable(uid,draft_id,payload.get("version"))
        token=payload.get("id")
        if not isinstance(token,str): raise HTTPException(422,"Choose a proposed revision.")
        saved=storage.load(uid,"dashboard_goal_draft_refinement",token)
        if not saved or saved.get("scope")!="mainstream" or saved.get("draft_id")!=draft_id or saved.get("version")!=row["version"]:
            raise HTTPException(409,"This revision is no longer current.")
        selected=payload.get("selected")
        if not isinstance(selected,list) or not selected or any(not isinstance(x,str) or x not in saved["changes"] for x in selected):
            raise HTTPException(422,"Select the proposed changes you want.")
        plan=deepcopy(row["response"])
        for name in selected: plan.update(saved["changes"][name])
        updated={**row,"response":checked(uid,row,plan),"version":row["version"]+1}
        save_draft_revision(storage,uid,draft_id,row["version"],updated)
        return response(draft_id,updated)

    @router.post("/api/achievement/goals/draft/{draft_id}/daily-preview")
    def edit_daily_preview(draft_id: str, payload: dict, request: Request):
        uid=member(request)
        protect(request)
        row=editable(uid,draft_id,payload.get("version"))
        plan=deepcopy(row["response"])
        # No client authority over goal identity, measurements or research.
        edits=payload.get("milestones")
        if not isinstance(edits,list) or len(edits)!=len(plan["milestones"]):
            raise HTTPException(422,"Review the current milestone actions.")
        for m,edit in zip(plan["milestones"],edits):
            if not isinstance(edit,dict) or edit.get("id")!=m["id"] or not isinstance(edit.get("actions"),list):
                raise HTTPException(422,"Milestone changed. Reopen the latest draft.")
            previous={a["id"]:a for a in m["actions"]}
            revised=[]
            for a in edit["actions"]:
                if not isinstance(a,dict): raise HTTPException(422,"Invalid action.")
                old=previous.get(a.get("id"))
                revised.append({**(old or {"id":uuid.uuid4().hex,"depends_on":[],"variants":[]}),"title":a.get("title"),"estimated_minutes":a.get("estimated_minutes"),"scheduled_date":a.get("scheduled_date",(old or {}).get("scheduled_date"))})
            m["actions"]=revised
        plan["new_routines"]=payload.get("new_routines")
        updated={**row,"response":checked(uid,row,plan),"version":row["version"]+1}
        save_draft_revision(storage,uid,draft_id,row["version"],updated)
        return response(draft_id,updated)

    @router.post("/api/achievement/goals/draft/{draft_id}/discussion")
    def discussion(draft_id: str, payload: DraftRevision, request: Request):
        uid=member(request)
        protect(request)
        row=editable(uid,draft_id,payload.version)
        from .achievement_strategy import ask_json
        from .achievement_mutations import validate_text
        answer=ask_json('Discuss the member-owned draft and answer their question. Do not mutate any plan or invent external facts. Return JSON {"answer":"..."} only.', {"question":payload.revision,"plan":row["response"],"research":row.get("research_library",[])})
        return {"answer":validate_text(answer.get("answer"),"discussion response",12000)}

    @router.post("/api/achievement/goals/draft/{draft_id}/research-library")
    def draft_research_library(draft_id: str, payload: DraftRevision, request: Request):
        uid=member(request)
        protect(request)
        row=editable(uid,draft_id,payload.version)
        try:
            raw=gemini_provider('Return JSON {"topics":["lowercase generic public research topic"]}. Extract up to two public subject queries. Omit names of individuals, private businesses, personal facts, addresses and identifiers. Return only JSON.',json.dumps({"request":payload.revision,"goal":row["goal"]},ensure_ascii=False))
            topics=json.loads(raw).get("topics",[])
            if not isinstance(topics,list): raise ValueError("topics")
            report=automatic_research(topics,question=payload.revision)
        except (ValueError,TypeError,RuntimeError,PlanningUnavailable) as exc:
            raise HTTPException(503,"Research unavailable. Your plan is unchanged.") from exc
        record={"id":uuid.uuid4().hex,"request":payload.revision,"report":report,"date":date.today().isoformat()}
        updated={**row,"research_library":[*row.get("research_library",[]),record],"version":row["version"]+1}
        save_draft_revision(storage,uid,draft_id,row["version"],updated)
        return response(draft_id,updated)

    @router.post("/api/achievement/goals/draft/{draft_id}/approve")
    def approve(draft_id: str, payload: DraftApproval, request: Request):
        uid = member(request)
        protect(request)
        return approve_draft(storage, uid, draft_id, payload.version,
                             payload.existing_routine_ids, payload.new_routine_indices)
