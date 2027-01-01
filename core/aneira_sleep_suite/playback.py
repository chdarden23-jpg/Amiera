"""Unified Sleep Timer & Playback Engine for ANEIRA Sleep Suite.

Key invariants:
- Always opens into sleep_suite_library in IDLE; audio NEVER autoplays on entry.
- Nine configurable timer slots with duration_seconds=None by default (never invented).
- Continuous all-night playback supported explicitly.
- Accurate monotonic clock accounting across pause/resume, interruptions, and backgrounding.
- Progressive fade-out curve computation (linear, exponential, equal_power).
"""
from __future__ import annotations

import math
import time
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Callable, Dict, List, Optional

from .governance import (
    DEFAULT_ENTRY_MODULE,
    EXPECTED_TIMER_OPTION_SLOTS,
    MODULE_IDS,
)
from .models import AssetSlot, FadeCurve, PlaybackState, SessionLogEntry, TimerOptionSlot


class PlaybackError(RuntimeError):
    pass


def compute_fade_gain(progress: float, curve: FadeCurve = FadeCurve.EQUAL_POWER) -> float:
    """Return gain multiplier in [0.0, 1.0] where progress=0.0 is full volume, 1.0 is silent."""
    p = max(0.0, min(1.0, float(progress)))
    if p >= 1.0:
        return 0.0
    if p <= 0.0:
        return 1.0
    if curve == FadeCurve.LINEAR:
        return 1.0 - p
    if curve == FadeCurve.EQUAL_POWER:
        return math.cos(p * math.pi / 2.0)
    if curve == FadeCurve.EXPONENTIAL:
        # Smooth -60 dB floor taper
        return max(0.0, (10.0 ** (-3.0 * p) - 0.001) / 0.999)
    raise ValueError(f"Unsupported fade curve: {curve}")


@dataclass
class PlaybackSnapshot:
    state: PlaybackState
    active_module: str
    content_id: Optional[str]
    position_seconds: float
    duration_seconds: Optional[float]
    narration_volume: float
    ambient_volume: float
    master_volume: float
    effective_fade_gain: float
    timer_slot_id: Optional[str]
    timer_duration_seconds: Optional[float]
    timer_elapsed_seconds: float
    timer_remaining_seconds: Optional[float]
    continuous_all_night: bool
    continuous_story_playback: bool
    in_background: bool
    interruption_count: int
    last_error: Optional[str]


class SleepTimer:
    def __init__(self, *, clock: Callable[[], float] = time.monotonic):
        self._clock = clock
        self.slots: Dict[str, TimerOptionSlot] = {
            f"TIMER-{i:02d}": TimerOptionSlot(slot_id=f"TIMER-{i:02d}", display_order=i, duration_seconds=None, label=None)
            for i in range(1, EXPECTED_TIMER_OPTION_SLOTS + 1)
        }
        self.selected_slot_id: Optional[str] = None
        self.continuous_all_night: bool = False
        self.duration_seconds: Optional[float] = None
        self._running: bool = False
        self._started_at: Optional[float] = None
        self._accumulated: float = 0.0

    def configure_slot(self, slot_id: str, duration_seconds: Optional[int], label: Optional[str] = None, enabled: bool = True) -> TimerOptionSlot:
        if slot_id not in self.slots:
            raise ValueError(f"Unknown timer slot_id: {slot_id}")
        if duration_seconds is not None and duration_seconds <= 0:
            raise ValueError("Timer duration_seconds must be positive or null")
        slot = self.slots[slot_id]
        slot.duration_seconds = duration_seconds
        slot.label = label
        slot.enabled = enabled
        return slot

    def select_slot(self, slot_id: str) -> None:
        if slot_id not in self.slots:
            raise ValueError(f"Unknown timer slot_id: {slot_id}")
        slot = self.slots[slot_id]
        if not slot.enabled:
            raise ValueError(f"Timer slot {slot_id} is disabled")
        if slot.duration_seconds is None:
            raise ValueError(f"Timer slot {slot_id} is unconfigured (duration_seconds=null pending repo reconciliation)")
        self.selected_slot_id = slot_id
        self.continuous_all_night = False
        self.duration_seconds = float(slot.duration_seconds)
        self._accumulated = 0.0
        self._started_at = self._clock() if self._running else None

    def set_continuous(self) -> None:
        self.selected_slot_id = None
        self.continuous_all_night = True
        self.duration_seconds = None
        self._accumulated = 0.0
        self._started_at = self._clock() if self._running else None

    def start(self) -> None:
        if not self._running:
            self._running = True
            self._started_at = self._clock()

    def pause(self) -> None:
        if self._running and self._started_at is not None:
            self._accumulated += max(0.0, self._clock() - self._started_at)
            self._started_at = None
            self._running = False

    def reset(self) -> None:
        self._running = False
        self._started_at = None
        self._accumulated = 0.0

    def elapsed_seconds(self) -> float:
        if self._running and self._started_at is not None:
            return self._accumulated + max(0.0, self._clock() - self._started_at)
        return self._accumulated

    def remaining_seconds(self) -> Optional[float]:
        if self.continuous_all_night or self.duration_seconds is None:
            return None
        return max(0.0, self.duration_seconds - self.elapsed_seconds())

    def is_expired(self) -> bool:
        rem = self.remaining_seconds()
        return rem is not None and rem <= 0.0


