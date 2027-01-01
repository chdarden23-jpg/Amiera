"""Four-channel Personal Sound Mixer engine for ANEIRA Sleep Suite.

Guarantees channel isolation: changing a sound, volume, noise color, warmth,
or procedural effect on one channel NEVER resets playback state, timestamps,
or revision counters on unrelated channels.
"""
from __future__ import annotations

import copy
import time
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Callable, Dict, List, Optional

from .governance import EXPECTED_MIXER_CHANNELS, normalize_free_text
from .models import (
    AdaptiveWarmthConfig,
    MixerChannelConfig,
    NoiseColor,
    ProceduralEffectConfig,
    SavedMix,
)


@dataclass
class ChannelRuntimeState:
    config: MixerChannelConfig
    is_playing: bool = False
    started_at: Optional[float] = None
    revision: int = 0  # Increments ONLY when this channel is mutated


class PersonalSoundMixer:
    def __init__(
        self,
        *,
        clock: Callable[[], float] = time.monotonic,
        wall_clock: Callable[[], datetime] = lambda: datetime.now(timezone.utc),
    ):
        self._clock = clock
        self._wall_clock = wall_clock
        self.master_volume: float = 0.75
        self.channels: List[ChannelRuntimeState] = [
            ChannelRuntimeState(
                config=MixerChannelConfig(channel_index=i, channel_id=f"CH-{i+1}")
            )
            for i in range(EXPECTED_MIXER_CHANNELS)
        ]
        self.saved_mixes: Dict[str, SavedMix] = {}
        self.cleanup_count: int = 0

    def _get(self, index: int) -> ChannelRuntimeState:
        if not (0 <= index < EXPECTED_MIXER_CHANNELS):
            raise IndexError(f"Channel index must be 0..{EXPECTED_MIXER_CHANNELS - 1}, got {index}")
        return self.channels[index]

    def set_master_volume(self, volume: float) -> float:
        self.master_volume = max(0.0, min(1.0, float(volume)))
        return self.master_volume

    def set_channel_sound(
        self,
        index: int,
        *,
        primary_stem_id: Optional[str] = None,
        secondary_stem_id: Optional[str] = None,
        crossfade_balance: Optional[float] = None,
        update_primary: bool = True,
        update_secondary: bool = False,
    ) -> ChannelRuntimeState:
        ch = self._get(index)
        if update_primary:
            ch.config.primary_stem_id = primary_stem_id
        if update_secondary:
            ch.config.secondary_stem_id = secondary_stem_id
        if crossfade_balance is not None:
            ch.config.crossfade_balance = max(0.0, min(1.0, float(crossfade_balance)))
        ch.revision += 1
        return ch

    def set_channel_volume(self, index: int, volume: float) -> ChannelRuntimeState:
        ch = self._get(index)
        ch.config.volume = max(0.0, min(1.0, float(volume)))
        ch.revision += 1
        return ch

    def set_channel_muted(self, index: int, muted: bool) -> ChannelRuntimeState:
        ch = self._get(index)
        ch.config.muted = bool(muted)
        ch.revision += 1
        return ch

    def set_channel_noise(self, index: int, color: NoiseColor, level: float, *, masking_enabled: Optional[bool] = None) -> ChannelRuntimeState:
        ch = self._get(index)
        ch.config.noise_color = color
        ch.config.noise_level = max(0.0, min(1.0, float(level)))
        if masking_enabled is not None:
            ch.config.masking_enabled = bool(masking_enabled)
        ch.revision += 1
        return ch

    def set_channel_loop_crossfade(self, index: int, *, loop_seamless: bool = True, crossfade_ms: int = 2000) -> ChannelRuntimeState:
        if crossfade_ms < 0:
            raise ValueError("crossfade_ms must be >= 0")
        ch = self._get(index)
        ch.config.loop_seamless = bool(loop_seamless)
        ch.config.crossfade_ms = int(crossfade_ms)
        ch.revision += 1
        return ch

    def set_channel_warmth(self, index: int, warmth: AdaptiveWarmthConfig) -> ChannelRuntimeState:
        ch = self._get(index)
        ch.config.warmth = AdaptiveWarmthConfig(
            enabled=bool(warmth.enabled),
            cutoff_hz=max(200.0, min(20000.0, float(warmth.cutoff_hz))),
            warmth_depth=max(0.0, min(1.0, float(warmth.warmth_depth))),
        )
        ch.revision += 1
        return ch

    def set_channel_effects(self, index: int, effects: ProceduralEffectConfig) -> ChannelRuntimeState:
        ch = self._get(index)
        ch.config.effects = ProceduralEffectConfig(
            enabled=bool(effects.enabled),
            stereo_drift_hz=max(0.0, float(effects.stereo_drift_hz)),
            stereo_drift_depth=max(0.0, min(1.0, float(effects.stereo_drift_depth))),
            low_shelf_swell_db=max(-12.0, min(12.0, float(effects.low_shelf_swell_db))),
            low_shelf_hz=max(20.0, min(500.0, float(effects.low_shelf_hz))),
        )
        ch.revision += 1
        return ch

    def start_channel(self, index: int) -> ChannelRuntimeState:
        ch = self._get(index)
        if not ch.is_playing:
            ch.is_playing = True
            ch.started_at = self._clock()
        return ch

    def stop_channel(self, index: int) -> ChannelRuntimeState:
        ch = self._get(index)
        ch.is_playing = False
        ch.started_at = None
        return ch

    def start_all_configured(self) -> List[int]:
        """Start only channels with a stem or active noise color; explicit user action only."""
        started: List[int] = []
        now = self._clock()
        for ch in self.channels:
            has_source = bool(ch.config.primary_stem_id or ch.config.secondary_stem_id or ch.config.noise_color != NoiseColor.NONE)
            if has_source and not ch.is_playing:
                ch.is_playing = True
                ch.started_at = now
                started.append(ch.config.channel_index)
        return started

    def stop_all_and_cleanup(self) -> None:
        for ch in self.channels:
            ch.is_playing = False
            ch.started_at = None
        self.cleanup_count += 1

    def effective_channel_gain(self, index: int) -> float:
        ch = self._get(index)
        if ch.config.muted:
            return 0.0
        return round(self.master_volume * ch.config.volume, 6)

    # --- Saved mixes (unrestricted member free text) ---

    def save_mix(self, *, member_id: str, name: str, notes: str = "", mix_id: Optional[str] = None) -> SavedMix:
        clean_name = normalize_free_text(name).strip()
        if not clean_name:
            raise ValueError("Mix name cannot be empty")
        clean_notes = normalize_free_text(notes)
        now_iso = self._wall_clock().isoformat()
        mid = mix_id or str(uuid.uuid4())
        mix = SavedMix(
            mix_id=mid,
            member_id=member_id,
            name=clean_name,
            channels=[copy.deepcopy(ch.config) for ch in self.channels],
            master_volume=self.master_volume,
            created_at_iso=now_iso,
            updated_at_iso=now_iso,
            notes=clean_notes,
        )
        self.saved_mixes[mid] = mix
        return mix

    def rename_mix(self, mix_id: str, new_name: str) -> SavedMix:
        if mix_id not in self.saved_mixes:
            raise KeyError(f"Unknown mix_id: {mix_id}")
        clean_name = normalize_free_text(new_name).strip()
        if not clean_name:
            raise ValueError("Mix name cannot be empty")
        mix = self.saved_mixes[mix_id]
        mix.name = clean_name
        mix.updated_at_iso = self._wall_clock().isoformat()
        return mix

    def update_mix(self, mix_id: str, *, notes: Optional[str] = None) -> SavedMix:
        if mix_id not in self.saved_mixes:
            raise KeyError(f"Unknown mix_id: {mix_id}")
        mix = self.saved_mixes[mix_id]
        mix.channels = [copy.deepcopy(ch.config) for ch in self.channels]
        mix.master_volume = self.master_volume
        if notes is not None:
            mix.notes = normalize_free_text(notes)
        mix.updated_at_iso = self._wall_clock().isoformat()
        return mix

    def restore_mix(self, mix_id: str) -> List[MixerChannelConfig]:
        if mix_id not in self.saved_mixes:
            raise KeyError(f"Unknown mix_id: {mix_id}")
        mix = self.saved_mixes[mix_id]
        self.master_volume = mix.master_volume
        for saved_cfg in mix.channels:
            ch = self._get(saved_cfg.channel_index)
            ch.config = copy.deepcopy(saved_cfg)
            ch.revision += 1
        return [ch.config for ch in self.channels]
