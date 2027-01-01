import copy
import uuid
from datetime import date, datetime, timezone
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from achievement_center.models.database import (
    Goal, IntakeDraft, IntakeQA, StrategyProposal,
    ApprovedPlanVersion, Milestone, GoalAction, Routine, RoutineStep,
    CalendarEvent, CompletionEvent, Measurement,
    ResearchRecord, GoalNote, RevisionHistory, DocumentExport,
)
from achievement_center.adapters.auth import resolve_member_id
from achievement_center.adapters.research import execute_research, ResearchProviderNotConfiguredError
from achievement_center.adapters.pdf_export import build_pdf
from achievement_center.intelligence.engine import (
    next_adaptive_question,
    generate_strategy_payload,
    review_and_repair_plan,
    compute_goal_progress, routine_matches_date,
    extract_context,
    build_research_prompt,
    IntelligenceProviderNotConfiguredError,
)

from achievement_center.integration import get_db, with_db, local_today
from achievement_center.adapters.intelligence_provider import get_intelligence_provider
from sqlalchemy import text
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

router = APIRouter()

def _uid(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex}"

def _entity_uuid() -> str:
    return str(uuid.uuid4())

# ---------- Pydantic Schemas ----------
class StartDraftRequest(BaseModel):
    timezone: str = "America/New_York"

class SubmitAnswerRequest(BaseModel):
    category_key: str
    question_text: str
    answer_text: str = ""
    skipped: bool = False
    sequence_num: Optional[int] = None

class GenerateStrategyRequest(BaseModel):
    approved_start_date: Optional[str] = None
    idempotency_key: Optional[str] = None
    baseline_value: Optional[float] = None
    target_value: Optional[float] = None

class ReviseProposalRequest(BaseModel):
    revision_action: str
    notes: str = ""
    payload_override: Optional[Dict[str, Any]] = None

class ApproveStrategyRequest(BaseModel):
    proposal_id: str
    approved_start_date: Optional[str] = None
    idempotency_key: Optional[str] = None

class CompletionRequest(BaseModel):
    item_type: str
    item_id: str
    completed: bool = True

class ResearchRequest(BaseModel):
    query_text: Optional[str] = None
    milestone_id: Optional[str] = None

class NoteRequest(BaseModel):
    note_type: str = "observation"
    content: str

class GoalStatusRequest(BaseModel):
    status: str  # active, paused, archived, completed, deleted

class CreateRoutineRequest(BaseModel):
    name: str
    recurrence_rule: str = "DAILY"
    start_date: Optional[str] = None
    steps: List[str] = Field(default_factory=list)

class UpdateRoutineRequest(BaseModel):
    name: Optional[str] = None
    recurrence_rule: Optional[str] = None
    is_active: Optional[bool] = None
    steps: Optional[List[str]] = None

class ToggleCompletionRequest(BaseModel):
    item_type: str  # routine_step | dated_action | milestone
    item_id: str
    local_date: str
    completed: bool = True
    routine_id: Optional[str] = None
    goal_id: Optional[str] = None

class MeasurementRequest(BaseModel):
    metric_name: str
    baseline_value: Optional[float] = None
    current_value: Optional[float] = None
    target_value: Optional[float] = None
    unit: str = ""
    observation_method: str = ""

class MilestoneCreateRequest(BaseModel):
    title: str
    description: str = ""
    due_date: Optional[str] = None
    completion_criteria: str


def _research_records(db, member_id, goal_id):
    return [{"query_text": x.query_text, "synthesis": x.synthesis, "implications": x.implications,
             "limitations": x.limitations, "sources": x.sources_json, "is_fixture": x.is_fixture}
            for x in db.query(ResearchRecord).filter(ResearchRecord.goal_id == goal_id,
                     ResearchRecord.member_id == member_id).all()]


def _current_proposal(db, member_id, goal_id):
    p = db.query(StrategyProposal).filter(StrategyProposal.goal_id == goal_id,
                StrategyProposal.member_id == member_id, StrategyProposal.status.in_(["proposed", "approved"])).order_by(
                    StrategyProposal.version_number.desc()).first()
    payload = copy.deepcopy(p.payload_json) if p else None
    if payload is not None:
        payload["research_references"] = _research_records(db, member_id, goal_id)
    return {"proposal_id": p.id, "status": p.status, "payload": payload,
            "review": p.review_report_json, "version_number": p.version_number} if p else None


def _review(payload):
    """Validate the provider's contract before invoking the archive's independent plan review."""
    defects = []
    for name in ("goal_title", "exact_objective", "starting_position", "completed_work", "success_criteria",
                 "recommended_strategy", "rationale", "resources_and_requirements"):
        if not isinstance(payload.get(name), str) or not payload[name].strip():
            defects.append("Missing or invalid " + name)
    for name in ("milestones", "actions", "routines", "measurements", "proposed_calendar",
                 "obstacles_and_contingencies"):
        if not isinstance(payload.get(name), list) or any(not isinstance(x, dict) for x in payload.get(name, [])):
            defects.append("Invalid " + name)
    if defects:
        return {"passed": False, "defects": defects, "repairs_applied": []}
    for field, items in (("milestone", payload["milestones"]), ("action", payload["actions"]), ("routine", payload["routines"])):
        ids = [x.get("id") for x in items]
        if any(not isinstance(x, str) or not x for x in ids) or len(set(ids)) != len(ids):
            defects.append("Missing or duplicate " + field + " IDs")
    if not payload["milestones"] or not payload["actions"]:
        defects.append("Plan requires milestones and concrete actions.")
    mids = {m.get("id") for m in payload["milestones"] if isinstance(m.get("id"), str)}
    for item, dep_key in [(x,"prerequisites") for x in payload["milestones"]] + [(x,"dependency_ids") for x in payload["actions"]]:
        if not isinstance(item.get(dep_key, []), list) or any(not isinstance(d, str) for d in item.get(dep_key, [])):
            defects.append("Invalid dependency list.")
    for item in payload["actions"]:
        if item.get("milestone_id") and (not isinstance(item["milestone_id"], str) or item["milestone_id"] not in mids):
            defects.append("Action references unknown milestone.")
    for items, keys in ((payload["milestones"], ("title", "completion_criteria")), (payload["actions"], ("title", "deliverable")),
                        (payload["routines"], ("name", "recurrence_rule")), (payload["measurements"], ("metric_name",))):
        for item in items:
            for key in keys:
                if not isinstance(item.get(key), str) or not item[key].strip():
                    defects.append("Missing or invalid " + key)
    for x in payload["routines"]:
        recurrence = x.get("recurrence_rule")
        if isinstance(recurrence, str):
            rule = recurrence.upper().strip()
            days = [d.strip() for d in rule.split(",") if d.strip()]
            if rule not in ("DAILY", "WEEKDAYS", "WEEKENDS") and (not days or any(d not in ("MON","TUE","WED","THU","FRI","SAT","SUN") for d in days)):
                defects.append("Unsupported recurrence format; use the original weekday schedule.")
        if not isinstance(x.get("steps"), list) or any(not isinstance(y, dict) or not isinstance(y.get("title"), str) for y in x.get("steps", [])):
            defects.append("Invalid supporting routine steps.")
    for item, key in [(payload, "target_date")] + [(m, "due_date") for m in payload["milestones"]] + [(a, "scheduled_date") for a in payload["actions"]] + [(r, "start_date") for r in payload["routines"]]:
        if item.get(key) is not None:
            try:
                if date.fromisoformat(item[key]).isoformat() != item[key]:
                    raise ValueError()
            except (ValueError, TypeError):
                defects.append("Invalid calendar date: " + key)
    if defects:
        return {"passed": False, "defects": defects, "repairs_applied": []}
    try:
        return review_and_repair_plan(payload)
    except (TypeError, ValueError, KeyError):
        return {"passed": False, "defects": ["Invalid plan relationships."], "repairs_applied": []}