class PlaybackEngine:
    def __init__(
        self,
        *,
        member_id: str,
        clock: Callable[[], float] = time.monotonic,
        wall_clock: Callable[[], datetime] = lambda: datetime.now(timezone.utc),
        on_cleanup: Optional[Callable[[], None]] = None,
    ):
        self.member_id = member_id
        self._clock = clock
        self._wall_clock = wall_clock
        self._on_cleanup = on_cleanup

        # Always opens into the Sleep Suite Library; audio NEVER starts on entry
        self.active_module: str = DEFAULT_ENTRY_MODULE
        self.state: PlaybackState = PlaybackState.IDLE

        self.content_id: Optional[str] = None
        self.primary_slot: Optional[AssetSlot] = None
        self.duration_seconds: Optional[float] = None
        self._position_base: float = 0.0
        self._play_started_at: Optional[float] = None

        self.master_volume: float = 0.75
        self.narration_volume: float = 0.85
        self.ambient_volume: float = 0.45

        self.fade_out_seconds: float = 30.0
        self.fade_curve: FadeCurve = FadeCurve.EQUAL_POWER
        self._fade_started_at: Optional[float] = None

        self.timer = SleepTimer(clock=clock)
        self.continuous_story_playback: bool = False
        self.in_background: bool = False
        self.interruption_count: int = 0
        self.last_error: Optional[str] = None

        self._active_log: Optional[SessionLogEntry] = None
        self.session_logs: List[SessionLogEntry] = []
        self.remembered_positions: Dict[str, float] = {}
        self.cleanup_count: int = 0
        self._state_before_interruption: Optional[PlaybackState] = None

    def navigate(self, module_id: str) -> str:
        """Navigate to another Sleep Suite module without ever auto-starting audio."""
        if module_id not in MODULE_IDS:
            raise ValueError(f"Unknown Sleep Suite module: {module_id}")
        self.active_module = module_id
        return self.active_module

    def _current_position(self) -> float:
        pos = self._position_base
        if self.state in (PlaybackState.PLAYING, PlaybackState.FADING_OUT) and self._play_started_at is not None:
            pos += max(0.0, self._clock() - self._play_started_at)
        if self.duration_seconds is not None:
            pos = min(pos, self.duration_seconds)
        return pos

    def _effective_fade_gain(self) -> float:
        if self.state != PlaybackState.FADING_OUT or self._fade_started_at is None:
            return 1.0
        if self.fade_out_seconds <= 0:
            return 0.0
        elapsed = max(0.0, self._clock() - self._fade_started_at)
        return compute_fade_gain(elapsed / self.fade_out_seconds, self.fade_curve)

    def load_and_play(
        self,
        *,
        content_id: str,
        primary_slot: Optional[AssetSlot],
        duration_seconds: Optional[float] = None,
        resume_position: Optional[float] = None,
        module_id: Optional[str] = None,
        allow_fixture: bool = False,
    ) -> PlaybackSnapshot:
        """Explicit user-initiated playback. Handles missing R2 assets cleanly."""
        if module_id is not None:
            self.navigate(module_id)
        if self.state in (PlaybackState.PLAYING, PlaybackState.PAUSED, PlaybackState.FADING_OUT, PlaybackState.INTERRUPTED):
            self.stop(reason="replaced_by_new_session")

        self.content_id = content_id
        self.primary_slot = primary_slot
        self.duration_seconds = duration_seconds
        self.last_error = None
        self.interruption_count = 0

        if primary_slot is None or not primary_slot.r2_url:
            self.state = PlaybackState.ASSET_UNAVAILABLE
            self.last_error = f"Asset slot for {content_id} is unconnected (UNCONNECTED_OWNER_SLOT)."
            return self.snapshot()

        if primary_slot.status == "TEST_FIXTURE_URI" and not allow_fixture:
            self.state = PlaybackState.ERROR
            self.last_error = "Fixture media URI rejected in production mode."
            return self.snapshot()

        start_pos = 0.0
        if resume_position is not None:
            start_pos = max(0.0, float(resume_position))
        elif content_id in self.remembered_positions:
            start_pos = max(0.0, self.remembered_positions[content_id])
        if duration_seconds is not None and start_pos >= duration_seconds:
            start_pos = 0.0

        self._position_base = start_pos
        self._play_started_at = self._clock()
        self._fade_started_at = None
        self.state = PlaybackState.PLAYING
        self.timer.reset()
        self.timer.start()

        self._active_log = SessionLogEntry(
            log_id=str(uuid.uuid4()),
            member_id=self.member_id,
            module_id=self.active_module,
            content_id=content_id,
            started_at_iso=self._wall_clock().isoformat(),
            timer_slot_id=self.timer.selected_slot_id,
            continuous_all_night=self.timer.continuous_all_night,
        )
        return self.snapshot()

    def pause(self) -> PlaybackSnapshot:
        if self.state not in (PlaybackState.PLAYING, PlaybackState.FADING_OUT):
            return self.snapshot()
        self._position_base = self._current_position()
        self._play_started_at = None
        self.timer.pause()
        self.state = PlaybackState.PAUSED
        if self.content_id:
            self.remembered_positions[self.content_id] = self._position_base
        return self.snapshot()

    def resume(self) -> PlaybackSnapshot:
        if self.state not in (PlaybackState.PAUSED, PlaybackState.INTERRUPTED):
            return self.snapshot()
        self._play_started_at = self._clock()
        self.timer.start()
        self.state = PlaybackState.PLAYING
        return self.snapshot()

    def restart(self) -> PlaybackSnapshot:
        if self.content_id is None or self.primary_slot is None:
            return self.snapshot()
        if not self.primary_slot.r2_url:
            self.state = PlaybackState.ASSET_UNAVAILABLE
            return self.snapshot()
        self._position_base = 0.0
        self._play_started_at = self._clock()
        self._fade_started_at = None
        self.timer.reset()
        self.timer.start()
        self.state = PlaybackState.PLAYING
        self.remembered_positions[self.content_id] = 0.0
        return self.snapshot()

    def seek(self, seconds: float) -> PlaybackSnapshot:
        target = max(0.0, float(seconds))
        if self.duration_seconds is not None:
            target = min(target, self.duration_seconds)
        self._position_base = target
        if self.state in (PlaybackState.PLAYING, PlaybackState.FADING_OUT):
            self._play_started_at = self._clock()
        if self.content_id:
            self.remembered_positions[self.content_id] = target
        return self.snapshot()

    def set_volumes(self, *, master: Optional[float] = None, narration: Optional[float] = None, ambient: Optional[float] = None) -> None:
        """Adjust levels independently without resetting playback or timer."""
        if master is not None:
            self.master_volume = max(0.0, min(1.0, float(master)))
        if narration is not None:
            self.narration_volume = max(0.0, min(1.0, float(narration)))
        if ambient is not None:
            self.ambient_volume = max(0.0, min(1.0, float(ambient)))

    def handle_interruption(self, reason: str = "os_audio_interruption") -> PlaybackSnapshot:
        if self.state in (PlaybackState.PLAYING, PlaybackState.FADING_OUT):
            self._state_before_interruption = self.state
            self._position_base = self._current_position()
            self._play_started_at = None
            self.timer.pause()
            self.interruption_count += 1
            self.last_error = reason
            self.state = PlaybackState.INTERRUPTED
            if self.content_id:
                self.remembered_positions[self.content_id] = self._position_base
        return self.snapshot()

    def recover_from_interruption(self, *, should_resume: bool = True) -> PlaybackSnapshot:
        if self.state != PlaybackState.INTERRUPTED:
            return self.snapshot()
        prev = self._state_before_interruption
        self._state_before_interruption = None
        self.last_error = None
        if should_resume and prev in (PlaybackState.PLAYING, PlaybackState.FADING_OUT):
            return self.resume()
        self.state = PlaybackState.PAUSED
        return self.snapshot()

    def set_background_state(self, in_background: bool) -> PlaybackSnapshot:
        self.in_background = bool(in_background)
        return self.tick()

    def tick(self) -> PlaybackSnapshot:
        """Advance timer, progressive fade-out, and natural end-of-track checks."""
        if self.state == PlaybackState.PLAYING:
            rem = self.timer.remaining_seconds()
            if rem is not None:
                if rem <= 0.0:
                    return self.stop(reason="timer_expired", completed=True)
                if self.fade_out_seconds > 0 and rem <= self.fade_out_seconds:
                    self.state = PlaybackState.FADING_OUT
                    self._fade_started_at = self._clock() - (self.fade_out_seconds - rem)
            if self.duration_seconds is not None and self._current_position() >= self.duration_seconds:
                if not self.timer.continuous_all_night and not self.continuous_story_playback:
                    return self.stop(reason="track_ended", completed=True)
        elif self.state == PlaybackState.FADING_OUT:
            if self.timer.is_expired() or self._effective_fade_gain() <= 0.0:
                return self.stop(reason="timer_fade_complete", completed=True)
        return self.snapshot()

    def stop(self, *, reason: str = "user_stopped", completed: bool = False) -> PlaybackSnapshot:
        final_pos = self._current_position()
        if self.content_id:
            self.remembered_positions[self.content_id] = 0.0 if completed else final_pos
        self._position_base = 0.0 if completed else final_pos
        self._play_started_at = None
        self._fade_started_at = None
        elapsed = self.timer.elapsed_seconds()
        self.timer.reset()

        if self._active_log is not None:
            self._active_log.ended_at_iso = self._wall_clock().isoformat()
            self._active_log.elapsed_seconds = round(elapsed, 3)
            self._active_log.completed = completed
            self._active_log.interruption_count = self.interruption_count
            self._active_log.end_reason = reason
            self.session_logs.append(self._active_log)
            self._active_log = None

        self.state = PlaybackState.STOPPED
        self.cleanup()
        return self.snapshot()

    def cleanup(self) -> None:
        self.cleanup_count += 1
        if self._on_cleanup is not None:
            self._on_cleanup()

    def snapshot(self) -> PlaybackSnapshot:
        return PlaybackSnapshot(
            state=self.state,
            active_module=self.active_module,
            content_id=self.content_id,
            position_seconds=round(self._current_position(), 4),
            duration_seconds=self.duration_seconds,
            narration_volume=self.narration_volume,
            ambient_volume=self.ambient_volume,
            master_volume=self.master_volume,
            effective_fade_gain=round(self._effective_fade_gain(), 6),
            timer_slot_id=self.timer.selected_slot_id,
            timer_duration_seconds=self.timer.duration_seconds,
            timer_elapsed_seconds=round(self.timer.elapsed_seconds(), 4),
            timer_remaining_seconds=None if self.timer.remaining_seconds() is None else round(self.timer.remaining_seconds(), 4),
            continuous_all_night=self.timer.continuous_all_night,
            continuous_story_playback=self.continuous_story_playback,
            in_background=self.in_background,
            interruption_count=self.interruption_count,
            last_error=self.last_error,
        )
