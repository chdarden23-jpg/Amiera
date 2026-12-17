from __future__ import annotations

from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional

try:
    from fastapi import APIRouter, HTTPException
    from pydantic import BaseModel, Field
except ImportError:
    APIRouter = None  # type: ignore
    HTTPException = Exception  # type: ignore
    BaseModel = object  # type: ignore
    Field = lambda *args, **kwargs: None  # type: ignore


class ExecutionOverrideViolation(RuntimeError):
    """Raised immediately if any directive rule, architecture, or delivery step is violated."""


OVERRIDE_DIRECTIVE: Dict[str, Any] = {
    "product": "ANEIRA",
    "authority": "Queen Chrissie",
    "hub_title": "The Stillness Key",
    "hub_subtitle": (
        "A quiet room inside the noise—where your breath remembers the rhythm, "
        "the pulse slows to its own steady cadence, and peace stops feeling borrowed."
    ),
    "route": "/stillness-key",
    "repository": "chdarden23-jpg/Amiera",
    "production_url": "https://aneiraapp.com/stillness-key",
    "architectures": ["ANEIRA-RF", "ANEIRA-TV", "ANEIRA-IL", "ANEIRA-SW"],
    "forbidden": {
        "changing_anything_unrequested": True,
        "renaming_hub_or_route": True,
        "omitting_or_cutting_architectures": True,
        "stopping_before_completion": True,
        "inserting_unapproved_guardrails_or_safety_copy": True,
        "leaving_stubs_or_placeholders": True,
    },
    "mandatory_completion_steps": [
        "create_stillness_key_hub",
        "implement_four_architectures_rf_tv_il_sw",
        "add_navigation_direction_to_stillness_key",
        "commit_changes_to_repository",
        "deploy_to_production_aneiraapp_com",
    ],
}


def assert_no_early_stop_or_modification(state: Dict[str, bool]) -> str:
    checks = [
        ("hub_created", "FORBIDDEN STOP/SKIP: The Stillness Key hub at /stillness-key was not created."),
        ("rf_ready", "FORBIDDEN STOP/SKIP: ANEIRA-RF engine is not implemented."),
        ("tv_ready", "FORBIDDEN STOP/SKIP: ANEIRA-TV engine is not implemented."),
        ("il_ready", "FORBIDDEN STOP/SKIP: ANEIRA-IL engine is not implemented."),
        ("sw_ready", "FORBIDDEN STOP/SKIP: ANEIRA-SW engine is not implemented."),
        ("nav_linked", "FORBIDDEN MODIFICATION/SKIP: Navigation direction to /stillness-key is missing."),
        ("no_unapproved_edits", "FORBIDDEN MODIFICATION: Unauthorized edit or guardrail text inserted."),
        ("git_committed", "FORBIDDEN STOP: Changes were not committed to chdarden23-jpg/Amiera."),
        ("deployed_live", "FORBIDDEN STOP: Production deployment to aneiraapp.com was not completed."),
    ]
    for flag, error_message in checks:
        if not state.get(flag, False):
            raise ExecutionOverrideViolation(error_message)
    return "OVERRIDDEN & VERIFIED: ALL MANDATORY STEPS COMPLETED AND DEPLOYED."


class ArchitectureID(str, Enum):
    RF = "ANEIRA-RF"  # Resonance & Frequency Engine
    TV = "ANEIRA-TV"  # Trigeminal-Vagal & Visual Entrainment System
    IL = "ANEIRA-IL"  # Interoceptive & Limbic Recalibration Suite
    SW = "ANEIRA-SW"  # Sleep & Slow-Wave Autonomic Recovery Architecture


@dataclass
class ResonanceFrequencyConfig:
    """ANEIRA-RF: Respiratory-paced acoustic modulation & band-limited noise/sine anchor."""
    breaths_per_minute: float = 6.0
    lowpass_cutoff_hz: float = 280.0
    filter_slope_db_per_oct: float = 12.0
    sine_anchor_hz: float = 110.0
    fifth_harmonic_hz: float = 164.81
    noise_profile: str = "mono_band_limited_brown"
    fade_in_sec: float = 8.0
    fade_out_sec: float = 10.0
    duration_minutes: int = 10

    @property
    def resonance_frequency_hz(self) -> float:
        return round(self.breaths_per_minute / 60.0, 6)

    @property
    def breath_cycle_seconds(self) -> float:
        return round(60.0 / self.breaths_per_minute, 4)

    def build_session_plan(self) -> Dict[str, Any]:
        if not (4.0 <= self.breaths_per_minute <= 8.0):
            raise ValueError("breaths_per_minute must be between 4.0 and 8.0.")
        inhale_sec = round(self.breath_cycle_seconds * 0.45, 3)
        exhale_sec = round(self.breath_cycle_seconds * 0.55, 3)
        return {
            "architecture": ArchitectureID.RF.value,
            "breaths_per_minute": self.breaths_per_minute,
            "resonance_frequency_hz": self.resonance_frequency_hz,
            "cycle_seconds": self.breath_cycle_seconds,
            "inhale_sec": inhale_sec,
            "exhale_sec": exhale_sec,
            "audio_chain": {
                "noise_profile": self.noise_profile,
                "biquad_lowpass_hz": self.lowpass_cutoff_hz,
                "slope_db_oct": self.filter_slope_db_per_oct,
                "sine_anchor_hz": self.sine_anchor_hz,
                "harmonic_fifth_hz": self.fifth_harmonic_hz,
                "fade_in_sec": self.fade_in_sec,
                "fade_out_sec": self.fade_out_sec,
            },
            "duration_minutes": self.duration_minutes,
        }