# ---------- Entry State ----------
@router.get("/api/achievement/entry-state")
@with_db
def get_entry_state(member_id: str = Depends(resolve_member_id), db: Session = Depends(get_db)):
    goals = db.query(Goal).filter(Goal.member_id == member_id, Goal.status != "deleted").order_by(Goal.updated_at.desc()).all()
    drafts = db.query(IntakeDraft).filter(IntakeDraft.member_id == member_id, IntakeDraft.status.in_(["in_progress", "ready"])).order_by(IntakeDraft.updated_at.desc()).all()
    return {
        "has_saved_goals": len(goals) > 0,
        "has_unfinished_drafts": len(drafts) > 0,
        "goals": [
            {
                "id": g.id, "title": g.title, "objective_text": g.objective_text,
                "status": g.status, "target_date": g.target_date,
                "active_version_id": g.active_version_id,
            } for g in goals
        ],
        "drafts": [
            {
                "id": d.id, "status": d.status, "current_step_index": d.current_step_index,
                "updated_at": d.updated_at.isoformat() if d.updated_at else None,
            } for d in drafts
        ],
    }

# ---------- Guided Intake ----------
@router.post("/api/achievement/drafts")
@with_db
def start_draft(req: StartDraftRequest, member_id: str = Depends(resolve_member_id), db: Session = Depends(get_db)):
    try:
        ZoneInfo(req.timezone)
    except (ZoneInfoNotFoundError, ValueError):
        raise HTTPException(422, "Invalid member timezone.")
    q = next_adaptive_question([])
    draft = IntakeDraft(id=_uid("drf"), member_id=member_id, status="in_progress", current_step_index=0,
                        timezone=req.timezone, current_question_json=q)
    db.add(draft)
    db.commit()
    return {"draft_id": draft.id, "status": draft.status, "next_question": q, "qa_history": []}

@router.get("/api/achievement/drafts/{draft_id}")
@with_db
def get_draft(draft_id: str, member_id: str = Depends(resolve_member_id), db: Session = Depends(get_db)):
    draft = db.query(IntakeDraft).filter(IntakeDraft.id == draft_id, IntakeDraft.member_id == member_id).first()
    if not draft:
        raise HTTPException(status_code=404, detail="Draft not found.")
    qas = db.query(IntakeQA).filter(IntakeQA.draft_id == draft_id, IntakeQA.member_id == member_id).order_by(IntakeQA.sequence_num.asc()).all()
    qa_list = [
        {
            "id": x.id, "sequence_num": x.sequence_num, "category_key": x.category_key,
            "question_text": x.question_text, "answer_text": x.answer_text or "", "skipped": x.skipped, "is_required": x.is_required,
        } for x in qas
    ]
    next_q = draft.current_question_json or next_adaptive_question(qa_list)
    return {"draft_id": draft.id, "status": draft.status, "qa_history": qa_list, "next_question": next_q}

@router.post("/api/achievement/drafts/{draft_id}/answer")
@with_db
def submit_answer(draft_id: str, req: SubmitAnswerRequest, member_id: str = Depends(resolve_member_id), db: Session = Depends(get_db)):
    draft = db.query(IntakeDraft).filter(IntakeDraft.id == draft_id, IntakeDraft.member_id == member_id).first()
    if not draft or draft.status not in ("in_progress", "ready"):
        raise HTTPException(404, "Draft not found.")
    rows = db.query(IntakeQA).filter(IntakeQA.draft_id == draft_id, IntakeQA.member_id == member_id).order_by(IntakeQA.sequence_num).all()
    qa_list = [{"id": x.id, "sequence_num": x.sequence_num, "category_key": x.category_key,
                "question_text": x.question_text, "answer_text": x.answer_text or "", "skipped": x.skipped, "is_required": x.is_required}
               for x in rows]
    current = draft.current_question_json or next_adaptive_question(qa_list)
    existing = next((q for q in qa_list if q["category_key"] == req.category_key), None)
    if existing is None:
        final_note = current.get("ready_to_generate") and req.category_key == "final_note" and req.question_text == "Final note"
        if not final_note and (current.get("category_key") != req.category_key or current.get("question_text") != req.question_text):
            raise HTTPException(409, "This question has changed. Resume your draft.")
        if current.get("is_required") and (req.skipped or not req.answer_text.strip()):
            raise HTTPException(422, "Please answer the required question.")
        qa_list.append({"id": _uid("qa"), "sequence_num": len(qa_list)+1, "category_key": req.category_key,
                        "question_text": req.question_text, "answer_text": req.answer_text, "skipped": req.skipped, "is_required": bool(current.get("is_required")) and not final_note})
    else:
        if req.question_text != existing["question_text"]:
            raise HTTPException(409, "This question has changed. Resume your draft.")
        if (existing.get("is_required") or req.category_key == "outcome") and (req.skipped or not req.answer_text.strip()):
            raise HTTPException(422, "An objective is required.")
        existing.update(answer_text=req.answer_text, skipped=req.skipped)
    observed = draft.updated_at
    db.commit()
    next_q = current if req.category_key == "final_note" and current.get("ready_to_generate") else next_adaptive_question(qa_list)
    draft = db.query(IntakeDraft).filter(IntakeDraft.id == draft_id, IntakeDraft.member_id == member_id).with_for_update().first()
    db.refresh(draft)
    if draft.updated_at != observed:
        raise HTTPException(409, "Draft changed. Resume your draft and retry.")
    updated = next(q for q in qa_list if q["category_key"] == req.category_key)
    row = db.query(IntakeQA).filter(IntakeQA.draft_id == draft_id, IntakeQA.member_id == member_id,
                                   IntakeQA.category_key == req.category_key).first()
    if row is None:
        db.add(IntakeQA(draft_id=draft_id, member_id=member_id, **updated))
    else:
        row.answer_text, row.skipped = updated["answer_text"], updated["skipped"]
    draft.extracted_facts_json = next_q.get("extracted_facts", {})
    draft.current_question_json = next_q
    draft.current_step_index = len(qa_list)
    draft.status = "ready" if next_q.get("ready_to_generate") else "in_progress"
    db.commit()
    return {"draft_id": draft.id, "status": draft.status, "qa_history": qa_list, "next_question": next_q}

