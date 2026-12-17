"""ANEIRA assisted strategic goal planning.

This is a deterministic, explainable planning engine. It does not impersonate
a generative model, invent member facts, or mutate member records. All proposed
milestones, routine links and measurements require explicit member approval.
Daily Routines / Daily Check-Off and Daily Check-In remain separate tools.
"""
from __future__ import annotations

from datetime import date
import re
from typing import Any

from fastapi import APIRouter, Request
from pydantic import BaseModel, Field


class PlanRequest(BaseModel):
    goal: str = Field(min_length=8, max_length=260)
    intended_result: str = Field(default="", max_length=1200)
    category: str = Field(default="", max_length=80)
    target_date: date | None = None
    checkin_opt_in: bool = False


_DOMAINS = {
    "financial": ("saving", "save money", "budget", "debt", "financial", "emergency fund", "pay off", "dollars"),
    "business": ("business", "company", "startup", "launch", "product", "client", "revenue", "store", "sell"),
    "learning": ("study", "exam", "certificate", "certification", "degree", "class", "course", "license", "learn"),
    "wellness": ("exercise", "fitness", "walk", "sleep", "hydration", "nutrition", "health", "workout"),
    "household": ("house", "room", "home", "organize", "clean", "declutter", "moving", "apartment"),
    "boundaries": ("boundaries", "boundary", "no contact", "social media", "limit contact", "digital boundaries"),
    "career": ("job", "career", "interview", "resume", "promotion", "employment"),
}
_TEMPLATES = {
    "financial": (
        "Record your starting balance and the exact financial target",
        "Assess recurring income, commitments and available funds",
        "Establish a feasible contribution or repayment schedule",
        "Set up a recurring financial review and record actual amounts",
        "Measure the current balance against the target",
    ),
    "business": (
        "Define the customer, offer and measurable business objective",
        "Validate demand, requirements and available resources",
        "Identify the necessary legal, operational and delivery steps",
        "Complete and review the initial product or service",
        "Launch the offer and record real customer or sales results",
    ),
    "learning": (
        "Identify requirements, completion criteria and exam or course dates",
        "Assess current knowledge and required learning resources",
        "Break the syllabus into concrete study or practice units",
        "Complete practice assessments and address weak areas",
        "Complete the final assessment and verify the result",
    ),
    "wellness": (
        "Define an observable outcome and record the starting baseline",
        "Choose sustainable actions that are appropriate for your circumstances",
        "Create a routine for practicing the approved actions",
        "Record actual progress at consistent review points",
        "Compare observed outcomes with the goal and adjust the plan",
    ),
    "household": (
        "Define what finished will look like for the selected space or project",
        "Identify areas, materials and outstanding constraints",
        "Divide the project into clearly bounded work areas",
        "Complete the work areas and verify each result",
        "Review the completed space and define any upkeep routine",
    ),
    "boundaries": (
        "Define the boundary and the behavior that demonstrates it",
        "Identify situations that typically challenge the boundary",
        "Establish specific replacement actions and available supports",
        "Record progress against the chosen behavior without duplicate logging",
        "Review the boundary against the original success definition",
    ),
    "career": (
        "Define the target role, qualification or professional result",
        "Identify eligibility requirements, skills and supporting resources",
        "Prepare the relevant application or professional portfolio",
        "Complete applications, interviews or credentialing steps",
        "Record verified outcomes and revise the strategy if needed",
    ),
    "general": (
        "Define the specific result and how its completion will be verified",
        "Identify prerequisites, resources and the starting baseline",
        "Break the result into individually verifiable milestones",
        "Complete the approved actions and record actual progress",
        "Verify the final outcome against the original success definition",
    ),
}
_ROUTINE_SUGGESTIONS = {
    "financial": ("Weekly Financial Review", ["Review recorded spending", "Record actual savings or debt balance", "Identify the next feasible financial action"]),
    "business": ("Business Execution Review", ["Review the active business milestone", "Complete one scheduled business task", "Record an actual business result or barrier"]),
    "learning": ("Study Progress Review", ["Review the next course or exam topic", "Complete planned study or practice", "Record what was completed and needs revision"]),
    "wellness": ("Personal Wellness Plan", ["Review the approved wellness action", "Complete the chosen activity", "Record the observed result"]),
    "household": ("Home Progress Routine", ["Select the next defined area", "Complete the scheduled work", "Confirm and record the completed area"]),
    "boundaries": ("Personal Boundary Routine", ["Review the saved boundary", "Follow the preselected replacement action if needed", "Record progress using your preferred method"]),
    "career": ("Career Progress Review", ["Review the next career milestone", "Complete the defined application or skill action", "Record the verified result"]),
    "general": ("Goal Progress Review", ["Review the next approved milestone", "Complete the planned action", "Record progress against the goal outcome"]),
}
_STOPWORDS = {"the","for","and","with","to","in","my","a","an","of","i","want","goal","daily","routine","new","do","on","by","be","get"}


