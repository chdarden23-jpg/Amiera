"""Record duration QA for all 32 SHA-verified narration clips."""
from pathlib import Path
from mutagen.mp3 import MP3
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]
directory = ROOT / "breathing_affirmation_audio"
manifest = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
assert len(manifest) == 32, "Narration catalog must preserve all 32 clips"
records = []
for key, entry in sorted(manifest.items()):
    source = directory / (key + ".mp3")
    assert source.exists(), "Missing original recording: " + key
    assert hashlib.sha256(source.read_bytes()).hexdigest() == entry["sha256"], key
    audio = MP3(source)
    duration = round(audio.info.length, 3)
    assert duration > 0 and audio.info.sample_rate == 24000, (key, duration)
    assert entry["text"].startswith("I am ") and entry["text"].endswith("."), key
    if key.startswith(("tenderness-", "clarity-")):
        # Shortest cycle: 2s inhale + 2.5s exhale. Allow the narrator's
        # full 0.5s decode window without truncating a complete sentence.
        assert duration <= 4.0, (key, duration)
    records.append((key, duration))

for key, duration in records:
    print("CLIP_DURATION", key, duration)
longer = [(key, seconds) for key, seconds in records if seconds > 4.5]
print("MAX_NARRATION_SECONDS", max(seconds for _, seconds in records))
print("CLIPS_LONGER_THAN_SHORTEST_CUSTOM_CYCLE", longer)
print("PASS: 32 complete I am recordings, verified hashes and audio metadata")