# ---------- Strategy Generation (Real Execution, Atomic Draft) ----------
@router.post("/api/achievement/drafts/{draft_id}/generate")
@with_db
def generate_strategy(draft_id: str, req: GenerateStrategyRequest, member_id: str = Depends(resolve_member_id), db: Session = Depends(get_db)):
    draft = db.query(IntakeDraft).filter(IntakeDraft.id == draft_id, IntakeDraft.member_id == member_id).first()
    if not draft:
        raise HTTPException(status_code=404, detail="Draft not found.")

    if req.idempotency_key:
        dup = db.query(StrategyProposal).filter(
            StrategyProposal.idempotency_key == req.idempotency_key,
            StrategyProposal.member_id == member_id,
        ).first()
        if dup:
            if dup.draft_id != draft_id:
                raise HTTPException(409, "Request key belongs to another draft.")
            return {"goal_id": dup.goal_id, "proposal_id": dup.id, "version_number": dup.version_number, "payload": dup.payload_json, "review": dup.review_report_json}

    qas = db.query(IntakeQA).filter(IntakeQA.draft_id == draft_id, IntakeQA.member_id == member_id).order_by(IntakeQA.sequence_num.asc()).all()
    if not qas or draft.status != "ready":
        raise HTTPException(400, "Complete intake before generating a strategy.")

    qa_list = [
        {
            "sequence_num": x.sequence_num, "category_key": x.category_key,
            "question_text": x.question_text, "answer_text": x.answer_text or "", "skipped": x.skipped, "is_required": x.is_required,
        } for x in qas
    ]
    if any(x is not None and not __import__("math").isfinite(x) for x in (req.baseline_value, req.target_value)):
        raise HTTPException(422, "Baseline and target must be finite numbers.")
    if req.approved_start_date:
        try:
            start_dt = date.fromisoformat(req.approved_start_date)
            if start_dt.isoformat() != req.approved_start_date:
                raise ValueError()
        except ValueError:
            raise HTTPException(status_code=400, detail="approved_start_date must be YYYY-MM-DD")
    else:
        start_dt = local_today(draft.timezone)
    timezone_name = draft.timezone
    draft_version = draft.updated_at
    research_records = _research_records(db, member_id, draft.goal_id) if draft.goal_id else []
    def numeric(category, explicit):
        if explicit is not None:
            return explicit
        val = next((q["answer_text"] for q in qa_list if q["category_key"] == category and not q["skipped"]), "")
        found = __import__("re").fullmatch(r"\s*\$?(-?\d[\d,]*(?:\.\d+)?)\s*", val)
        return float(found.group(1).replace(",", "")) if found else None
    db.commit()
    try:
        payload = generate_strategy_payload(qa_list, approved_start_date=start_dt, research_records=research_records,
            baseline_value=numeric("baseline_value", req.baseline_value), target_value=numeric("target_value", req.target_value))
    except IntelligenceProviderNotConfiguredError as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    review = _review(payload)
    if not review["passed"]:
        raise HTTPException(status_code=422, detail={"message": "Plan review failed.", "defects": review["defects"]})

    db.execute(text("SELECT pg_advisory_xact_lock(hashtextextended(:key, 0))"), {"key":"ac-generate:"+member_id})
    draft = db.query(IntakeDraft).filter(IntakeDraft.id == draft_id, IntakeDraft.member_id == member_id).with_for_update().first()
    db.refresh(draft)
    if req.idempotency_key:
        duplicate = db.query(StrategyProposal).filter(StrategyProposal.member_id == member_id,
                    StrategyProposal.idempotency_key == req.idempotency_key).first()
        if duplicate:
            if duplicate.draft_id != draft_id:
                raise HTTPException(409, "Request key belongs to another draft.")
            return {"goal_id": duplicate.goal_id, "proposal_id": duplicate.id, "version_number": duplicate.version_number,
                    "payload": duplicate.payload_json, "review": duplicate.review_report_json}
    if draft.updated_at != draft_version:
        raise HTTPException(409, "Draft changed. Resume and retry.")
    # Reuse or create draft goal (NO calendar or active records written yet)
    goal = None
    if draft.goal_id:
        goal = db.query(Goal).filter(Goal.id == draft.goal_id, Goal.member_id == member_id).first()
    if goal is None:
        goal = Goal(
            id=_uid("goal"),
            member_id=member_id,
            title=payload["goal_title"],
            objective_text=payload["exact_objective"],
            status="draft",
            timezone=timezone_name,
            target_date=payload.get("target_date"),
            success_criteria=payload.get("success_criteria"),
        )
        db.add(goal)
        db.flush()
        draft.goal_id = goal.id

    existing_versions = db.query(StrategyProposal).filter(StrategyProposal.goal_id == goal.id, StrategyProposal.member_id == member_id).count()
    proposal = StrategyProposal(
        id=_uid("prop"),
        goal_id=goal.id,
        member_id=member_id,
        version_number=existing_versions + 1,
        status="proposed",
        payload_json=payload,
        review_report_json=review,
        draft_id=draft_id,
        idempotency_key=req.idempotency_key,
    )
    db.add(proposal)
    draft.status = "generated"
    db.commit()
    return {
        "goal_id": goal.id,
        "proposal_id": proposal.id,
        "version_number": proposal.version_number,
        "payload": payload,
        "review": review,
    }

