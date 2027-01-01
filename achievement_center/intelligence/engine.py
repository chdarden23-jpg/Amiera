"""Original Achievement Center Modules A–K, integrated with the live provider contract.
Archive extraction, adaptive reasoning, DAG validation, quantitative reasoning, uncertainty,
research prompt construction and independent review are retained. Production fixtures are removed.
"""
from __future__ import annotations
import re
import uuid
from collections import defaultdict, deque
from datetime import date, timedelta
from typing import Any, Dict, List, Optional, Tuple
from achievement_center.adapters.intelligence_provider import get_intelligence_provider
from achievement_center.config import settings


class IntelligenceProviderNotConfiguredError(RuntimeError):
    """Raised when strategy generation is requested outside dev with no IntelligenceProvider registered."""


# ---------- Module A: NLP & Contextual Extraction ----------
def extract_context(qa_pairs: List[Dict[str, Any]]) -> Dict[str, Any]:
    answered_pairs = [qa for qa in qa_pairs if not qa.get("skipped") and (qa.get("answer_text") or "").strip()]
    combined = " ".join((qa.get("answer_text") or "").strip() for qa in answered_pairs)
    lower = combined.lower()
    objective = (qa_pairs[0].get("answer_text") or "").strip() if qa_pairs else ""

    money_values = [float(m.replace("$", "").replace(",", "")) for m in re.findall(r"\$([\d,]+(?:\.\d{1,2})?)", combined)]
    date_matches = re.findall(r"\b(\d{4}-\d{2}-\d{2})\b", combined)
    percent_matches = [float(p) for p in re.findall(r"\b(\d+(?:\.\d+)?)%", combined)]

    supplied = set()
    for qa in qa_pairs:
        if qa.get("category_key"):
            supplied.add(qa["category_key"])
    if date_matches or any(k in lower for k in ["by ", "deadline", "week", "month", "day", "friday", "today", "tomorrow", "weekend"]):
        supplied.add("target_date")
    if money_values or any(k in lower for k in ["$", "budget", "saved", "balance", "cost", "zero budget", "no budget"]):
        supplied.add("financial_context")
    if any(k in lower for k in ["already ", "completed", "finished", "done", "built", "have a ", "own a "]):
        supplied.add("work_done")
    if any(k in lower for k in ["because", "so that", "success", "means ", "reach ", "pass ", "clean ", "organized", "subscribers", "customers", "revenue"]):
        supplied.add("success_definition")

    high_signals = ["launch", "business", "store", "grocery", "app", "saas", "agency", "certification", "license", "degree", "relocat", "debt", "save $", "revenue"]
    low_signals = ["organize", "clean", "desk", "closet", "drawer", "email", "inbox", "errand", "grocery list", "tidy"]
    if any(s in objective.lower() for s in low_signals) and not any(s in objective.lower() for s in high_signals):
        complexity = "low"
    elif sum(1 for s in high_signals if s in objective.lower()) >= 1 or len(objective.split()) >= 12:
        complexity = "high"
    else:
        complexity = "medium"

    return {
        "objective": objective,
        "complexity": complexity,
        "supplied_signals": sorted(supplied),
        "quantities": {
            "monetary_values": money_values,
            "explicit_dates": date_matches,
            "percentages": percent_matches,
        },
        "answered_count": len(answered_pairs),
        "raw_word_count": len(combined.split()),
    }


# ---------- Module B: Genuine Adaptive Inquiry (NO FIXED 7-COUNT) ----------
def next_adaptive_question(qa_pairs: List[Dict[str, Any]]) -> Dict[str, Any]:
    facts = extract_context(qa_pairs)
    provider = get_intelligence_provider()
    if provider is not None and qa_pairs:
        facts["python_adaptive_assessment"] = archive_adaptive_assessment(qa_pairs)
        decision = provider.decide_next_question(qa_pairs, facts)
        decision["extracted_facts"] = facts
        return decision

    if not qa_pairs:
        return {
            "ready_to_generate": False,
            "category_key": "outcome",
            "question_text": "What would you like to achieve?",
            "is_required": True,
            "reason": "initial_objective",
            "extracted_facts": facts,
        }

    raise IntelligenceProviderNotConfiguredError("Live adaptive intelligence is unavailable.")

