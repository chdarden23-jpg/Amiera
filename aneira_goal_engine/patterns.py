from __future__ import annotations
from typing import Dict, List, Optional
from .models import (
    CheckInSignal, DailyGoalLog, Goal, GoalType, LogStatus, PatternInsight, PatternReport,
)


def generate_pattern_report(
    goals: List[Goal], logs: List[DailyGoalLog], checkins: List[CheckInSignal], window_days: int = 30,
) -> PatternReport:
    """
    Cross-references Daily Goal Logs against Daily Check-In signals to produce
    high-signal behavioral insights for ANEIRA's Pattern Report.
    """
    goal_by_id: Dict[str, Goal] = {g.goal_id: g for g in goals}
    checkin_by_date: Dict[str, CheckInSignal] = {c.entry_date[:10]: c for c in checkins}

    show_up_statuses = (LogStatus.COMPLETED, LogStatus.LOW_CAPACITY)
    active_logs = [lg for lg in logs if lg.status != LogStatus.PAUSED]
    show_ups = [lg for lg in active_logs if lg.status in show_up_statuses]
    low_cap_saves = sum(1 for lg in logs if lg.status == LogStatus.LOW_CAPACITY)

    overall_rate = round((len(show_ups) / len(active_logs)) * 100.0, 1) if active_logs else 0.0

    boundary_logs = [
        lg for lg in active_logs
        if lg.goal_id in goal_by_id and goal_by_id[lg.goal_id].goal_type == GoalType.BOUNDARY
    ]
    boundary_rate: Optional[float] = None
    if boundary_logs:
        b_hits = sum(1 for lg in boundary_logs if lg.status in show_up_statuses)
        boundary_rate = round((b_hits / len(boundary_logs)) * 100.0, 1)

    high_sleep_total = high_sleep_hits = 0
    low_sleep_total = low_sleep_hits = 0
    for lg in active_logs:
        ci = checkin_by_date.get(lg.entry_date[:10])
        if ci and ci.sleep_hours is not None:
            if ci.sleep_hours >= 6.5:
                high_sleep_total += 1
                if lg.status in show_up_statuses:
                    high_sleep_hits += 1
            else:
                low_sleep_total += 1
                if lg.status in show_up_statuses:
                    low_sleep_hits += 1

    high_sleep_rate = round((high_sleep_hits / high_sleep_total) * 100.0, 1) if high_sleep_total else None
    low_sleep_rate = round((low_sleep_hits / low_sleep_total) * 100.0, 1) if low_sleep_total else None

    high_stress_total = high_stress_hits = high_stress_low_cap = 0
    for lg in active_logs:
        ci = checkin_by_date.get(lg.entry_date[:10])
        if ci and ci.stress_level is not None and ci.stress_level >= 7.0:
            high_stress_total += 1
            if lg.status in show_up_statuses:
                high_stress_hits += 1
            if lg.status == LogStatus.LOW_CAPACITY:
                high_stress_low_cap += 1

    high_stress_rate = round((high_stress_hits / high_stress_total) * 100.0, 1) if high_stress_total else None

    insights: List[PatternInsight] = []
    if high_sleep_rate is not None and low_sleep_rate is not None and high_sleep_rate > low_sleep_rate:
        diff = round(high_sleep_rate - low_sleep_rate, 1)
        insights.append(
            PatternInsight(
                code="sleep_momentum_lift",
                headline=f"Rested days lift your goal follow-through by {diff}%.",
                detail=f"You showed up {high_sleep_rate}% of the time with 6.5+ hours of sleep vs. {low_sleep_rate}% on shorter rest.",
                metric_value=diff,
            )
        )

    if low_cap_saves > 0:
        insights.append(
            PatternInsight(
                code="low_capacity_resilience",
                headline=f"Your Low-Capacity steps kept momentum alive {low_cap_saves} times.",
                detail="Scaling down instead of quitting protected your consistency on heavier days.",
                metric_value=float(low_cap_saves),
            )
        )

    if boundary_rate is not None:
        insights.append(
            PatternInsight(
                code="boundary_protection",
                headline=f"You protected your active boundaries {boundary_rate}% of logged days.",
                detail="Every boundary honored reinforces emotional steadiness and self-trust.",
                metric_value=boundary_rate,
            )
        )

    return PatternReport(
        window_days=window_days,
        overall_show_up_rate=overall_rate,
        low_capacity_saves=low_cap_saves,
        boundary_protection_rate=boundary_rate,
        sleep_correlation={
            "gte_6_5h_rate": high_sleep_rate,
            "lt_6_5h_rate": low_sleep_rate,
            "sample_high": high_sleep_total,
            "sample_low": low_sleep_total,
        },
        stress_friction={
            "high_stress_show_up_rate": high_stress_rate,
            "high_stress_low_capacity_wins": high_stress_low_cap,
            "sample_high_stress": high_stress_total,
        },
        insights=insights,
    )
