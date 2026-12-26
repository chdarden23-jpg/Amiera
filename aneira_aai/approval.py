"""Atomic achievement approval on ANEIRA's existing encrypted records table."""
from __future__ import annotations

from contextlib import contextmanager
from datetime import date
import json
import os
import time
import uuid

from fastapi import HTTPException

from .structured_planning import InvalidPlan, validate_response
from .ai_usage import record_success

GOAL = "dashboard_goal"
ROUTINE = "dashboard_daily_routine"
DRAFT = "dashboard_goal_achievement_draft"
VERSION = "dashboard_goal_aai_version"


def key_for(uid, draft_id, kind, key=""):
    return uuid.uuid5(uuid.NAMESPACE_URL, f"aneira-achievement:{uid}:{draft_id}:{kind}:{key}").hex


class RecordTransaction:
    def __init__(self, storage, conn, uid):
        self.storage, self.conn, self.uid = storage, conn, uid
        self.pg = os.environ.get("ANEIRA_DB_BACKEND", "sqlite").lower() == "postgres"

    def get(self, kind, key):
        sql = "SELECT payload FROM records WHERE user_id=? AND kind=? AND item_key=?"
        if self.pg:
            sql += " FOR UPDATE"
        row = self.conn.execute(sql, (self.uid, kind, key)).fetchone()
        return json.loads(self.storage.FERNET.decrypt(bytes(row["payload"]))) if row else None

    def list(self, kind):
        sql = "SELECT item_key,payload FROM records WHERE user_id=? AND kind=? ORDER BY item_key"
        if self.pg:
            sql += " FOR UPDATE"
        rows = self.conn.execute(sql, (self.uid, kind)).fetchall()
        return {r["item_key"]: json.loads(self.storage.FERNET.decrypt(bytes(r["payload"]))) for r in rows}

    def erase(self,kind,key):
        self.conn.execute("DELETE FROM records WHERE user_id=? AND kind=? AND item_key=?", (self.uid,kind,key))

    def put(self, kind, key, data):
        encoded = self.storage.FERNET.encrypt(json.dumps(data, ensure_ascii=False, allow_nan=False).encode())
        self.conn.execute("INSERT INTO records(user_id,kind,item_key,payload,updated) VALUES(?,?,?,?,?) "
                          "ON CONFLICT(user_id,kind,item_key) DO UPDATE SET payload=excluded.payload,updated=excluded.updated",
                          (self.uid, kind, key, encoded, time.time()))


@contextmanager
def transaction(storage, uid):
    if not callable(getattr(storage, "connect", None)) or not getattr(storage, "FERNET", None):
        raise HTTPException(503, "Canonical transaction store unavailable.")
    with storage.connect() as conn:
        # The production PostgreSQL adapter maps this to its existing transaction lock.
        conn.execute("BEGIN IMMEDIATE")
        yield RecordTransaction(storage, conn, uid)


def owned(row):
    return isinstance(row, dict) and row.get("scope", "mainstream") == "mainstream"


def save_draft_revision(storage, uid, draft_id, expected, updated, *, usage_category=None):
    with transaction(storage, uid) as tx:
        current = tx.get(DRAFT, draft_id)
        if not owned(current):
            raise HTTPException(404, "Draft not found.")
        if current.get("approved_goal_id") or current.get("version") != expected:
            raise HTTPException(409, "Draft changed or was already approved.")
        tx.put(DRAFT, draft_id, updated)
        if (updated.get("response") or {}).get("status")=="proposal":
            if (current.get("response") or {}).get("status")=="questions":
                record_success(tx,"new_goals",draft_id)
            elif usage_category=="strategic_revisions":
                record_success(tx,usage_category,f"{draft_id}:{expected}")


def make_goal(uid, draft_id, plan, linked, now, checkin_authorized):
    gid = key_for(uid, draft_id, "goal")
    mid = {m["id"]: key_for(uid, draft_id, "milestone", m["id"]) for m in plan["milestones"]}
    aid = {a["id"]: key_for(uid, draft_id, "action", a["id"])
           for m in plan["milestones"] for a in m["actions"]}
    steps = []
    for m in plan["milestones"]:
        steps.append({"id": mid[m["id"]], "title": m["title"], "done": False,
                      "completed_at": None, "due_date": m["due_date"], "weight": m.get("weight") or 1,
                      "completion_criteria":m.get("completion_criteria"),
                      "depends_on": [mid[d] for d in m["depends_on"]],
                      "actions": [{"id": aid[a["id"]], "title": a["title"], "progress": 0,
                                   "done": False, "completed_at": None, "estimated_minutes":a.get("estimated_minutes"),"scheduled_date":a.get("scheduled_date"),
                                   "variants":a.get("variants",[]), "depends_on": [aid[d] for d in a["depends_on"]]}
                                  for a in m["actions"]]})
    metrics = [{**m, "id": key_for(uid, draft_id, "metric", str(i))}
               for i, m in enumerate(plan["measurements"])]
    primary = next((m for m in metrics
                    if m["kind"] in ("increase", "decrease", "frequency", "duration", "quality")
                    and m["baseline"] is not None and m["target"] is not None
                    and ((float(m["target"]) < float(m["baseline"])) if m["kind"] == "decrease"
                         else (float(m["target"]) > float(m["baseline"])))), None)
    if primary is None:
        primary = next((m for m in metrics if m["kind"] == "binary" and m["target"] in (0, 1, "0", "1")), None)
    aai = {"metric_type": primary["kind"] if primary else "exploratory",
           "baseline": primary["baseline"] if primary else None,
           "target": primary["target"] if primary else None,
           "unit": primary["unit"] if primary else "",
           "dependencies": {m["id"]: m["depends_on"] for m in steps},
           "weights": {m["id"]:m.get("weight") or 1 for m in steps}, "revision": 1, "primary_metric_id": primary["id"] if primary else None}
    goal = {"scope": "mainstream", "title": plan["goal_title"], "description": plan["success_criteria"],
            "category": "", "goal_type": "milestone", "status": "active", "steps": steps,
            "target_date": plan["target_date"], "checkpoint_date": None,
            "linked_routine_ids": linked, "routine_id": linked[0] if linked else None,
            "created_at": now, "updated_at": now, "weekly_target_days": 4,
            "aai": aai, "achievement_plan": {
                "draft_id": draft_id, "strategy": plan["strategy"],
                "success_criteria": plan["success_criteria"], "measurements": metrics,
                "constraints": plan["constraints"], "tips":plan.get("tips",[]), "resources": plan["resources"],
                "barriers": plan["barriers"], "contingencies": plan["contingencies"],
                "checkin_opt_in": checkin_authorized, "version": 1}}
    return gid, goal