# ---------- Collaborative Proposal Revision ----------
@router.post("/api/achievement/goals/{goal_id}/proposals/{proposal_id}/revise")
@with_db
def revise_proposal(goal_id: str, proposal_id: str, req: ReviseProposalRequest, member_id: str = Depends(resolve_member_id), db: Session = Depends(get_db)):
    prop = db.query(StrategyProposal).filter(
        StrategyProposal.id == proposal_id, StrategyProposal.goal_id == goal_id, StrategyProposal.member_id == member_id
    ).first()
    if not prop:
        raise HTTPException(status_code=404, detail="Proposal not found.")

    if req.revision_action not in ("add_milestone", "break_down", "adjust_timeline", "explore_strategy", "curate_routines"):
        raise HTTPException(422, "Unsupported revision action.")
    if prop.status not in ("proposed", "approved"):
        raise HTTPException(409, "This proposal is no longer current.")
    if req.payload_override is not None:
        raise HTTPException(422, "Submit revision instructions rather than replacing the plan.")
    new_payload = copy.deepcopy(prop.payload_json)
    previous_status = prop.status
    goal = db.query(Goal).filter(Goal.id == goal_id, Goal.member_id == member_id, Goal.status != "deleted").first()
    if not goal:
        raise HTTPException(404, "Goal not found.")
    if not req.notes.strip():
        raise HTTPException(422, "Describe the requested revision.")
    if req.revision_action == "add_milestone" and not req.payload_override:
        ms = list(new_payload.get("milestones", []))
        new_id = f"m_{uuid.uuid4().hex[:8]}"
        ms.append({
            "id": new_id,
            "order_index": len(ms),
            "title": req.notes or "Additional Verification Milestone",
            "description": f"Added during collaborative review: {req.notes}",
            "due_date": None,
            "prerequisites": [ms[-1]["id"]] if ms else [],
            "completion_criteria": req.notes or "Verified observable completion.",
        })
        new_payload["milestones"] = ms

    else:
        snapshot = get_goal_workspace.__wrapped__(goal_id, member_id, db)
        records = _research_records(db, member_id, goal_id)
        db.commit()
        provider = get_intelligence_provider()
        if provider is None:
            raise IntelligenceProviderNotConfiguredError("Live revision provider is unavailable.")
        new_payload = provider.reassess_strategy(new_payload, snapshot, req.revision_action + ": " + req.notes, records)
        from achievement_center.intelligence.engine import compute_quantitative_plan
        old_quant = prop.payload_json.get("quantitative_analysis", {})
        try:
            target = date.fromisoformat(new_payload["target_date"]) if new_payload.get("target_date") else None
        except (ValueError, TypeError):
            raise HTTPException(422, "Invalid revised target date.") from None
        new_payload["quantitative_analysis"] = compute_quantitative_plan(local_today(goal.timezone), target,
            len(new_payload.get("milestones", [])), old_quant.get("baseline_value"), old_quant.get("target_value"))
    review = _review(new_payload)
    if not review["passed"]:
        raise HTTPException(422, {"message": "Plan review failed.", "defects": review["defects"]})
    db.query(Goal).filter(Goal.id == goal_id, Goal.member_id == member_id, Goal.status != "deleted").with_for_update().first()
    prop = db.query(StrategyProposal).filter(StrategyProposal.id == proposal_id, StrategyProposal.member_id == member_id,
                                            StrategyProposal.goal_id == goal_id).with_for_update().first()
    db.refresh(prop)
    latest = _current_proposal(db, member_id, goal_id)
    if prop.status != previous_status or not latest or latest["proposal_id"] != proposal_id:
        raise HTTPException(409, "Proposal changed. Reload and retry.")
    if prop.status == "proposed":
        prop.status = "superseded"
    count = db.query(StrategyProposal).filter(StrategyProposal.goal_id == goal_id, StrategyProposal.member_id == member_id).count()
    new_prop = StrategyProposal(
        id=_uid("prop"),
        goal_id=goal_id,
        member_id=member_id,
        version_number=count + 1,
        status="proposed",
        payload_json=new_payload,
        review_report_json=review,
        draft_id=prop.draft_id,
    )
    db.add(new_prop)
    db.add(RevisionHistory(
        id=_uid("rev"), goal_id=goal_id, member_id=member_id,
        revision_type=req.revision_action, summary=req.notes or f"Collaborative revision: {req.revision_action}",
        diff_json={"previous_proposal_id": proposal_id, "new_proposal_id": new_prop.id},
    ))
    db.commit()
    return {"proposal_id": new_prop.id, "version_number": new_prop.version_number, "payload": new_payload, "review": review}