def archive_adaptive_assessment(qa_pairs: List[Dict[str, Any]]) -> Dict[str, Any]:
    facts = extract_context(qa_pairs)
    supplied = set(facts["supplied_signals"])
    complexity = facts["complexity"]
    obj_lower = facts["objective"].lower()

    if complexity == "low":
        if "constraints" not in supplied and facts["answered_count"] < 2:
            return {
                "ready_to_generate": False,
                "category_key": "constraints",
                "question_text": f"For '{facts['objective']}', what is your current setup and when do you want it finished?",
                "is_required": False,
                "reason": "low_complexity_setup_and_timing",
                "extracted_facts": facts,
            }
        return {
            "ready_to_generate": True,
            "category_key": None,
            "question_text": None,
            "is_required": False,
            "reason": "low_complexity_ready",
            "extracted_facts": facts,
        }

    if "success_definition" not in supplied:
        return {
            "ready_to_generate": False,
            "category_key": "success_definition",
            "question_text": f"What exact observable outcome defines success for '{facts['objective']}'?",
            "is_required": True,
            "reason": "missing_observable_success_definition",
            "extracted_facts": facts,
        }
    if "starting_position" not in supplied and "work_done" not in supplied:
        return {
            "ready_to_generate": False,
            "category_key": "starting_position",
            "question_text": "What is your exact starting position and what relevant work is already completed?",
            "is_required": True,
            "reason": "missing_starting_position",
            "extracted_facts": facts,
        }
    if "target_date" not in supplied:
        return {
            "ready_to_generate": False,
            "category_key": "target_date",
            "question_text": "What target date (YYYY-MM-DD) or time horizon are you aiming for?",
            "is_required": True,
            "reason": "missing_target_date",
            "extracted_facts": facts,
        }
    if any(k in obj_lower for k in ["business", "store", "grocery", "launch", "app", "revenue"]) and "financial_context" not in supplied:
        return {
            "ready_to_generate": False,
            "category_key": "financial_context",
            "question_text": "What budget, capital, or pricing constraint must this plan operate within?",
            "is_required": False,
            "reason": "missing_business_financial_boundary",
            "extracted_facts": facts,
        }

    return {
        "ready_to_generate": True,
        "category_key": None,
        "question_text": None,
        "is_required": False,
        "reason": "consequential_context_complete",
        "extracted_facts": facts,
    }


# ---------- Module C: Formal Logical Reasoning (DAG & Cycle Detection) ----------
def validate_dependency_graph(items: List[Dict[str, Any]], id_key: str = "id", dep_key: str = "dependency_ids") -> Tuple[bool, List[str]]:
    errors: List[str] = []
    valid_ids = {item[id_key] for item in items}
    adj: Dict[str, List[str]] = defaultdict(list)
    indegree: Dict[str, int] = {item[id_key]: 0 for item in items}
    for item in items:
        uid = item[id_key]
        for dep in item.get(dep_key, []) or []:
            if dep not in valid_ids:
                errors.append(f"Item '{uid}' references missing dependency '{dep}'.")
            elif dep == uid:
                errors.append(f"Item '{uid}' cannot depend on itself.")
            else:
                adj[dep].append(uid)
                indegree[uid] += 1
    q = deque([nid for nid, deg in indegree.items() if deg == 0])
    visited = 0
    while q:
        node = q.popleft()
        visited += 1
        for nxt in adj[node]:
            indegree[nxt] -= 1
            if indegree[nxt] == 0:
                q.append(nxt)
    if visited != len(valid_ids):
        errors.append("Dependency graph contains a cycle.")
    return (len(errors) == 0, errors)