def approve_draft(storage, uid, draft_id, version, existing_ids, new_indices, today=None):
    today = today or date.today()
    with transaction(storage, uid) as tx:
        draft = tx.get(DRAFT, draft_id)
        if not owned(draft):
            raise HTTPException(404, "Draft not found.")
        if draft.get("approved_goal_id"):
            if draft.get("approved_version") != version:
                raise HTTPException(409, "Draft already approved.")
            if draft.get("approved_selection") != {"existing": existing_ids, "new": new_indices}:
                raise HTTPException(409, "This draft was approved with different selections.")
            if not tx.get(GOAL, draft["approved_goal_id"]):
                raise HTTPException(409, "Previously approved goal was deleted.")
            return {"saved": True, "already_saved": True, "goal_id": draft["approved_goal_id"]}
        if draft.get("version") != version:
            raise HTTPException(409, "Draft changed. Reopen the latest version.")
        all_routines = {k: v for k, v in tx.list(ROUTINE).items() if owned(v)}
        try:
            plan = validate_response(json.dumps(draft["response"]), set(all_routines), today)
        except InvalidPlan:
            raise HTTPException(409, "Plan no longer validates. Revise it before approval.") from None
        if plan["status"] != "proposal":
            raise HTTPException(409, "Finish answering planning questions first.")
        if len(set(existing_ids)) != len(existing_ids) or not set(existing_ids) <= set(plan["existing_routine_ids"]):
            raise HTTPException(422, "Select existing routines from the approved proposal.")
        if len(set(new_indices)) != len(new_indices) or any(i < 0 or i >= len(plan["new_routines"]) for i in new_indices):
            raise HTTPException(422, "Select proposed supporting routines.")
        gid = key_for(uid, draft_id, "goal")
        now = time.time()
        linked = list(existing_ids)
        for index in new_indices:
            proposed = plan["new_routines"][index]
            same = [(k, r) for k, r in all_routines.items()
                    if r.get("name", "").strip().casefold() == proposed["name"].strip().casefold()]
            if same:
                identical = [(k, r) for k, r in same
                             if [s.get("text") for s in r.get("steps", [])] == proposed["steps"]
                             and (not proposed.get("recurrence_rule") or (r.get("recurrence_rule") or "DAILY")==proposed["recurrence_rule"])
                             and (not proposed.get("start_date") or r.get("start_date")==proposed["start_date"])]
                if len(identical) != 1:
                    raise HTTPException(409, "A routine with that name already exists. Revise the proposal or use the existing routine.")
                rid = identical[0][0]
            else:
                rid = key_for(uid, draft_id, "routine", str(index))
                all_routines[rid] = {"schema_version": 1, "scope": "mainstream",
                    "name": proposed["name"], "created_at": now,"recurrence_rule":proposed.get("recurrence_rule") or "DAILY","start_date":proposed.get("start_date") or today.isoformat(),
                    "steps": [{"id": key_for(uid, draft_id, "routine-step", f"{index}:{j}"), "text": s}
                              for j, s in enumerate(proposed["steps"])],
                    "links": {"goal_ids": [], "checkin_ids": [], "affirmation_ids": [], "tool_ids": []}}
            if rid not in linked:
                linked.append(rid)
        gid, goal = make_goal(uid, draft_id, plan, linked, now, draft.get("checkin_opt_in", False))
        goal["achievement_plan"]["original_objective"]=draft.get("goal",plan["goal_title"])
        if isinstance(draft["response"].get("workload_assessment"),dict):
            goal["achievement_plan"]["workload_assessment"]=draft["response"]["workload_assessment"]
        if isinstance(draft["response"].get("evidence_report"),dict):
            goal["achievement_plan"]["evidence_report"]=draft["response"]["evidence_report"]
        if tx.get(GOAL, gid):
            raise HTTPException(409, "Goal already exists without an approval record.")
        for rid in linked:
            routine = all_routines[rid]
            links = dict(routine.get("links") or {})
            links["goal_ids"] = list(dict.fromkeys([*links.get("goal_ids", []), gid]))
            tx.put(ROUTINE, rid, {**routine, "links": links})
        tx.put(GOAL, gid, goal)
        tx.put(VERSION, f"{gid}:1", {"scope": "mainstream", "goal_id": gid, "revision": 1,
                                    "authority": "member_approved", "change_type": "initial_plan",
                                    "after": goal, "changed_at": now})
        tx.put(DRAFT, draft_id, {**draft, "approved_goal_id": gid, "approved_version": version,
                               "approved_selection": {"existing": existing_ids, "new": new_indices},
                               "approved_at": now, "version": version + 1})
        return {"saved": True, "already_saved": False, "goal_id": gid}