# ---------- Transactional Approval -> Transmit to Active Calendar & Daily Check-Off ----------
@router.post("/api/achievement/goals/{goal_id}/approve")
@with_db
def approve_strategy(goal_id: str, req: ApproveStrategyRequest, member_id: str = Depends(resolve_member_id), db: Session = Depends(get_db)):
    goal = db.query(Goal).filter(Goal.id == goal_id, Goal.member_id == member_id, Goal.status != "deleted").with_for_update().first()
    if not goal:
        raise HTTPException(status_code=404, detail="Goal not found.")
    prop = db.query(StrategyProposal).filter(
        StrategyProposal.id == req.proposal_id, StrategyProposal.goal_id == goal_id, StrategyProposal.member_id == member_id
    ).first()
    if not prop:
        raise HTTPException(status_code=404, detail="Proposal not found.")

    # Idempotency guard: if already approved for this exact proposal, return existing
    existing_ver = db.query(ApprovedPlanVersion).filter(
        ApprovedPlanVersion.proposal_id == prop.id, ApprovedPlanVersion.member_id == member_id
    ).first()
    if existing_ver:
        return {"goal_id": goal.id, "approved_version_id": existing_ver.id, "status": "already_approved"}

    if req.approved_start_date:
        try:
            if date.fromisoformat(req.approved_start_date).isoformat() != req.approved_start_date:
                raise ValueError()
        except ValueError:
            raise HTTPException(status_code=400, detail="approved_start_date must be YYYY-MM-DD")
    latest = _current_proposal(db, member_id, goal_id)
    if not latest or latest["proposal_id"] != prop.id or prop.status != "proposed" or not prop.review_report_json.get("passed"):
        raise HTTPException(409, "Only a current reviewed proposal can be approved.")
    start_date_str = req.approved_start_date or local_today(goal.timezone).isoformat()
    payload = copy.deepcopy(prop.payload_json)
    if not _review(payload)["passed"]:
        raise HTTPException(422, "Plan review failed.")
    # Retain all completed records and retire superseded incomplete work; never update another goal.
    for m in db.query(Milestone).filter(Milestone.member_id == member_id, Milestone.goal_id == goal_id, Milestone.status != "completed").all():
        m.status = "superseded"
    for a in db.query(GoalAction).filter(GoalAction.member_id == member_id, GoalAction.goal_id == goal_id, GoalAction.status != "completed").all():
        a.status = "cancelled"
    for r in db.query(Routine).filter(Routine.member_id == member_id, Routine.goal_id == goal_id).all():
        r.is_active = False
    for event in db.query(CalendarEvent).filter(CalendarEvent.member_id == member_id, CalendarEvent.goal_id == goal_id, CalendarEvent.status == "scheduled").all():
        event.status = "cancelled"
    done_m = {m.title: m.id for m in db.query(Milestone).filter(Milestone.member_id == member_id, Milestone.goal_id == goal_id, Milestone.status == "completed").all()}
    done_a = {a.title: a.id for a in db.query(GoalAction).filter(GoalAction.member_id == member_id, GoalAction.goal_id == goal_id, GoalAction.status == "completed").all()}
    mid = {m["id"]: done_m.get(m["title"], _entity_uuid()) for m in payload.get("milestones", [])}
    aid = {a["id"]: done_a.get(a["title"], _entity_uuid()) for a in payload.get("actions", [])}
    for m in payload.get("milestones", []):
        m["id"] = mid[m["id"]]
        m["prerequisites"] = [mid[x] for x in m.get("prerequisites", [])]
    for a in payload.get("actions", []):
        a["id"] = aid[a["id"]]
        a["milestone_id"] = mid[a["milestone_id"]] if a.get("milestone_id") else None
        a["dependency_ids"] = [aid[x] for x in a.get("dependency_ids", [])]
    for r in payload.get("routines", []):
        r["id"] = _entity_uuid()

    ver = ApprovedPlanVersion(
        id=_uid("ver"),
        goal_id=goal.id,
        member_id=member_id,
        proposal_id=prop.id,
        version_number=prop.version_number,
        approved_start_date=start_date_str,
        snapshot_json=payload,
    )
    db.add(ver)
    db.flush()

    prop.status = "approved"
    goal.status = "active"
    goal.active_version_id = ver.id
    goal.title = payload.get("goal_title", goal.title)
    goal.target_date = payload.get("target_date")
    goal.success_criteria = payload.get("success_criteria")

    # Transmit Milestones (idempotent, preserves completed milestones on revisions)
    for m in payload.get("milestones", []):
        existing_m = db.query(Milestone).filter(Milestone.id == m["id"], Milestone.member_id == member_id).first()
        if existing_m:
            if existing_m.status == "completed":
                continue
            if existing_m.status != "completed":
                existing_m.title = m["title"]
                existing_m.due_date = m.get("due_date")
                existing_m.completion_criteria = m.get("completion_criteria", existing_m.completion_criteria)
                existing_m.plan_version_id = ver.id
        else:
            db.add(Milestone(
                id=m["id"], goal_id=goal.id, member_id=member_id, plan_version_id=ver.id,
                title=m["title"], description=m.get("description", ""), due_date=m.get("due_date"),
                prerequisites_json=m.get("prerequisites", []),
                completion_criteria=m.get("completion_criteria", ""),
                order_index=m.get("order_index", 0),
            ))
        if m.get("due_date"):
            okey = f"ms:{goal.id}:{m['id']}"
            ev = db.query(CalendarEvent).filter(CalendarEvent.origin_key == okey, CalendarEvent.member_id == member_id).first()
            if not ev:
                db.add(CalendarEvent(
                    id=_uid("evt"), member_id=member_id, goal_id=goal.id, milestone_id=m["id"],
                    event_type="milestone", title=f"Milestone: {m['title']}", event_date=m["due_date"],
                    timezone=goal.timezone, origin_key=okey,
                ))
            else:
                ev.event_date = m["due_date"]
                ev.title = f"Milestone: {m['title']}"

    db.flush()

    # Transmit Dated Goal Actions
    for a in payload.get("actions", []):
        okey = f"act:{goal.id}:{a['id']}"
        existing_a = db.query(GoalAction).filter(GoalAction.origin_key == okey, GoalAction.member_id == member_id).first()
        if existing_a:
            if existing_a.status == "completed":
                continue
            if existing_a.status != "completed":
                existing_a.title = a["title"]
                existing_a.scheduled_date = a.get("scheduled_date")
                existing_a.plan_version_id = ver.id
        else:
            db.add(GoalAction(
                id=a["id"], goal_id=goal.id, milestone_id=a.get("milestone_id"), member_id=member_id,
                plan_version_id=ver.id, title=a["title"], deliverable=a.get("deliverable", ""),
                scheduled_date=a.get("scheduled_date"), dependency_ids_json=a.get("dependency_ids", []),
                estimated_minutes=a.get("estimated_minutes"), origin_key=okey,
            ))
        if a.get("scheduled_date"):
            ev_key = f"ev_act:{goal.id}:{a['id']}"
            ev = db.query(CalendarEvent).filter(CalendarEvent.origin_key == ev_key, CalendarEvent.member_id == member_id).first()
            if not ev:
                db.add(CalendarEvent(
                    id=_uid("evt"), member_id=member_id, goal_id=goal.id, milestone_id=a.get("milestone_id"),
                    action_id=a["id"], event_type="dated_action", title=a["title"], event_date=a["scheduled_date"],
                    timezone=goal.timezone, origin_key=ev_key,
                ))
            else:
                ev.event_date = a["scheduled_date"]
                ev.title = a["title"]

    db.flush()

    # Transmit Supporting Recurring Routines
    for r in payload.get("routines", []):
        okey = f"rt:{goal.id}:{r['id']}"
        existing_r = db.query(Routine).filter(Routine.origin_key == okey, Routine.member_id == member_id).first()
        if not existing_r:
            rt = Routine(
                id=r["id"], member_id=member_id, goal_id=goal.id, plan_version_id=ver.id,
                name=r["name"], recurrence_rule=r.get("recurrence_rule", "DAILY"),
                start_date=r.get("start_date") or start_date_str,
                is_standalone=False, is_active=True, origin_key=okey,
            )
            db.add(rt)
            db.flush()
            for idx, st in enumerate(r.get("steps", [])):
                db.add(RoutineStep(
                    id=_uid("stp"), routine_id=rt.id, member_id=member_id,
                    order_index=st.get("order_index", idx), title=st["title"], is_active=True,
                ))

    for measurement in payload.get("measurements", []):
        existing = db.query(Measurement).filter(Measurement.member_id == member_id, Measurement.goal_id == goal_id,
                    Measurement.metric_name == measurement["metric_name"]).first()
        if existing is None:
            db.add(Measurement(id=_uid("meas"), goal_id=goal_id, member_id=member_id, metric_name=measurement["metric_name"],
                baseline_value=measurement.get("baseline_value"), target_value=measurement.get("target_value"),
                unit=measurement.get("unit", ""), observation_method=measurement.get("observation_method", "")))
    db.add(RevisionHistory(
        id=_uid("rev"), goal_id=goal.id, member_id=member_id,
        revision_type="strategy_approved", summary=f"Approved plan version {ver.version_number}",
        diff_json={"approved_version_id": ver.id, "proposal_id": prop.id},
    ))
    db.commit()
    return {"goal_id": goal.id, "approved_version_id": ver.id, "status": "approved"}

