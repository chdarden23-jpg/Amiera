"""Executable self-verification suite: run `python3 -m aneira_goal_engine.verify`."""
from __future__ import annotations
from .capacity import evaluate_capacity
from .engine import AneiraGoalEngine, MAX_ACTIVE_GOALS
from .models import (
    CapacityMode, CheckInSignal, Goal, GoalStatus, GoalType, LogStatus,
    MilestoneStep, RoutineLinkEvent,
)
from .patterns import generate_pattern_report


def run_all_checks() -> None:
    # 1. Zero-safe capacity evaluation (energy=0, sleep=4.5, stress=8)
    low_ci = CheckInSignal(
        entry_date="2026-12-16", sleep_hours=4.5, energy_level=0.0,
        stress_level=8.0, clarity_level=3.0, physical_well_being="tight shoulders",
    )
    cap = evaluate_capacity(low_ci)
    assert cap.mode in (CapacityMode.RESTORATIVE, CapacityMode.LOW_CAPACITY), cap
    assert cap.suggest_low_capacity is True

    # 2. Active Focus Cap (max 3 active goals; 4th routes to SOMEDAY)
    engine = AneiraGoalEngine()
    g1 = Goal("g1", "Build Emergency Reserve", "Finance", GoalType.MILESTONE,
              full_step_label="Transfer $100", low_capacity_step_label="Review balances for 2 min",
              milestones=[MilestoneStep("m1", "Open HYSA", True), MilestoneStep("m2", "First $500", False)])
    g2 = Goal("g2", "Evening Nervous System Reset", "Wellness", GoalType.RHYTHM,
              linked_routine_ids=["rt_evening"], full_step_label="20-min wind-down",
              low_capacity_step_label="3-min breathing bubble", weekly_target_days=4)
    g3 = Goal("g3", "Protect No-Contact Boundary", "Boundaries", GoalType.BOUNDARY,
              full_step_label="Zero check-ins or replies", low_capacity_step_label="Mute & step away",
              weekly_target_days=7)
    g4 = Goal("g4", "Extra Overflow Goal", "Growth", GoalType.RHYTHM)

    for g in (g1, g2, g3):
        _, _ = engine.add_goal(g)
    overflow, _ = engine.add_goal(g4)
    assert len(engine.active_goals()) == MAX_ACTIVE_GOALS
    assert overflow.status == GoalStatus.SOMEDAY

    # 3. One-Tap Routine-to-Goal Sync (no double logging)
    synced = engine.sync_routine_completion(
        RoutineLinkEvent(routine_id="rt_evening", entry_date="2026-12-16", completed=True, used_low_capacity=True)
    )
    assert len(synced) == 1 and synced[0].goal_id == "g2" and synced[0].status == LogStatus.LOW_CAPACITY

    # 4. Glanceable Cards + Low-Capacity auto-surfacing + 14-day 3-state strip
    _, cards = engine.build_active_cards("2026-12-16", checkin=low_ci)
    assert len(cards) == 3
    g2_card = [c for c in cards if c.goal_id == "g2"][0]
    assert g2_card.using_low_capacity is True
    assert len(g2_card.visual_strip_14d) == 14
    assert g2_card.visual_strip_14d[-1]["tone"] == "ivory_plum"

    # 5. Cross-Tool Pattern Report (sleep lift + low-capacity saves + boundary rate)
    engine.log_goal_day("g3", "2026-12-15", LogStatus.COMPLETED)
    engine.log_goal_day("g2", "2026-12-15", LogStatus.COMPLETED)
    high_ci = CheckInSignal(entry_date="2026-12-15", sleep_hours=8.0, energy_level=8.0)
    report = generate_pattern_report(list(engine.goals.values()), engine.logs, [high_ci, low_ci])
    assert report.low_capacity_saves == 1
    assert report.boundary_protection_rate == 100.0
    assert report.sleep_correlation["gte_6_5h_rate"] == 100.0

    print("ANEIRA_GOAL_ENGINE_VERIFY=PASS (all 5 intelligence & regression suites passed)")


if __name__ == "__main__":
    run_all_checks()