# ---------- Module D: Exact Quantitative Intelligence ----------
def parse_target_date(text: str, start_date: date) -> Optional[date]:
    if not text:
        return None
    m = re.search(r"\b(\d{4}-\d{2}-\d{2})\b", text)
    if m:
        try:
            return date.fromisoformat(m.group(1))
        except ValueError:
            return None
    m_w = re.search(r"(\d+)\s*week", text.lower())
    if m_w:
        return start_date + timedelta(weeks=int(m_w.group(1)))
    m_m = re.search(r"(\d+)\s*month", text.lower())
    if m_m:
        return start_date + timedelta(days=30 * int(m_m.group(1)))
    m_d = re.search(r"(\d+)\s*day", text.lower())
    if m_d:
        return start_date + timedelta(days=int(m_d.group(1)))
    return None


def compute_quantitative_plan(
    start_date: date,
    target_date: Optional[date],
    num_milestones: int,
    baseline: Optional[float] = None,
    target_val: Optional[float] = None,
) -> Dict[str, Any]:
    is_past_deadline = bool(target_date and target_date < start_date)
    total_days = (target_date - start_date).days if (target_date and target_date >= start_date) else None
    gap = (target_val - baseline) if (baseline is not None and target_val is not None) else None
    required_daily_rate = (gap / total_days) if (gap is not None and total_days and total_days > 0) else None
    required_weekly_rate = (required_daily_rate * 7.0) if required_daily_rate is not None else None
    return {
        "start_date": start_date.isoformat(),
        "target_date": target_date.isoformat() if target_date else None,
        "deadline_already_passed": is_past_deadline,
        "total_days": total_days,
        "baseline_value": baseline,
        "target_value": target_val,
        "target_gap": round(gap, 2) if gap is not None else None,
        "required_daily_rate": round(required_daily_rate, 4) if required_daily_rate is not None else None,
        "required_weekly_rate": round(required_weekly_rate, 4) if required_weekly_rate is not None else None,
        "milestone_spacing_days": round(total_days / max(1, num_milestones), 1) if total_days else None,
    }


# ---------- Module E: Bayesian & Uncertainty-Aware Reasoning ----------
def update_uncertainty_estimate(observations_completed: int, observations_total: int, has_outcome_evidence: bool) -> Dict[str, Any]:
    if observations_total == 0:
        return {
            "evidence_status": "insufficient_data",
            "estimated_rate": None,
            "note": "No observations recorded yet; unknown data is distinct from negative outcomes.",
        }
    alpha = 1 + observations_completed
    beta = 1 + max(0, observations_total - observations_completed)
    return {
        "evidence_status": "observed" if has_outcome_evidence else "activity_only",
        "posterior_mean": round(alpha / (alpha + beta), 3),
        "completed": observations_completed,
        "total": observations_total,
    }


# ---------- Module F: Research Prompt Builder (Restored from v1 for main.py) ----------
def build_research_prompt(objective: str, domain: str, query: Optional[str] = None) -> str:
    return (query or f"Primary evidence, market benchmarks, and execution risks for: {objective} ({domain})").strip()


# ---------- Module G/H/I: Provider-Driven Strategy Generation ----------
def _make_title(objective: str) -> str:
    words = objective.strip().split()
    short = " ".join(words[:9])
    return short.rstrip(".,;:!?") or "Personalized Goal Strategy"


def generate_strategy_payload(
    qa_pairs: List[Dict[str, Any]],
    approved_start_date: Optional[date] = None,
    research_records: Optional[List[Dict[str, Any]]] = None,
    baseline_value: Optional[float] = None,
    target_value: Optional[float] = None,
) -> Dict[str, Any]:
    start = approved_start_date or date.today()
    facts = extract_context(qa_pairs)
    qa_map = {qa["category_key"]: (qa.get("answer_text") or "").strip() for qa in qa_pairs}
    target_dt = parse_target_date(qa_map.get("target_date", "") or " ".join(facts["quantities"]["explicit_dates"]), start)
    quant = compute_quantitative_plan(start, target_dt, num_milestones=4, baseline=baseline_value, target_val=target_value)

    provider = get_intelligence_provider()
    if provider is not None:
        plan = provider.generate_strategy(qa_pairs, facts, quant, research_records or [])
        plan["quantitative_analysis"] = compute_quantitative_plan(start, target_dt, len(plan.get("milestones", [])), baseline_value, target_value)
        plan.setdefault("provider_mode", "injected_provider")
        plan.setdefault("is_contract_fixture", False)
        return plan

    raise IntelligenceProviderNotConfiguredError(
        "No live IntelligenceProvider registered. Call register_intelligence_provider() before generating production strategies."
    )