# ---------- Living Goal Workspace ----------
@router.get("/api/achievement/goals/{goal_id}")
@with_db
def get_goal_workspace(goal_id: str, member_id: str = Depends(resolve_member_id), db: Session = Depends(get_db)):
    goal = db.query(Goal).filter(Goal.id == goal_id, Goal.member_id == member_id, Goal.status != "deleted").first()
    if not goal:
        raise HTTPException(status_code=404, detail="Goal not found.")

    milestones = db.query(Milestone).filter(Milestone.goal_id == goal.id, Milestone.member_id == member_id, Milestone.status != "superseded").order_by(Milestone.order_index.asc()).all()
    actions = db.query(GoalAction).filter(GoalAction.goal_id == goal.id, GoalAction.member_id == member_id, GoalAction.status != "cancelled").order_by(GoalAction.scheduled_date.asc().nullslast(), GoalAction.id).all()
    routines = db.query(Routine).filter(Routine.goal_id == goal.id, Routine.member_id == member_id, Routine.is_active == True).all()
    research = db.query(ResearchRecord).filter(ResearchRecord.goal_id == goal.id, ResearchRecord.member_id == member_id).order_by(ResearchRecord.created_at.desc()).all()
    notes = db.query(GoalNote).filter(GoalNote.goal_id == goal.id, GoalNote.member_id == member_id).order_by(GoalNote.created_at.desc()).all()
    measurements = db.query(Measurement).filter(Measurement.goal_id == goal.id, Measurement.member_id == member_id).order_by(Measurement.recorded_at.desc()).all()
    versions = db.query(ApprovedPlanVersion).filter(ApprovedPlanVersion.goal_id == goal.id, ApprovedPlanVersion.member_id == member_id).order_by(ApprovedPlanVersion.version_number.desc()).all()
    revisions = db.query(RevisionHistory).filter(RevisionHistory.goal_id == goal.id, RevisionHistory.member_id == member_id).order_by(RevisionHistory.created_at.desc()).all()
    rt_comp = db.query(CompletionEvent).filter(
        CompletionEvent.goal_id == goal.id, CompletionEvent.member_id == member_id,
        CompletionEvent.item_type == "routine_step", CompletionEvent.completed == True,
    ).count()

    m_dicts = [{"id": m.id, "title": m.title, "due_date": m.due_date, "completion_criteria": m.completion_criteria, "status": m.status, "prerequisites": m.prerequisites_json} for m in milestones]
    a_dicts = [{"id": a.id, "milestone_id": a.milestone_id, "title": a.title, "deliverable": a.deliverable, "scheduled_date": a.scheduled_date, "status": a.status, "dependency_ids": a.dependency_ids_json, "estimated_minutes": a.estimated_minutes} for a in actions]
    meas_dicts = [{"id": x.id, "metric_name": x.metric_name, "baseline_value": x.baseline_value, "current_value": x.current_value, "target_value": x.target_value, "unit": x.unit, "observation_method": x.observation_method, "recorded_at": x.recorded_at.isoformat() if x.recorded_at else None} for x in measurements]
    progress = compute_goal_progress(m_dicts, a_dicts, rt_comp, meas_dicts)

    local_dt = local_today(goal.timezone)
    local_day = local_dt.isoformat()
    done_steps = {c.item_id for c in db.query(CompletionEvent).filter(CompletionEvent.member_id == member_id, CompletionEvent.goal_id == goal_id, CompletionEvent.item_type == "routine_step", CompletionEvent.local_date == local_day, CompletionEvent.completed == True).all()}
    routine_out = []
    for r in routines:
        steps = db.query(RoutineStep).filter(RoutineStep.routine_id == r.id, RoutineStep.member_id == member_id, RoutineStep.is_active == True).order_by(RoutineStep.order_index.asc()).all()
        routine_out.append({"id": r.id, "name": r.name, "recurrence_rule": r.recurrence_rule, "start_date": r.start_date,
                            "scheduled_today": routine_matches_date(r.recurrence_rule, r.start_date, local_dt),
                            "steps": [{"id": s.id, "title": s.title, "completed": s.id in done_steps} for s in steps]})

    return {
        "goal": {"id": goal.id, "title": goal.title, "objective_text": goal.objective_text, "status": goal.status, "target_date": goal.target_date, "success_criteria": goal.success_criteria, "active_version_id": goal.active_version_id},
        "progress": progress,
        "local_date": local_day,
        "calendar": [{"id": e.id, "event_type": e.event_type, "title": e.title, "date": e.event_date, "status": e.status}
                     for e in db.query(CalendarEvent).filter(CalendarEvent.goal_id == goal_id, CalendarEvent.member_id == member_id,
                                    CalendarEvent.status != "cancelled").order_by(CalendarEvent.event_date.asc(), CalendarEvent.id).all()],
        "current_proposal": _current_proposal(db, member_id, goal_id),
        "milestones": m_dicts,
        "actions": a_dicts,
        "routines": routine_out,
        "research": [{"id": r.id, "query_text": r.query_text, "synthesis": r.synthesis, "implications": r.implications, "limitations": r.limitations, "is_fixture": r.is_fixture, "sources": r.sources_json} for r in research],
        "notes": [{"id": n.id, "note_type": n.note_type, "content": n.content, "created_at": n.created_at.isoformat() if n.created_at else None} for n in notes],
        "measurements": meas_dicts,
        "versions": [{"id": v.id, "version_number": v.version_number, "approved_start_date": v.approved_start_date, "snapshot": v.snapshot_json} for v in versions],
        "revisions": [{"id": rev.id, "revision_type": rev.revision_type, "summary": rev.summary, "created_at": rev.created_at.isoformat() if rev.created_at else None} for rev in revisions],
    }

