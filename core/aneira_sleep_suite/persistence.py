"""Persistence port and reference adapters for ANEIRA Sleep Suite.

Does NOT create a competing authentication system or production database.
Atlas binds ANEIRA's existing PostgreSQL/SQLite database to SleepSuitePersistencePort.
"""
from __future__ import annotations

import copy
import json
from dataclasses import asdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Protocol

from .models import (
    AdaptiveWarmthConfig,
    AudioPreferences,
    DisplayMode,
    DisplayPreferences,
    FadeCurve,
    MemberSleepProfile,
    MixerChannelConfig,
    NoiseColor,
    ProceduralEffectConfig,
    SavedMix,
    SessionLogEntry,
)


class SleepSuitePersistencePort(Protocol):
    def get_profile(self, member_id: str) -> MemberSleepProfile: ...
    def save_profile(self, profile: MemberSleepProfile) -> None: ...
    def append_session_log(self, entry: SessionLogEntry) -> None: ...
    def list_session_logs(self, member_id: str, *, limit: int = 100) -> List[SessionLogEntry]: ...


class InMemoryPersistenceAdapter:
    """Thread-unsafe reference adapter for unit tests and local integration harnesses."""
    def __init__(self) -> None:
        self._profiles: Dict[str, MemberSleepProfile] = {}
        self._logs: Dict[str, List[SessionLogEntry]] = {}

    def get_profile(self, member_id: str) -> MemberSleepProfile:
        if member_id not in self._profiles:
            self._profiles[member_id] = MemberSleepProfile(member_id=member_id)
        return copy.deepcopy(self._profiles[member_id])

    def save_profile(self, profile: MemberSleepProfile) -> None:
        self._profiles[profile.member_id] = copy.deepcopy(profile)

    def append_session_log(self, entry: SessionLogEntry) -> None:
        self._logs.setdefault(entry.member_id, []).append(copy.deepcopy(entry))

    def list_session_logs(self, member_id: str, *, limit: int = 100) -> List[SessionLogEntry]:
        return copy.deepcopy(self._logs.get(member_id, [])[-limit:])


def serialize_profile(profile: MemberSleepProfile) -> Dict[str, Any]:
    return asdict(profile)


def deserialize_profile(data: Dict[str, Any]) -> MemberSleepProfile:
    dp_raw = data.get("display_preferences", {})
    ap_raw = data.get("audio_preferences", {})
    mixes: Dict[str, SavedMix] = {}
    for mid, m_raw in data.get("saved_mixes", {}).items():
        chans = []
        for c_raw in m_raw.get("channels", []):
            w = AdaptiveWarmthConfig(**c_raw.get("warmth", {}))
            e = ProceduralEffectConfig(**c_raw.get("effects", {}))
            chans.append(
                MixerChannelConfig(
                    channel_index=c_raw["channel_index"],
                    channel_id=c_raw["channel_id"],
                    primary_stem_id=c_raw.get("primary_stem_id"),
                    secondary_stem_id=c_raw.get("secondary_stem_id"),
                    crossfade_balance=c_raw.get("crossfade_balance", 0.0),
                    volume=c_raw.get("volume", 0.5),
                    muted=c_raw.get("muted", False),
                    masking_enabled=c_raw.get("masking_enabled", False),
                    noise_color=NoiseColor(c_raw.get("noise_color", "none")),
                    noise_level=c_raw.get("noise_level", 0.0),
                    loop_seamless=c_raw.get("loop_seamless", True),
                    crossfade_ms=c_raw.get("crossfade_ms", 2000),
                    warmth=w,
                    effects=e,
                )
            )
        mixes[mid] = SavedMix(
            mix_id=m_raw["mix_id"],
            member_id=m_raw["member_id"],
            name=m_raw["name"],
            channels=chans,
            master_volume=m_raw.get("master_volume", 0.75),
            created_at_iso=m_raw.get("created_at_iso", ""),
            updated_at_iso=m_raw.get("updated_at_iso", ""),
            notes=m_raw.get("notes", ""),
        )
    return MemberSleepProfile(
        member_id=data["member_id"],
        favorite_environment_ids=list(data.get("favorite_environment_ids", [])),
        favorite_session_ids=list(data.get("favorite_session_ids", [])),
        favorite_story_ids=list(data.get("favorite_story_ids", [])),
        last_environment_id=data.get("last_environment_id"),
        playback_positions=dict(data.get("playback_positions", {})),
        saved_mixes=mixes,
        display_preferences=DisplayPreferences(
            mode=DisplayMode(dp_raw.get("mode", "standard")),
            dim_opacity=dp_raw.get("dim_opacity", 0.45),
            ember_intensity=dp_raw.get("ember_intensity", 0.55),
            amber_intensity=dp_raw.get("amber_intensity", 0.50),
            oled_true_black=dp_raw.get("oled_true_black", True),
            prefer_fullscreen_ocean_sky=dp_raw.get("prefer_fullscreen_ocean_sky", False),
            theme_token_binding=dp_raw.get("theme_token_binding"),
        ),
        audio_preferences=AudioPreferences(
            master_volume=ap_raw.get("master_volume", 0.75),
            narration_volume=ap_raw.get("narration_volume", 0.85),
            ambient_volume=ap_raw.get("ambient_volume", 0.45),
            default_fade_out_seconds=ap_raw.get("default_fade_out_seconds", 30),
            default_fade_curve=FadeCurve(ap_raw.get("default_fade_curve", "equal_power")),
            default_timer_slot_id=ap_raw.get("default_timer_slot_id"),
            continuous_all_night_default=ap_raw.get("continuous_all_night_default", False),
            continuous_story_playback=ap_raw.get("continuous_story_playback", False),
        ),
    )


class JSONFilePersistenceAdapter:
    """Optional file-backed adapter for non-production fixtures or smoke tests."""
    def __init__(self, directory: str | Path) -> None:
        self.directory = Path(directory)
        self.directory.mkdir(parents=True, exist_ok=True)

    def _safe_key(self, member_id: str) -> str:
        return "".join(c if c.isalnum() or c in ("-", "_") else "_" for c in member_id)

    def get_profile(self, member_id: str) -> MemberSleepProfile:
        p = self.directory / f"profile_{self._safe_key(member_id)}.json"
        if not p.exists():
            return MemberSleepProfile(member_id=member_id)
        return deserialize_profile(json.loads(p.read_text(encoding="utf-8")))

    def save_profile(self, profile: MemberSleepProfile) -> None:
        p = self.directory / f"profile_{self._safe_key(profile.member_id)}.json"
        p.write_text(json.dumps(serialize_profile(profile), indent=2, ensure_ascii=False), encoding="utf-8")

    def append_session_log(self, entry: SessionLogEntry) -> None:
        p = self.directory / f"logs_{self._safe_key(entry.member_id)}.jsonl"
        with p.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(asdict(entry), ensure_ascii=False) + "\n")

    def list_session_logs(self, member_id: str, *, limit: int = 100) -> List[SessionLogEntry]:
        p = self.directory / f"logs_{self._safe_key(member_id)}.jsonl"
        if not p.exists():
            return []
        lines = p.read_text(encoding="utf-8").splitlines()[-limit:]
        return [SessionLogEntry(**json.loads(line)) for line in lines if line.strip()]
