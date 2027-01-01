"""Mandatory engineering governance constants and policy guards for ANEIRA Sleep Suite.

These rules enforce owner-specified boundaries:
- Zero unauthorized architectural or product decisions.
- Zero autoplay on entry; always open into the Sleep Suite Library.
- Zero fabricated media URLs; missing URLs are intentional owner connection slots.
- Zero censorship or vocabulary restrictions on member free text.
- Strict separation between approved production slots and proposed written content.
- No competing authentication or production database.
"""
from __future__ import annotations

import re
from typing import Iterable, Optional
from urllib.parse import urlparse, unquote

PACKAGE_NAME = "aneira-sleep-suite-core"
PACKAGE_VERSION = "1.0.0-rc1"

# Entry & audio policies
DEFAULT_ENTRY_MODULE = "sleep_suite_library"
AUTOPLAY_ON_ENTRY_ALLOWED = False
ALLOW_UNRESTRICTED_FREE_TEXT = True

# Asset slot lifecycle states (missing URL is intentional, not an error)
SLOT_STATUS_UNCONNECTED = "UNCONNECTED_OWNER_SLOT"
SLOT_STATUS_CONNECTED = "CONNECTED"
SLOT_STATUS_UNAVAILABLE = "ASSET_UNAVAILABLE"

# Preserved product capacity specifications
EXPECTED_STORY_COUNT = 13
EXPECTED_STORY_TARGET_MINUTES = 270  # ~4 hours 30 minutes
EXPECTED_GUIDED_SESSION_NAMES = (
    "The Body Sanctuary",
    "Unwind the Day",
    "Sleep Talk Down",
    "Guided Sleep Meditation",
    "Guided Sleep Hypnosis",
)
EXPECTED_AFFIRMATION_SESSION_COUNT = 3
EXPECTED_ENVIRONMENT_COUNT = 66
EXPECTED_COLLECTION_COUNT = 6
EXPECTED_GRAPHIC_ASSET_COUNT = 264  # 4 layers x 66 environments
EXPECTED_ACOUSTIC_STEM_COUNT = 21
EXPECTED_MIXER_CHANNELS = 4
EXPECTED_TIMER_OPTION_SLOTS = 9
GRAPHIC_LAYER_ROLES = ("background", "midground", "foreground", "atmosphere")

# 11 required independent modules within the unified Sleep Suite architecture
MODULE_IDS = (
    "sleep_suite_library",
    "story_time_sleep_stories",
    "sleep_talk_down",
    "guided_sleep_meditation",
    "guided_sleep_hypnosis",
    "sleep_affirmations",
    "sleep_and_soundscapes",
    "ocean_and_night_sky",
    "reset_3am",
    "personal_sound_mixer",
    "personalized_sleep_library",
)

# Master mobile and responsive presentation standards (px)
VIEWPORT_STANDARDS = (
    {"id": "mobile", "label": "Mobile", "width": 390, "height": 844, "is_master": False},
    {"id": "master_mobile", "label": "Master Mobile (ANEIRA Standard)", "width": 709, "height": 1266, "is_master": True},
    {"id": "tablet", "label": "Tablet", "width": 768, "height": 1024, "is_master": False},
    {"id": "laptop", "label": "Laptop", "width": 1366, "height": 768, "is_master": False},
    {"id": "desktop", "label": "Desktop", "width": 1920, "height": 1080, "is_master": False},
)

# Distinct existing ANEIRA products that MUST NOT be duplicated here
EXCLUDED_SIBLING_PRODUCTS = (
    "cognitive_shuffle",
    "breathing_bubble",
    "rumination_hub",
    "stillness_key",
)

# Control characters that break serialization (we NEVER filter words or profanity)
_NULL_BYTE_RE = re.compile(r"\x00")


def normalize_free_text(value: str, *, max_length: Optional[int] = None) -> str:
    """Preserve member free text verbatim without vocabulary restrictions or censorship.

    Only strips NUL bytes to avoid C-string/database driver crashes, and trims
    optional length cap if explicitly configured by the host schema.
    HTML/SQL escaping is the responsibility of the rendering/DB-driver boundary.
    """
    if not isinstance(value, str):
        raise TypeError(f"Expected str for free text, got {type(value).__name__}")
    cleaned = _NULL_BYTE_RE.sub("", value)
    if max_length is not None and len(cleaned) > max_length:
        cleaned = cleaned[:max_length]
    return cleaned


def validate_media_url(
    url: Optional[str],
    *,
    allowed_hosts: Optional[Iterable[str]] = None,
    allow_fixture_scheme: bool = False,
) -> tuple[bool, str]:
    """Validate an owner-supplied Cloudflare R2 URL without fabricating defaults.

    Returns (is_valid, status_or_reason).
    None or empty string is explicitly valid and maps to UNCONNECTED_OWNER_SLOT.
    """
    if url is None or (isinstance(url, str) and url.strip() == ""):
        return True, SLOT_STATUS_UNCONNECTED
    if not isinstance(url, str):
        return False, "URL must be a string or null"

    parsed = urlparse(url.strip())
    if parsed.scheme == "fixture":
        if allow_fixture_scheme:
            return True, "TEST_FIXTURE_URI"
        return False, "fixture:// URIs are prohibited outside test harness mode"
    raw = url.strip()
    if raw.startswith(("/static/", "assets/")):
        decoded = unquote(raw)
        if (".." in decoded or "\\" in decoded or "%" in decoded or parsed.netloc
                or parsed.query or parsed.fragment):
            return False, "Invalid local media path."
        return True, SLOT_STATUS_CONNECTED
    if parsed.scheme != "https":
        return False, f"Production media URLs must use https:// (got {parsed.scheme!r})"
    if not parsed.netloc:
        return False, "URL is missing host"

    if allowed_hosts is not None:
        normalized_hosts = {h.lower().strip() for h in allowed_hosts if h and h.strip()}
        if parsed.hostname and parsed.hostname.lower() not in normalized_hosts:
            return False, f"Host {parsed.hostname!r} is not in the configured R2 allowlist"

    return True, SLOT_STATUS_CONNECTED
