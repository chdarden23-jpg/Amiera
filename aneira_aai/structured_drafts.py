"""Authenticated, member-scoped draft planning over the existing Gemini transport.

Does not approve or mutate goals or routines. Drafts are distinct from active goals.
No second API key, model configuration, or transport is introduced.
"""
from __future__ import annotations

import uuid
from datetime import date
from typing import Any

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field, ConfigDict

from .structured_planning import generate, InvalidPlan, PlanningUnavailable
from .approval import approve_draft, save_draft_revision
from .goal_research import automatic_research

KIND = "dashboard_goal_achievement_draft"


def gemini_provider(system: str, member_data: str) -> str:
    # Identical underlying call used by aneira_reality_check_engine._generate.
    # Keep prompts, storage, and member context independent of other tools.
    from interactive_journal_engine import _generate_journal_payload
    data = _generate_journal_payload({
        "systemInstruction": {"parts": [{"text": system}]},
        "contents": [{"role": "user", "parts": [{"text": member_data}]}],
        "generationConfig": {"temperature": 0.25, "responseMimeType": "application/json"},
    }, timeout=25, retry=False)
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
            return generate(gemini_provider, goal=row["goal"], answers=row["answers"],
                            routines=routines, checkin=checkin,
                            checkin_authorized=row["checkin_opt_in"], today=date.today(),
                            prior=row.get("response"), revision=revision if revision is not None else row.get("member_revision"),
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
                "approved_goal_id":row.get("approved_goal_id")}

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
        storage.save(uid, KIND, draft_id, row)
        return response(draft_id, row)

    @router.get("/api/achievement/goals/draft/{draft_id}")
    def get_draft(draft_id: str, request: Request):
        return response(draft_id, read(member(request), draft_id))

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
        updated = {**row, "answers": answers, "version": row["version"] + 1}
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
        save_draft_revision(storage, uid, draft_id, payload.version, updated)
        return response(draft_id, updated)

    @router.post("/api/achievement/goals/draft/{draft_id}/approve")
    def approve(draft_id: str, payload: DraftApproval, request: Request):
        uid = member(request)
        protect(request)
        return approve_draft(storage, uid, draft_id, payload.version,
                             payload.existing_routine_ids, payload.new_routine_indices)
