"""Domain models for ANEIRA Sleep Suite Core (Python 3.10+ compatible)."""
from __future__ import annotations

from dataclasses import dataclass, field, asdict
from enum import Enum
from typing import Any, Dict, List, Optional

from .governance import SLOT_STATUS_UNCONNECTED


class ModuleId(str, Enum):
    SLEEP_SUITE_LIBRARY = "sleep_suite_library"
    STORY_TIME_SLEEP_STORIES = "story_time_sleep_stories"
    SLEEP_TALK_DOWN = "sleep_talk_down"
    GUIDED_SLEEP_MEDITATION = "guided_sleep_meditation"
    GUIDED_SLEEP_HYPNOSIS = "guided_sleep_hypnosis"
    SLEEP_AFFIRMATIONS = "sleep_affirmations"
    SLEEP_AND_SOUNDSCAPES = "sleep_and_soundscapes"
    OCEAN_AND_NIGHT_SKY = "ocean_and_night_sky"
    RESET_3AM = "reset_3am"
    PERSONAL_SOUND_MIXER = "personal_sound_mixer"
    PERSONALIZED_SLEEP_LIBRARY = "personalized_sleep_library"


class PlaybackState(str, Enum):
    IDLE = "idle"
    LOADING = "loading"
    PLAYING = "playing"
    PAUSED = "paused"
    FADING_OUT = "fading_out"
    INTERRUPTED = "interrupted"
    STOPPED = "stopped"
    ASSET_UNAVAILABLE = "asset_unavailable"
    ERROR = "error"


class FadeCurve(str, Enum):
    LINEAR = "linear"
    EXPONENTIAL = "exponential"
    EQUAL_POWER = "equal_power"


class NoiseColor(str, Enum):
    NONE = "none"
    BROWN = "brown"
    PINK = "pink"
    GREEN = "green"


class DisplayMode(str, Enum):
    STANDARD = "standard"
    DIM = "dim"
    EMBER = "ember"
    AMBER = "amber"
    OLED = "oled"


class ContentOrigin(str, Enum):
    APPROVED_SLOT = "approved_slot"
    PROPOSED_UNAPPROVED = "proposed_unapproved"
    TEST_FIXTURE = "test_fixture"


@dataclass
class AssetSlot:
    """Clean, documented Cloudflare R2 connection slot. Missing URL is intentional."""
    asset_id: str
    asset_type: str  # e.g., audio_narration, audio_stem, audio_ambient, graphic_layer
    r2_url: Optional[str] = None
    r2_key_hint: Optional[str] = None
    mime_type: Optional[str] = None
    duration_seconds: Optional[float] = None
    width_px: Optional[int] = None
    height_px: Optional[int] = None
    checksum_sha256: Optional[str] = None
    status: str = SLOT_STATUS_UNCONNECTED
    origin: ContentOrigin = ContentOrigin.APPROVED_SLOT
    notes: str = ""
    local_path: Optional[str] = None
    file_size_bytes: Optional[int] = None
    estimated_duration_seconds: Optional[float] = None

    def is_connected(self) -> bool:
        return bool(self.r2_url) and self.status == "CONNECTED"

    def to_dict(self) -> Dict[str, Any]:
        d = asdict(self)
        d["origin"] = self.origin.value
        return d


@dataclass
class EnvironmentCollection:
    collection_id: str
    display_order: int
    name: Optional[str] = None  # Pending owner-approved name; never invented
    description: Optional[str] = None
    cover_asset_id: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class GraphicLayerAsset:
    asset_id: str
    environment_id: str
    layer_role: str  # background | midground | foreground | atmosphere
    z_index: int
    slot: AssetSlot
    fit_mode: str = "contain"  # Prevents stretching, cropping, or distortion


@dataclass
class EnvironmentRecord:
    environment_id: str
    collection_id: str
    display_order: int
    name: Optional[str] = None  # Pending owner-approved name; never invented
    subtitle: Optional[str] = None
    graphic_layer_ids: List[str] = field(default_factory=list)
    default_stem_ids: List[str] = field(default_factory=list)
    tags: List[str] = field(default_factory=list)
    enabled: bool = True
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class AcousticStem:
    stem_id: str
    display_order: int
    name: Optional[str] = None  # Pending owner-approved name; never invented
    category: Optional[str] = None
    loop_seamless: bool = True
    crossfade_ms: int = 1500
    slot: AssetSlot = field(default_factory=lambda: AssetSlot("", "audio_stem"))
    tags: List[str] = field(default_factory=list)


@dataclass
class StorySlot:
    story_id: str
    display_order: int
    title: Optional[str] = None  # Pending owner-approved title
    narrator: Optional[str] = None
    synopsis: Optional[str] = None
    duration_seconds: Optional[float] = None
    narration_slot: AssetSlot = field(default_factory=lambda: AssetSlot("", "audio_narration"))
    default_ambient_slot: Optional[AssetSlot] = None
    cover_slot: Optional[AssetSlot] = None
    tags: List[str] = field(default_factory=list)
    continuous_next_story_id: Optional[str] = None
    origin: ContentOrigin = ContentOrigin.APPROVED_SLOT
    proposed_manuscript_id: Optional[str] = None  # Reference only; never auto-replaces