def _tokens(value: str) -> set[str]:
    return {token for token in re.findall(r"[a-z]{3,}", value.lower()) if token not in _STOPWORDS}


def _domain(request: PlanRequest) -> str:
    text = (request.category + " " + request.goal + " " + request.intended_result).lower()
    aliases = {"finance":"financial","money":"financial","education":"learning","home":"household","personal":"general","relationship":"boundaries"}
    cat = request.category.strip().lower()
    if cat in _TEMPLATES:
        return cat
    if cat in aliases:
        return aliases[cat]
    scores = {name:sum(1 for phrase in words if phrase in text) for name,words in _DOMAINS.items()}
    return max(scores,key=scores.get) if any(scores.values()) else "general"


def make_preview(request: PlanRequest, routines: list[dict[str, Any]],
                 checkin: dict[str, Any] | None = None) -> dict[str, Any]:
    goal = request.goal.strip()
    domain = _domain(request)
    result = request.intended_result.strip()
    steps = list(_TEMPLATES[domain])
    today = date.today()
    notes = []
    if request.target_date is not None and request.target_date < today:
        notes.append("The target date is in the past; update it before saving the goal.")
    if not result:
        notes.append("A measurable success definition has not been supplied. Review the proposed milestones and specify the result before committing.")
    suggestions = []
    query = _tokens(goal + " " + request.category)
    for row in routines:
        rid = str(row.get("id") or "")
        name = str(row.get("name") or "")
        if rid and name:
            overlap = len(query & _tokens(name))
            category_tokens = _tokens(" ".join(_DOMAINS.get(domain, ())))
            if overlap or (_tokens(name) & category_tokens):
                suggestions.append({"id":rid,"name":name,"reason":"Its existing title overlaps the goal or category."})
    suggestions = suggestions[:5]
    suggestion_name, suggestion_steps = _ROUTINE_SUGGESTIONS[domain]
    checkin_support = {"used":False,"note":"Daily Check-In is separate and optional."}
    if request.checkin_opt_in:
        allowed = ("energy","energy_level","stress","stress_level","clarity","clarity_level","sleep_hours")
        values = {key:checkin[key] for key in allowed if checkin and key in checkin and checkin[key] is not None}
        def signal(*keys):
            for key in keys:
                try:
                    value = float(values[key])
                    if 0 <= value <= 10:
                        return value
                except (KeyError, TypeError, ValueError):
                    continue
            return None
        energy=signal("energy","energy_level")
        clarity=signal("clarity","clarity_level")
        stress=signal("stress","stress_level")
        lower_load=(energy is not None and energy <= 3) or (
            clarity is not None and clarity <= 3) or (
            stress is not None and stress >= 8)
        guidance=("Consider a shorter member-approved goal action where available; the long-term milestones remain unchanged."
                  if lower_load else
                  "Self-reported daily context is available. It does not change a goal or routine without member approval.")
        checkin_support = {"used":bool(values),"values":values,
                           "guidance":guidance,
                           "suggests_lower_load":bool(lower_load),
                           "note":"Only selected numeric Check-In fields inform optional planning suggestions; no journal text is included."}
    return {
        "engine":"ANEIRA assisted goal-planning rules",
        "generation_method":"explainable category-aware templates; not an external language model",
        "goal_title":goal,
        "goal_category":domain,
        "description":result or goal,
        "target_date":request.target_date.isoformat() if request.target_date else None,
        "proposed_steps":steps,
        "dependency_suggestion":"Review milestones in order; confirm which actions are actual prerequisites before enforcing dependencies.",
        "measurement_suggestion":"Record an independently verifiable result, not just completed activities." if domain in ("business","financial","career","learning") else
             "Define an observable completion criterion and review the result separately from routine checkoffs.",
        "matching_existing_routines":suggestions,
        "new_routine_proposal":{"name":suggestion_name,"steps":list(suggestion_steps)},
        "checkin_context":checkin_support,
        "review_notes":notes,
        "provenance":["Member-entered goal and intended result","Category-based planning templates","Existing member-owned routine titles"],
        "approval_required":True,
        "saved":False,
    }


def install_goal_planner(router: APIRouter, storage: Any, member: Any, protect: Any) -> None:
    @router.post("/api/goal-tracker/plan-preview")
    def preview(payload: PlanRequest, request: Request):
        uid = member(request)
        protect(request)
        raw = storage.list_records(uid, "dashboard_daily_routine")
        routines = [{"id":r["key"], "name":r["data"].get("name","")}
                    for r in raw if r.get("key") and r.get("data",{}).get("scope","mainstream")=="mainstream"]
        selected_checkin = None
        if payload.checkin_opt_in:
            today = date.today().isoformat()
            entries = [r.get("data",{}) for r in storage.list_records(uid, "dashboard_checkin")
                       if r.get("data",{}).get("scope","mainstream")=="mainstream"]
            selected_checkin = next((x for x in entries if str(x.get("local_date") or x.get("entry_date") or "")[:10]==today),None)
        return make_preview(payload, routines, selected_checkin)
