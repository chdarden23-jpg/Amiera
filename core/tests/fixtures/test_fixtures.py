"""Explicitly labeled synthetic test fixtures for automated verification."""
IS_TEST_FIXTURE = True

from aneira_sleep_suite.models import AssetSlot, ContentOrigin


class FakeClock:
    def __init__(self, start: float = 1000.0) -> None:
        self.now = float(start)
    def __call__(self) -> float:
        return self.now
    def advance(self, seconds: float) -> float:
        self.now += float(seconds)
        return self.now


def make_fixture_audio_slot(asset_id: str, duration_seconds: float = 600.0) -> AssetSlot:
    return AssetSlot(
        asset_id=asset_id,
        asset_type="audio_narration",
        r2_url=f"fixture://test-audio/{asset_id.lower()}.m4a",
        mime_type="audio/mp4",
        duration_seconds=duration_seconds,
        status="TEST_FIXTURE_URI",
        origin=ContentOrigin.TEST_FIXTURE,
        notes="SYNTHETIC TEST FIXTURE ONLY — NOT PRODUCTION MEDIA.",
    )
