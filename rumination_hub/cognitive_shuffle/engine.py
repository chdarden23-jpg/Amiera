from __future__ import annotations

from dataclasses import dataclass
import math
import random
import json
from pathlib import Path

from .word_engine import AntiClusteringScheduler, WORD_BANK, WordEntry
from typing import Dict, List, Sequence


WORD_POOLS: Dict[str, Sequence[str]] = {
    "everyday_objects": (
        "mailbox", "kettle", "lantern", "chair", "umbrella", "bridge", "anchor", "violin",
        "pebble", "book", "window", "pillow", "spoon", "apple", "clock", "shoe",
        "basket", "candle", "blanket", "bottle", "bicycle", "door", "cup", "table",
    ),
    "nature_anchors": (
        "rock", "leaf", "canyon", "river", "lake", "tree", "desert", "waterfall",
        "sand", "mountain", "beach", "grass", "hill", "forest", "cloud", "flower",
    ),
}


# The actual alternating-voice bank is sourced from the same manifest the
# browser decodes. Keep the original recordings, and use existing familiar
# vocabulary from the established anti-clustering scheduler.
RECORDING_MANIFEST = json.loads((Path(__file__).parent / "static" / "recorded-words.json").read_text())
RECORDED_WORDS = tuple(word for group in RECORDING_MANIFEST for word in group["words"])
assert len(RECORDED_WORDS) == len(set(RECORDED_WORDS))
_BY_WORD = {entry.word: entry for entry in WORD_BANK}
_EXTRA_CATEGORIES = {
    "chair": "furniture", "bridge": "architecture", "violin": "music",
    "book": "stationery", "pillow": "textiles", "clock": "household",
    "shoe": "clothing", "bottle": "kitchen", "bicycle": "transport",
    "door": "architecture", "table": "furniture",
}
RECORDED_BANK = [
    _BY_WORD.get(word) or WordEntry(word, _EXTRA_CATEGORIES.get(word, "everyday_objects"), 1)
    for word in RECORDED_WORDS
]


def build_recorded_session(count: int, seed: int | None = None) -> list[dict]:
    # The existing anti-clustering engine removes each selected word from the
    # available bank, irrespective of which approved narrator will speak it.
    return AntiClusteringScheduler(RECORDED_BANK, seed=seed).generate_session(
        min(count, len(RECORDED_BANK))
    )


@dataclass
class CognitiveShuffleConfig:
    profile_id: str = "shuffle_pink_default"
    noise_slope: str = "pink"          # "pink" | "brown"
    bed_gain: float = 0.035
    word_gap_sec: float = 2.4
    duration_sec: int = 900
    stereo_beat_enabled: bool = True
    beat_waveform: str = "triangle"        # "sine" | "triangle"
    carrier_hz: float = 196.0
    beat_offset_hz: float = 3.5
    beat_gain: float = 0.08


def build_anti_cluster_sequence(
    pool_name: str = "everyday_objects",
    count: int = 55,
    seed: int = 42,
) -> List[str]:
    """Generate non-repeating, non-adjacent, initial-letter-separated concrete words."""
    if pool_name not in WORD_POOLS:
        raise KeyError(f"Unknown word pool: {pool_name}")
    pool = list(WORD_POOLS[pool_name])
    rng = random.Random(seed)
    sequence: List[str] = []
    prev_initial = ""

    while len(sequence) < count:
        window = set(sequence[-4:])
        candidates = [w for w in pool if w not in window and w[0] != prev_initial]
        if not candidates:
            candidates = [w for w in pool if w != sequence[-1]] if sequence else list(pool)
        pick = rng.choice(candidates)
        sequence.append(pick)
        prev_initial = pick[0]
    return sequence


def render_colored_noise_pcm(
    slope: str = "pink",
    sample_rate: int = 24000,
    seconds: float = 3.0,
    target_rms: float = 0.14,
    seed: int = 108,
) -> List[float]:
    """Generate pink (~-3 dB/oct) or brown (~-6 dB/oct) PCM buffer with fade envelopes."""
    n_samples = max(1, int(sample_rate * seconds))
    rng = random.Random(seed)

    b0 = b1 = b2 = b3 = b4 = b5 = b6 = 0.0
    brown_state = 0.0
    raw: List[float] = []

    for _ in range(n_samples):
        white = rng.uniform(-1.0, 1.0)
        if slope == "brown":
            brown_state = (brown_state + 0.02 * white) / 1.02
            sample = brown_state * 3.5
        else:
            b0 = 0.99886 * b0 + white * 0.0555179
            b1 = 0.99332 * b1 + white * 0.0750759
            b2 = 0.96900 * b2 + white * 0.1538520
            b3 = 0.86650 * b3 + white * 0.3104856
            b4 = 0.55000 * b4 + white * 0.5329522
            b5 = -0.7616 * b5 - white * 0.0168980
            sample = (b0 + b1 + b2 + b3 + b4 + b5 + b6 + white * 0.5362) * 0.05
            b6 = white * 0.115926
        raw.append(sample)

    rms = math.sqrt(sum(x * x for x in raw) / len(raw)) or 1.0
    gain = target_rms / rms
    fade = min(n_samples // 4, int(sample_rate * 0.12))

    out: List[float] = []
    for i, x in enumerate(raw):
        env = 1.0
        if fade > 0:
            if i < fade:
                env = i / fade
            elif i >= n_samples - fade:
                env = (n_samples - 1 - i) / fade
        out.append(max(-1.0, min(1.0, x * gain * env)))
    return out
