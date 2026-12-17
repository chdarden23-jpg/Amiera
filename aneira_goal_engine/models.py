from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional


class GoalType(str, Enum):
    MILESTONE = "milestone"
    RHYTHM = "rhythm"
    BOUNDARY = "boundary"


class GoalStatus(str, Enum):
    ACTIVE = "active"
    SOMEDAY = "someday"
    COMPLETED = "completed"
    ARCHIVED = "archived"


class LogStatus(str, Enum):
    COMPLETED = "completed"
    LOW_CAPACITY = "low_capacity"
    PAUSED = "paused"
    UNLOGGED = "unlogged"


class CapacityMode(str, Enum):
    FULL = "full"
    MODERATE = "moderate"
    LOW_CAPACITY = "low_capacity"
    RESTORATIVE = "restorative"


@dataclass
class MilestoneStep:
    step_id: str
    title: str
    completed: bool = False
    completed_date: Optional[str] = None


@dataclass
class Goal:
    goal_id: str
    title: str
    category: str
    goal_type: GoalType
    status: GoalStatus = GoalStatus.ACTIVE
    linked_routine_ids: List[str] = field(default_factory=list)
    full_step_label: str = ""
    low_capacity_step_label: str = ""
    weekly_target_days: int = 4
    milestones: List[MilestoneStep] = field(default_factory=list)
    created_date: str = ""


@dataclass
class CheckInSignal:
    """Normalized Daily Check-In signal (zero-safe numeric fields)."""
    entry_date: str
    sleep_hours: Optional[float] = None
    energy_level: Optional[float] = None
    stress_level: Optional[float] = None
    clarity_level: Optional[float] = None
    physical_well_being: Any = None
    moods: List[str] = field(default_factory=list)


@dataclass
class DailyGoalLog:
    goal_id: str
    entry_date: str
    status: LogStatus
    source: str = "manual"
    routine_id: Optional[str] = None
    note: str = ""


@dataclass
class RoutineLinkEvent:
    routine_id: str
    entry_date: str
    completed: bool = True
    used_low_capacity: bool = False


@dataclass
class GoalCardState:
    """Glanceable luxury card payload for ANEIRA UI."""
    goal_id: str
    title: str
    category: str
    goal_type: str
    progress_percent: float
    rhythm_completed_this_week: int
    rhythm_target_per_week: int
    today_status: str
    recommended_step: str
    using_low_capacity: bool
    can_toggle_low_capacity: bool
    visual_strip_14d: List[Dict[str, str]]


@dataclass
class PatternInsight:
    code: str
    headline: str
    detail: str
    metric_value: float


@dataclass
class PatternReport:
    window_days: int
    overall_show_up_rate: float
    low_capacity_saves: int
    boundary_protection_rate: Optional[float]
    sleep_correlation: Dict[str, Any]
    stress_friction: Dict[str, Any]
    insights: List[PatternInsight]