@router.post("/api/achievement/goals/{goal_id}/milestones")
@with_db
def add_milestone(goal_id: str, req: MilestoneCreateRequest, member_id: str = Depends(resolve_member_id), db: Session = Depends(get_db)):
    goal = db.query(Goal).filter(Goal.id == goal_id, Goal.member_id == member_id, Goal.status != "deleted").first()
    if not goal:
        raise HTTPException(status_code=404, detail="Goal not found.")
    if req.due_date:
        try:
            date.fromisoformat(req.due_date)
        except ValueError:
            raise HTTPException(422, "Invalid milestone due date.") from None
    idx = db.query(Milestone).filter(Milestone.goal_id == goal_id, Milestone.member_id == member_id).count()
    m = Milestone(id=_entity_uuid(), goal_id=goal_id, member_id=member_id, title=req.title, description=req.description, due_date=req.due_date, completion_criteria=req.completion_criteria, order_index=idx)
    db.add(m)
    if req.due_date:
        db.add(CalendarEvent(id=_uid("evt"), member_id=member_id, goal_id=goal_id, milestone_id=m.id, event_type="milestone", title=f"Milestone: {req.title}", event_date=req.due_date, timezone=goal.timezone, origin_key=f"ms:{goal_id}:{m.id}"))
    db.commit()
    return {"id": m.id, "title": m.title, "due_date": m.due_date}

@router.post("/api/achievement/goals/{goal_id}/research")
@with_db
def run_goal_research(goal_id: str, req: ResearchRequest, member_id: str = Depends(resolve_member_id), db: Session = Depends(get_db)):
    goal = db.query(Goal).filter(Goal.id == goal_id, Goal.member_id == member_id, Goal.status != "deleted").first()
    if not goal:
        raise HTTPException(status_code=404, detail="Goal not found.")
    if req.milestone_id and not db.query(Milestone).filter(Milestone.id == req.milestone_id, Milestone.member_id == member_id, Milestone.goal_id == goal_id).first():
        raise HTTPException(404, "Milestone not found.")
    if not req.query_text or not req.query_text.strip():
        raise HTTPException(422, "Enter the research question.")
    q = build_research_prompt(goal.objective_text, "general_execution", req.query_text)
    db.commit()
    try:
        result = execute_research(q, goal.objective_text, "general_execution")
    except ResearchProviderNotConfiguredError as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    rec = ResearchRecord(
        id=_uid("res"), goal_id=goal_id, milestone_id=req.milestone_id, member_id=member_id,
        query_text=result["query_text"], synthesis=result["synthesis"],
        implications=result.get("implications", ""), limitations=result.get("limitations", ""),
        is_fixture=result.get("is_fixture", False), provider_name=result.get("provider_name", "offline_fixture"),
        sources_json=result.get("sources", []),
    )
    db.add(rec)
    db.commit()
    return {"id": rec.id, "query_text": rec.query_text, "synthesis": rec.synthesis, "is_fixture": rec.is_fixture, "implications": rec.implications, "limitations": rec.limitations, "sources": rec.sources_json}

@router.post("/api/achievement/goals/{goal_id}/notes")
@with_db
def add_goal_note(goal_id: str, req: NoteRequest, member_id: str = Depends(resolve_member_id), db: Session = Depends(get_db)):
    goal = db.query(Goal).filter(Goal.id == goal_id, Goal.member_id == member_id, Goal.status != "deleted").first()
    if not goal:
        raise HTTPException(status_code=404, detail="Goal not found.")
    note = GoalNote(id=_uid("note"), goal_id=goal_id, member_id=member_id, note_type=req.note_type, content=req.content)
    db.add(note)
    db.commit()
    return {"id": note.id, "content": note.content}

@router.post("/api/achievement/goals/{goal_id}/measurements")
@with_db
def add_measurement(goal_id: str, req: MeasurementRequest, member_id: str = Depends(resolve_member_id), db: Session = Depends(get_db)):
    goal = db.query(Goal).filter(Goal.id == goal_id, Goal.member_id == member_id, Goal.status != "deleted").first()
    if not goal:
        raise HTTPException(status_code=404, detail="Goal not found.")
    if any(x is not None and not __import__("math").isfinite(x) for x in (req.baseline_value, req.current_value, req.target_value)):
        raise HTTPException(422, "Measurement must be a finite number.")
    prior = db.query(Measurement).filter(Measurement.member_id == member_id, Measurement.goal_id == goal_id,
                 Measurement.metric_name == req.metric_name).order_by(Measurement.recorded_at.desc()).first()
    m = Measurement(id=_uid("meas"), goal_id=goal_id, member_id=member_id, metric_name=req.metric_name,
        baseline_value=req.baseline_value if req.baseline_value is not None else (prior.baseline_value if prior else None),
        current_value=req.current_value,
        target_value=req.target_value if req.target_value is not None else (prior.target_value if prior else None),
        unit=req.unit or (prior.unit if prior else ""), observation_method=req.observation_method or (prior.observation_method if prior else ""))
    db.add(m)
    db.commit()
    return {"id": m.id, "metric_name": m.metric_name}

@router.patch("/api/achievement/goals/{goal_id}/status")
@with_db
def update_goal_status(goal_id: str, req: GoalStatusRequest, member_id: str = Depends(resolve_member_id), db: Session = Depends(get_db)):
    if req.status not in {"active", "paused", "archived", "completed", "deleted"}:
        raise HTTPException(status_code=400, detail="Invalid goal status.")
    goal = db.query(Goal).filter(Goal.id == goal_id, Goal.member_id == member_id, Goal.status != "deleted").first()
    if not goal:
        raise HTTPException(status_code=404, detail="Goal not found.")
    goal.status = req.status
    db.add(RevisionHistory(id=_uid("rev"), goal_id=goal_id, member_id=member_id, revision_type="status_change", summary=f"Status changed to {req.status}"))
    db.commit()
    return {"goal_id": goal.id, "status": goal.status}