@dataclass
class GuidedSessionSlot:
    session_id: str
    module_id: ModuleId
    canonical_name: str
    display_order: int
    duration_seconds: Optional[float] = None
    narration_slot: AssetSlot = field(default_factory=lambda: AssetSlot("", "audio_narration"))
    ambient_slot: Optional[AssetSlot] = None
    artwork_slot: Optional[AssetSlot] = None
    origin: ContentOrigin = ContentOrigin.APPROVED_SLOT
    proposed_script_id: Optional[str] = None
    notes: str = ""


@dataclass
class AffirmationSessionSlot:
    session_id: str
    display_order: int
    title: Optional[str] = None
    duration_seconds: Optional[float] = None
    spoken_slot: AssetSlot = field(default_factory=lambda: AssetSlot("", "audio_affirmation"))
    ambient_slot: Optional[AssetSlot] = None
    origin: ContentOrigin = ContentOrigin.APPROVED_SLOT
    proposed_script_id: Optional[str] = None


@dataclass
class OceanNightSkyScene:
    scene_id: str
    display_order: int
    name: Optional[str] = None
    visual_layer_slots: List[AssetSlot] = field(default_factory=list)
    acoustic_slot: AssetSlot = field(default_factory=lambda: AssetSlot("", "audio_ambient"))
    supports_fullscreen: bool = True
    description: Optional[str] = None


@dataclass
class Reset3AMSlot:
    session_id: str
    title: str = "3 AM Reset"
    duration_seconds: Optional[float] = None
    narration_slot: AssetSlot = field(default_factory=lambda: AssetSlot("", "audio_narration"))
    ambient_slot: Optional[AssetSlot] = None
    artwork_slot: Optional[AssetSlot] = None
    origin: ContentOrigin = ContentOrigin.APPROVED_SLOT
    proposed_script_id: Optional[str] = None


@dataclass
class TimerOptionSlot:
    """One of 9 configurable timer options. Values are NOT invented here."""
    slot_id: str
    display_order: int
    duration_seconds: Optional[int] = None  # Unresolved pending Atlas repo reconciliation
    label: Optional[str] = None
    enabled: bool = True


@dataclass
class SessionLogEntry:
    log_id: str
    member_id: str
    module_id: str
    content_id: str
    started_at_iso: str
    ended_at_iso: Optional[str] = None
    elapsed_seconds: float = 0.0
    timer_slot_id: Optional[str] = None
    continuous_all_night: bool = False
    completed: bool = False
    interruption_count: int = 0
    end_reason: Optional[str] = None


@dataclass
class AdaptiveWarmthConfig:
    enabled: bool = False
    cutoff_hz: float = 3200.0
    warmth_depth: float = 0.35  # 0.0 to 1.0


@dataclass
class ProceduralEffectConfig:
    enabled: bool = False
    stereo_drift_hz: float = 0.04
    stereo_drift_depth: float = 0.2
    low_shelf_swell_db: float = 0.0
    low_shelf_hz: float = 120.0


@dataclass
class MixerChannelConfig:
    channel_index: int  # 0..3
    channel_id: str
    primary_stem_id: Optional[str] = None
    secondary_stem_id: Optional[str] = None
    crossfade_balance: float = 0.0  # 0.0 = 100% primary, 1.0 = 100% secondary
    volume: float = 0.5  # 0.0..1.0
    muted: bool = False
    masking_enabled: bool = False
    noise_color: NoiseColor = NoiseColor.NONE
    noise_level: float = 0.0  # 0.0..1.0
    loop_seamless: bool = True
    crossfade_ms: int = 2000
    warmth: AdaptiveWarmthConfig = field(default_factory=AdaptiveWarmthConfig)
    effects: ProceduralEffectConfig = field(default_factory=ProceduralEffectConfig)


@dataclass
class SavedMix:
    mix_id: str
    member_id: str
    name: str  # Unrestricted UTF-8 member free text
    channels: List[MixerChannelConfig]
    master_volume: float = 0.75
    created_at_iso: str = ""
    updated_at_iso: str = ""
    notes: str = ""  # Unrestricted UTF-8 member free text


@dataclass
class DisplayPreferences:
    mode: DisplayMode = DisplayMode.STANDARD
    dim_opacity: float = 0.45
    ember_intensity: float = 0.55
    amber_intensity: float = 0.50
    oled_true_black: bool = True
    prefer_fullscreen_ocean_sky: bool = False
    theme_token_binding: Optional[str] = None  # Reconcile against ANEIRA's 8-theme system


@dataclass
class AudioPreferences:
    master_volume: float = 0.75
    narration_volume: float = 0.85
    ambient_volume: float = 0.45
    default_fade_out_seconds: int = 30
    default_fade_curve: FadeCurve = FadeCurve.EQUAL_POWER
    default_timer_slot_id: Optional[str] = None
    continuous_all_night_default: bool = False
    continuous_story_playback: bool = False


@dataclass
class MemberSleepProfile:
    member_id: str
    favorite_environment_ids: List[str] = field(default_factory=list)
    favorite_session_ids: List[str] = field(default_factory=list)
    favorite_story_ids: List[str] = field(default_factory=list)
    last_environment_id: Optional[str] = None
    playback_positions: Dict[str, float] = field(default_factory=dict)  # content_id -> seconds
    saved_mixes: Dict[str, SavedMix] = field(default_factory=dict)
    display_preferences: DisplayPreferences = field(default_factory=DisplayPreferences)
    audio_preferences: AudioPreferences = field(default_factory=AudioPreferences)
