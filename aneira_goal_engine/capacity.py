from __future__ import annotations
from dataclasses import dataclass
from typing import Optional
from .models import CapacityMode, CheckInSignal

STRAIN_KEYWORDS = (
    "tired", "exhausted", "drained", "sore", "ache", "pain", "tense",
    "tight", "heavy", "fatigue", "overwhelmed", "anxious", "stressed",
)


@dataclass
class CapacityAssessment:
    capacity_score: float
    mode: CapacityMode
    suggest_low_capacity: bool
    suggest_guilt_free_pause: bool
    rationale: str


def _clamp(val: float, lo: float = 0.0, hi: float = 100.0) -> float:
    return max(lo, min(hi, val))


def evaluate_capacity(signal: Optional[CheckInSignal]) -> CapacityAssessment:
    """
    Zero-safe multivariable capacity scoring from Daily Check-In signals.
    Preserves valid 0 / 0.0 values (never drops zero via truthiness).
    """
    if signal is None:
        return CapacityAssessment(
            capacity_score=70.0,
            mode=CapacityMode.FULL,
            suggest_low_capacity=False,
            suggest_guilt_free_pause=False,
            rationale="No check-in logged yet today; defaulting to standard step.",
        )
    weighted_sum = 0.0
    total_weight = 0.0
    if signal.sleep_hours is not None:
        sleep_score = _clamp(((signal.sleep_hours - 3.5) / 4.0) * 85.0 + 15.0)
        weighted_sum += sleep_score * 0.30
        total_weight += 0.30
    if signal.energy_level is not None:
        energy_score = _clamp(signal.energy_level * 10.0)
        weighted_sum += energy_score * 0.30
        total_weight += 0.30
    if signal.stress_level is not None:
        stress_score = _clamp((10.0 - signal.stress_level) * 10.0)
        weighted_sum += stress_score * 0.25
        total_weight += 0.25
    if signal.clarity_level is not None:
        clarity_score = _clamp(signal.clarity_level * 10.0)
        weighted_sum += clarity_score * 0.15
        total_weight += 0.15
    score = (weighted_sum / total_weight) if total_weight > 0 else 70.0
    if isinstance(signal.physical_well_being, (int, float)):
        if signal.physical_well_being <= 3.0:
            score -= 12.0
    elif isinstance(signal.physical_well_being, str):
        low_phys = signal.physical_well_being.lower()
        if any(w in low_phys for w in STRAIN_KEYWORDS):
            score -= 10.0
    score = round(_clamp(score), 1)
    if score < 35.0:
        return CapacityAssessment(
            capacity_score=score, mode=CapacityMode.RESTORATIVE,
            suggest_low_capacity=True, suggest_guilt_free_pause=True,
            rationale="Low rest or high load detected; low-capacity step or guilt-free pause recommended.",
        )
    if score < 58.0:
        return CapacityAssessment(
            capacity_score=score, mode=CapacityMode.LOW_CAPACITY,
            suggest_low_capacity=True, suggest_guilt_free_pause=False,
            rationale="Moderate-to-low capacity today; surfacing your low-capacity step to protect momentum.",
        )
    if score < 76.0:
        return CapacityAssessment(
            capacity_score=score, mode=CapacityMode.MODERATE,
            suggest_low_capacity=False, suggest_guilt_free_pause=False,
            rationale="Steady capacity today; standard step ready with low-capacity toggle available.",
        )
    return CapacityAssessment(
        capacity_score=score, mode=CapacityMode.FULL,
        suggest_low_capacity=False, suggest_guilt_free_pause=False,
        rationale="Strong capacity today; aligned for full goal execution.",
    )