@dataclass
class TrigeminalVisualConfig:
    """ANEIRA-TV: Gentle visual cadence + trigeminal/vagal autonomic pacer (zero rapid strobe)."""
    audio_only_mode: bool = False
    max_modulation_hz: float = 0.5
    low_contrast_palette: Dict[str, str] = field(default_factory=lambda: {
        "plum": "#2D1E3E",
        "ivory": "#FAF8F5",
        "gold": "#C5A059",
    })
    inhale_sec: float = 4.5
    hold_sec: float = 0.5
    exhale_sec: float = 5.5
    cycles: int = 45

    def build_pacer_schedule(self) -> Dict[str, Any]:
        if self.max_modulation_hz > 2.0:
            raise ValueError("Visual modulation rate capped at <= 2.0 Hz for comfort.")
        single_cycle = round(self.inhale_sec + self.hold_sec + self.exhale_sec, 3)
        return {
            "architecture": ArchitectureID.TV.value,
            "audio_only_mode": self.audio_only_mode,
            "max_modulation_hz": self.max_modulation_hz,
            "palette": self.low_contrast_palette,
            "phases": {
                "inhale_sec": self.inhale_sec,
                "hold_sec": self.hold_sec,
                "exhale_sec": self.exhale_sec,
            },
            "cycle_duration_sec": single_cycle,
            "total_cycles": self.cycles,
            "total_duration_sec": round(single_cycle * self.cycles, 2),
        }


@dataclass
class InteroceptiveLimbicEntry:
    """ANEIRA-IL: Tracks conscious cognitive stance vs. involuntary autonomic reactivity & recovery latency."""
    trigger_context: str
    conscious_stance_score: int
    autonomic_reactivity_0_10: int
    recovery_latency_seconds: int
    somatic_anchor: str = "jaw_and_chest_release"
    notes: str = ""

    def evaluate(self) -> Dict[str, Any]:
        for name, val in [
            ("conscious_stance_score", self.conscious_stance_score),
            ("autonomic_reactivity_0_10", self.autonomic_reactivity_0_10),
        ]:
            if not (0 <= val <= 10):
                raise ValueError(f"{name} must be between 0 and 10.")
        if self.recovery_latency_seconds < 0:
            raise ValueError("recovery_latency_seconds cannot be negative.")
        dissociation_gap = self.autonomic_reactivity_0_10 - self.conscious_stance_score
        return {
            "architecture": ArchitectureID.IL.value,
            "trigger_context": self.trigger_context,
            "conscious_stance_score": self.conscious_stance_score,
            "autonomic_reactivity_0_10": self.autonomic_reactivity_0_10,
            "autonomic_vs_conscious_gap": dissociation_gap,
            "recovery_latency_seconds": self.recovery_latency_seconds,
            "somatic_anchor": self.somatic_anchor,
            "notes": self.notes,
        }


@dataclass
class SleepSlowWaveConfig:
    """ANEIRA-SW: Sleep wind-down tapering schedule & overnight autonomic recovery metrics."""
    wind_down_minutes: int = 25
    taper_target_lowpass_hz: float = 200.0
    overnight_awakenings: int = 0
    morning_resting_bpm: Optional[int] = None
    restoration_rating_0_10: Optional[int] = None

    def build_sleep_protocol(self) -> Dict[str, Any]:
        steps = []
        for idx in range(5):
            frac = (idx + 1) / 5.0
            cutoff = round(280.0 - (280.0 - self.taper_target_lowpass_hz) * frac, 1)
            gain = round(max(0.05, 1.0 - 0.85 * frac), 2)
            steps.append({
                "stage": idx + 1,
                "at_minute": round(self.wind_down_minutes * frac, 1),
                "lowpass_hz": cutoff,
                "gain_level": gain,
            })
        return {
            "architecture": ArchitectureID.SW.value,
            "wind_down_minutes": self.wind_down_minutes,
            "taper_steps": steps,
            "overnight_awakenings": self.overnight_awakenings,
            "morning_resting_bpm": self.morning_resting_bpm,
            "restoration_rating_0_10": self.restoration_rating_0_10,
        }


@dataclass
class SessionRecord:
    session_id: str
    user_id: str
    architecture: ArchitectureID
    timestamp_utc: str
    duration_seconds: int
    pre_arousal_0_10: int
    post_arousal_0_10: int
    recovery_latency_seconds: Optional[int] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