# ---------- PDF Exports ----------
@router.get("/api/achievement/goals/{goal_id}/exports/{export_type}")
@with_db
def export_goal_pdf(export_type: str, goal_id: str, member_id: str = Depends(resolve_member_id), db: Session = Depends(get_db)):
    allowed = {"complete_overview", "intake_qa", "approved_strategy", "research_report", "milestone_detail"}
    if export_type not in allowed:
        raise HTTPException(status_code=400, detail=f"Unsupported export type. Choose from {sorted(allowed)}")
    goal = db.query(Goal).filter(Goal.id == goal_id, Goal.member_id == member_id, Goal.status != "deleted").first()
    if not goal:
        raise HTTPException(status_code=404, detail="Goal not found.")

    draft = db.query(IntakeDraft).filter(IntakeDraft.goal_id == goal_id, IntakeDraft.member_id == member_id).first()
    qas = db.query(IntakeQA).filter(IntakeQA.draft_id == draft.id, IntakeQA.member_id == member_id).order_by(IntakeQA.sequence_num.asc()).all() if draft else []
    milestones = db.query(Milestone).filter(Milestone.goal_id == goal_id, Milestone.member_id == member_id, Milestone.status != "superseded").order_by(Milestone.order_index.asc()).all()
    actions = db.query(GoalAction).filter(GoalAction.goal_id == goal_id, GoalAction.member_id == member_id, GoalAction.status != "cancelled").all()
    research = db.query(ResearchRecord).filter(ResearchRecord.goal_id == goal_id, ResearchRecord.member_id == member_id).all()
    active_ver = db.query(ApprovedPlanVersion).filter(ApprovedPlanVersion.id == goal.active_version_id, ApprovedPlanVersion.member_id == member_id, ApprovedPlanVersion.goal_id == goal_id).first() if goal.active_version_id else None

    data = {
        "goal_id": goal.id,
        "title": goal.title,
        "exact_objective": goal.objective_text,
        "success_criteria": goal.success_criteria,
        "recommended_strategy": active_ver.snapshot_json.get("recommended_strategy", "") if active_ver else "",
        "approved_snapshot": active_ver.snapshot_json if active_ver else None,
        "notes": [{"content": x.content} for x in db.query(GoalNote).filter(GoalNote.member_id == member_id, GoalNote.goal_id == goal_id).all()],
        "measurements": [{"metric_name": x.metric_name, "baseline_value": x.baseline_value, "current_value": x.current_value, "target_value": x.target_value, "unit": x.unit} for x in db.query(Measurement).filter(Measurement.member_id == member_id, Measurement.goal_id == goal_id).all()],
        "intake_qas": [{"sequence_num": q.sequence_num, "question_text": q.question_text, "answer_text": q.answer_text, "skipped": q.skipped} for q in qas],
        "milestones": [{"id": m.id, "title": m.title, "due_date": m.due_date, "completion_criteria": m.completion_criteria, "status": m.status} for m in milestones],
        "actions": [{"milestone_id": a.milestone_id, "title": a.title, "scheduled_date": a.scheduled_date, "status": a.status} for a in actions],
        "research_records": [{"query_text": r.query_text, "synthesis": r.synthesis, "implications": r.implications, "limitations": r.limitations, "is_fixture": r.is_fixture, "sources_json": r.sources_json} for r in research],
    }
    if export_type == "approved_strategy" and not active_ver:
        raise HTTPException(409, "No approved strategy yet.")
    pdf_bytes, filename, sha = build_pdf(export_type, data)
    db.add(DocumentExport(id=_uid("exp"), goal_id=goal_id, member_id=member_id, export_type=export_type, filename=filename, sha256=sha))
    db.commit()
    return Response(content=pdf_bytes, media_type="application/pdf", headers={"Content-Disposition": f'attachment; filename="{filename}"', "X-SHA256": sha})


@router.post("/api/achievement/goals/{goal_id}/complete")
@with_db
def complete_goal_item(goal_id: str, req: CompletionRequest, member_id: str = Depends(resolve_member_id), db: Session = Depends(get_db)):
    goal = db.query(Goal).filter(Goal.id == goal_id, Goal.member_id == member_id, Goal.status != "deleted").with_for_update().first()
    if not goal:
        raise HTTPException(404, "Goal not found.")
    day = local_today(goal.timezone).isoformat()
    if req.item_type == "milestone":
        item = db.query(Milestone).filter(Milestone.id == req.item_id, Milestone.goal_id == goal_id, Milestone.member_id == member_id, Milestone.status != "superseded").first()
    elif req.item_type == "dated_action":
        item = db.query(GoalAction).filter(GoalAction.id == req.item_id, GoalAction.goal_id == goal_id, GoalAction.member_id == member_id, GoalAction.status != "cancelled").first()
    elif req.item_type == "routine_step":
        item = db.query(RoutineStep).join(Routine, Routine.id == RoutineStep.routine_id).filter(
            RoutineStep.id == req.item_id, RoutineStep.member_id == member_id, Routine.member_id == member_id,
            Routine.goal_id == goal_id, Routine.is_active == True, RoutineStep.is_active == True).first()
    else:
        raise HTTPException(422, "Unknown completion type.")
    if not item:
        raise HTTPException(404, "Goal item not found.")
    if req.item_type != "routine_step":
        item.status = "completed" if req.completed else "pending"
        item.completed_at = datetime.now(timezone.utc) if req.completed else None
        calendar_filter = CalendarEvent.milestone_id == item.id if req.item_type == "milestone" else CalendarEvent.action_id == item.id
        for calendar in db.query(CalendarEvent).filter(CalendarEvent.member_id == member_id, CalendarEvent.goal_id == goal_id,
                CalendarEvent.event_type == req.item_type, calendar_filter, CalendarEvent.status != "cancelled").all():
            calendar.status = "completed" if req.completed else "scheduled"
    event = db.query(CompletionEvent).filter(CompletionEvent.member_id == member_id, CompletionEvent.goal_id == goal_id,
                CompletionEvent.item_type == req.item_type, CompletionEvent.item_id == req.item_id,
                CompletionEvent.local_date == day).first()
    if not event:
        event = CompletionEvent(id=_uid("comp"), member_id=member_id, goal_id=goal_id, item_type=req.item_type,
                                item_id=req.item_id, routine_id=item.routine_id if req.item_type=="routine_step" else None,
                                local_date=day, completed=req.completed)
        db.add(event)
    else:
        event.completed = req.completed
        event.completed_at = datetime.now(timezone.utc)
    db.commit()
    return {"item_id": req.item_id, "completed": req.completed, "local_date": day}
