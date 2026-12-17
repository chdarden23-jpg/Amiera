from __future__ import annotations
import datetime
from typing import Dict, List, Optional, Tuple
from .capacity import CapacityAssessment, evaluate_capacity
from .models import (
    CheckInSignal, DailyGoalLog, Goal, GoalCardState, GoalStatus, GoalType,
    LogStatus, RoutineLinkEvent,
)

MAX_ACTIVE_GOALS = 3

TONE_MAP = {
    LogStatus.COMPLETED: "gold",
    LogStatus.LOW_CAPACITY: "ivory_plum",
    LogStatus.PAUSED: "ivory_plum",
    LogStatus.UNLOGGED: "obsidian",
}


class AneiraGoalEngine:
    """
    Core Goal Intelligence Engine bridging Daily Check-In, Daily Routine,
    Goal Tracker, and Pattern Report. Storage-agnostic so Salem can bind
    directly to PostgreSQL repositories without schema regressions.
    """

    def __init__(
        self, goals: Optional[List[Goal]] = None, logs: Optional[List[DailyGoalLog]] = None,
    ) -> None:
        self.goals: Dict[str, Goal] = {g.goal_id: g for g in (goals or [])}
        self.logs: List[DailyGoalLog] = list(logs or [])

    def active_goals(self) -> List[Goal]:
        return [g for g in self.goals.values() if g.status == GoalStatus.ACTIVE]

    def add_goal(self, goal: Goal) -> Tuple[Goal, str]:
        """Enforces the 3-Active-Goal Focus Cap; overflow routes to SOMEDAY drawer."""
        note = "Added to active focus."
        if goal.status == GoalStatus.ACTIVE and len(self.active_goals()) >= MAX_ACTIVE_GOALS:
            goal.status = GoalStatus.SOMEDAY
            note = f"Active cap ({MAX_ACTIVE_GOALS}) reached; placed in Someday drawer to prevent overwhelm."
        self.goals[goal.goal_id] = goal
        return goal, note

    def log_goal_day(
        self, goal_id: str, entry_date: str, status: LogStatus, source: str = "manual",
        routine_id: Optional[str] = None, note: str = "",
    ) -> DailyGoalLog:
        """Upsert a daily log for (goal_id, entry_date) — prevents duplicate double-logging."""
        if goal_id not in self.goals:
            raise KeyError(f"Unknown goal_id: {goal_id}")
        self.logs = [
            lg for lg in self.logs
            if not (lg.goal_id == goal_id and lg.entry_date == entry_date)
        ]
        record = DailyGoalLog(
            goal_id=goal_id, entry_date=entry_date, status=status,
            source=source, routine_id=routine_id, note=note,
        )
        self.logs.append(record)
        return record

    def sync_routine_completion(self, event: RoutineLinkEvent) -> List[DailyGoalLog]:
        """
        One-Tap Routine-to-Goal Sync:
        Checking off a Daily Routine item automatically updates any linked parent Goal.
        """
        updated: List[DailyGoalLog] = []
        if not event.completed:
            return updated
        target_status = LogStatus.LOW_CAPACITY if event.used_low_capacity else LogStatus.COMPLETED
        for goal in self.goals.values():
            if goal.status == GoalStatus.ACTIVE and event.routine_id in goal.linked_routine_ids:
                updated.append(
                    self.log_goal_day(
                        goal_id=goal.goal_id, entry_date=event.entry_date, status=target_status,
                        source="routine_sync", routine_id=event.routine_id,
                    )
                )
        return updated

    def complete_milestone(self, goal_id: str, step_id: str, entry_date: str) -> float:
        goal = self.goals[goal_id]
        for step in goal.milestones:
            if step.step_id == step_id:
                step.completed = True
                step.completed_date = entry_date
        self.log_goal_day(goal_id, entry_date, LogStatus.COMPLETED, source="milestone")
        return self._calculate_progress(goal, entry_date)[0]

    def _log_map(self, goal_id: str) -> Dict[str, LogStatus]:
        return {lg.entry_date: lg.status for lg in self.logs if lg.goal_id == goal_id}

    def build_visual_strip(
        self, goal_id: str, end_date: str, days: int = 14,
    ) -> List[Dict[str, str]]:
        """3-State ANEIRA Visual Strip: gold | ivory_plum | obsidian."""
        end_dt = datetime.date.fromisoformat(end_date[:10])
        by_date = self._log_map(goal_id)
        strip: List[Dict[str, str]] = []
        for offset in range(days - 1, -1, -1):
            d_str = (end_dt - datetime.timedelta(days=offset)).isoformat()
            st = by_date.get(d_str, LogStatus.UNLOGGED)
            strip.append({"date": d_str, "status": st.value, "tone": TONE_MAP[st]})
        return strip

    def _calculate_progress(self, goal: Goal, ref_date: str) -> Tuple[float, int]:
        ref_dt = datetime.date.fromisoformat(ref_date[:10])
        week_start = ref_dt - datetime.timedelta(days=ref_dt.weekday())
        by_date = self._log_map(goal.goal_id)
        week_hits = 0
        for i in range(7):
            d_str = (week_start + datetime.timedelta(days=i)).isoformat()
            if by_date.get(d_str) in (LogStatus.COMPLETED, LogStatus.LOW_CAPACITY):
                week_hits += 1
        if goal.goal_type == GoalType.MILESTONE and goal.milestones:
            done = sum(1 for m in goal.milestones if m.completed)
            pct = round((done / len(goal.milestones)) * 100.0, 1)
            return pct, week_hits
        target = max(1, goal.weekly_target_days)
        pct = round(min(100.0, (week_hits / target) * 100.0), 1)
        return pct, week_hits

    def build_active_cards(
        self, today_date: str, checkin: Optional[CheckInSignal] = None,
    ) -> Tuple[CapacityAssessment, List[GoalCardState]]:
        """Build up to 3 glanceable, capacity-aware Goal Cards for the primary view."""
        assessment = evaluate_capacity(checkin)
        cards: List[GoalCardState] = []
        for goal in self.active_goals()[:MAX_ACTIVE_GOALS]:
            pct, week_hits = self._calculate_progress(goal, today_date)
            by_date = self._log_map(goal.goal_id)
            today_status = by_date.get(today_date, LogStatus.UNLOGGED)
            has_low_step = bool(goal.low_capacity_step_label.strip())
            use_low = assessment.suggest_low_capacity and has_low_step
            rec_step = goal.low_capacity_step_label if use_low else (goal.full_step_label or goal.title)
            cards.append(
                GoalCardState(
                    goal_id=goal.goal_id, title=goal.title, category=goal.category,
                    goal_type=goal.goal_type.value, progress_percent=pct,
                    rhythm_completed_this_week=week_hits,
                    rhythm_target_per_week=goal.weekly_target_days,
                    today_status=today_status.value, recommended_step=rec_step,
                    using_low_capacity=use_low, can_toggle_low_capacity=has_low_step,
                    visual_strip_14d=self.build_visual_strip(goal.goal_id, today_date, days=14),
                )
            )
        return assessment, cards