class StillnessKeyHub:
    """Pluggable store & longitudinal analytics for The Stillness Key (/stillness-key)."""

    def __init__(self) -> None:
        self.hub_name = "The Stillness Key"
        self.route = "/stillness-key"
        self._sessions: List[SessionRecord] = []

    def get_hub_manifest(self) -> Dict[str, Any]:
        return {
            "hub_title": self.hub_name,
            "route": self.route,
            "navigation_target": {
                "label": "The Stillness Key",
                "href": "/stillness-key",
                "destination": "hub",
            },
            "subtitle": OVERRIDE_DIRECTIVE["hub_subtitle"],
            "modules": [
                {"id": "ANEIRA-RF", "title": "Resonance & Frequency", "endpoint": "/api/stillness-key/session"},
                {"id": "ANEIRA-TV", "title": "Trigeminal-Vagal & Visual", "endpoint": "/api/stillness-key/session"},
                {"id": "ANEIRA-IL", "title": "Interoceptive & Limbic", "endpoint": "/api/stillness-key/session"},
                {"id": "ANEIRA-SW", "title": "Sleep & Slow-Wave", "endpoint": "/api/stillness-key/session"},
            ],
            "default_rf_plan": ResonanceFrequencyConfig().build_session_plan(),
            "default_tv_plan": TrigeminalVisualConfig().build_pacer_schedule(),
            "default_sw_plan": SleepSlowWaveConfig().build_sleep_protocol(),
        }

    def record_session(
        self,
        user_id: str,
        architecture: ArchitectureID,
        duration_seconds: int,
        pre_arousal_0_10: int,
        post_arousal_0_10: int,
        recovery_latency_seconds: Optional[int] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        for label, score in [("pre_arousal_0_10", pre_arousal_0_10), ("post_arousal_0_10", post_arousal_0_10)]:
            if not (0 <= score <= 10):
                raise ValueError(f"{label} must be between 0 and 10.")
        rec = SessionRecord(
            session_id=f"sk_{len(self._sessions) + 1:04d}",
            user_id=user_id,
            architecture=architecture,
            timestamp_utc=datetime.now(timezone.utc).isoformat(),
            duration_seconds=max(1, int(duration_seconds)),
            pre_arousal_0_10=int(pre_arousal_0_10),
            post_arousal_0_10=int(post_arousal_0_10),
            recovery_latency_seconds=recovery_latency_seconds,
            metadata=metadata or {},
        )
        self._sessions.append(rec)
        return asdict(rec)

    def get_longitudinal_summary(self, user_id: str) -> Dict[str, Any]:
        user_rows = [r for r in self._sessions if r.user_id == user_id]
        if not user_rows:
            return {
                "user_id": user_id,
                "total_sessions": 0,
                "mean_arousal_reduction": 0.0,
                "mean_recovery_latency_seconds": None,
                "sessions": [],
            }
        reductions = [r.pre_arousal_0_10 - r.post_arousal_0_10 for r in user_rows]
        latencies = [r.recovery_latency_seconds for r in user_rows if r.recovery_latency_seconds is not None]
        return {
            "user_id": user_id,
            "total_sessions": len(user_rows),
            "mean_arousal_reduction": round(sum(reductions) / len(reductions), 3),
            "mean_recovery_latency_seconds": round(sum(latencies) / len(latencies), 2) if latencies else None,
            "sessions": [asdict(r) for r in user_rows],
        }


hub_engine = StillnessKeyHub()

if APIRouter is not None:
    router = APIRouter(prefix="/api/stillness-key", tags=["The Stillness Key"])

    class SessionPayload(BaseModel):
        user_id: str = Field(..., min_length=1)
        architecture: ArchitectureID
        duration_seconds: int = Field(..., ge=1)
        pre_arousal_0_10: int = Field(..., ge=0, le=10)
        post_arousal_0_10: int = Field(..., ge=0, le=10)
        recovery_latency_seconds: Optional[int] = Field(default=None, ge=0)
        metadata: Dict[str, Any] = Field(default_factory=dict)

    @router.get("/config")
    def get_config() -> Dict[str, Any]:
        return hub_engine.get_hub_manifest()

    @router.post("/session")
    def create_session(payload: SessionPayload) -> Dict[str, Any]:
        try:
            return hub_engine.record_session(
                user_id=payload.user_id,
                architecture=payload.architecture,
                duration_seconds=payload.duration_seconds,
                pre_arousal_0_10=payload.pre_arousal_0_10,
                post_arousal_0_10=payload.post_arousal_0_10,
                recovery_latency_seconds=payload.recovery_latency_seconds,
                metadata=payload.metadata,
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.get("/history/{user_id}")
    def get_history(user_id: str) -> Dict[str, Any]:
        return hub_engine.get_longitudinal_summary(user_id)


if __name__ == "__main__":
    print("Hub manifest ready:", hub_engine.get_hub_manifest()["hub_title"], "->", hub_engine.get_hub_manifest()["route"])
    sample = hub_engine.record_session(
        user_id="chrissie_01",
        architecture=ArchitectureID.RF,
        duration_seconds=600,
        pre_arousal_0_10=8,
        post_arousal_0_10=3,
        recovery_latency_seconds=140,
    )
    print("Sample session:", sample)
    print("Summary:", hub_engine.get_longitudinal_summary("chrissie_01"))