# ---------- Module J: Progress Intelligence ----------
def compute_goal_progress(milestones: List[Dict[str, Any]], actions: List[Dict[str, Any]], routine_completions: int, measurements: List[Dict[str, Any]]) -> Dict[str, Any]:
    total_m = len(milestones)
    done_m = sum(1 for m in milestones if m.get("status") == "completed")
    total_a = len(actions)
    done_a = sum(1 for a in actions if a.get("status") == "completed")
    has_outcome = any(m.get("current_value") is not None for m in measurements)
    execution_completed = done_m + done_a
    execution_total = total_m + total_a
    # Finite plan execution is distinct from outcome evidence and indefinite recurring routines.
    execution_pct = round(100.0 * execution_completed / execution_total, 1) if execution_total else None
    return {
        "milestones_completed": done_m,
        "milestones_total": total_m,
        "actions_completed": done_a,
        "actions_total": total_a,
        "routine_step_completions": routine_completions,
        "task_completion_pct": round((done_a / total_a) * 100.0, 1) if total_a > 0 else 0.0,
        "execution_completed": execution_completed,
        "execution_total": execution_total,
        "execution_completion_pct": execution_pct,
        "outcome_verified": has_outcome,
        "uncertainty_assessment": update_uncertainty_estimate(done_a, total_a, has_outcome),
    }


def routine_matches_date(recurrence_rule: str, start_date_str: Optional[str], target_dt: date) -> bool:
    if start_date_str:
        try:
            if target_dt < date.fromisoformat(start_date_str):
                return False
        except ValueError:
            pass
    rule = (recurrence_rule or "DAILY").upper().strip()
    weekday_map = {0: "MON", 1: "TUE", 2: "WED", 3: "THU", 4: "FRI", 5: "SAT", 6: "SUN"}
    day_code = weekday_map[target_dt.weekday()]
    if rule == "DAILY":
        return True
    if rule == "WEEKDAYS":
        return target_dt.weekday() < 5
    if rule == "WEEKENDS":
        return target_dt.weekday() >= 5
    tokens = [t.strip() for t in rule.split(",") if t.strip()]
    return day_code in tokens

# ---------- Module K: Independent Plan-Review Intelligence ----------
def review_and_repair_plan(strategy: Dict[str, Any]) -> Dict[str, Any]:
    defects: List[str] = []
    repairs: List[str] = []
    if not (strategy.get("exact_objective") or "").strip():
        defects.append("Missing exact objective.")
    m_ok, m_errs = validate_dependency_graph(strategy.get("milestones", []), id_key="id", dep_key="prerequisites")
    if not m_ok:
        defects.extend(m_errs)
    a_ok, a_errs = validate_dependency_graph(strategy.get("actions", []), id_key="id", dep_key="dependency_ids")
    if not a_ok:
        defects.extend(a_errs)
    quant = strategy.get("quantitative_analysis") or {}
    if quant.get("deadline_already_passed"):
        defects.append("Target deadline has already passed relative to approved start date; reschedule required.")
    seen_titles = set()
    for a in strategy.get("actions", []):
        t = (a.get("title") or "").strip().lower()
        if t in seen_titles:
            defects.append(f"Duplicate action detected: {a.get('title')}")
        seen_titles.add(t)
    for m in strategy.get("milestones", []):
        if not (m.get("completion_criteria") or "").strip():
            m["completion_criteria"] = f"Verified completion of {m['title']}"
            repairs.append(f"Added observable completion criteria to '{m['title']}'.")
    return {
        "passed": len(defects) == 0,
        "defects": defects,
        "repairs_applied": repairs,
    }
