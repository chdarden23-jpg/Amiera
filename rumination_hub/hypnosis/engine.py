from dataclasses import dataclass, replace
import math


@dataclass
class HypnosisTrackSpec:
    track_id: str
    title: str
    framing: str
    carrier_hz: float
    mod_hz: float
    mod_depth: float
    peak_gain: float
    duration_sec: int
    waveform: str = "triangle"
    stereo_offset_hz: float = 0.0


HYPNOSIS_TRACKS = {
    "down_regulation": HypnosisTrackSpec(
        "down_regulation", "Nervous-System Down-Regulation",
        "Focused hypnotic induction for autonomic down-regulation (standalone hypnosis session, not sleep-suite copy).",
        174.0, 6.0, 0.45, 0.22, 720, stereo_offset_hz=5.5,
    ),
    "trauma_bond_unwinding": HypnosisTrackSpec(
        "trauma_bond_unwinding", "Trauma-Bond Unwinding",
        "Structured hypnotic detachment and boundary anchoring with dedicated carrier modulation.",
        196.0, 5.0, 0.40, 0.20, 720, stereo_offset_hz=4.5,
    ),
    "deep_restorative_focus": HypnosisTrackSpec(
        "deep_restorative_focus", "Deep Restorative Hypnosis",
        "Low-arousal hypnotic suggestion with slow triangle-wave modulation and dedicated gain staging.",
        136.1, 3.5, 0.50, 0.19, 900, stereo_offset_hz=3.5,
    ),
}

# Owner-authorized new session: exact duplication of the existing Emotional Reset
# acoustic profile and duration. Only the new session identity is different.
HYPNOSIS_TRACKS["reclaim_your_control"] = replace(
    HYPNOSIS_TRACKS["deep_restorative_focus"],
    track_id="reclaim_your_control",
    title="Reclaim Your Control",
    framing="Guided reflection on building a new life and restoring confidence after change.",
)

def triangle_sample(phase: float) -> float:
    return 4.0 * abs((phase % 1.0) - 0.5) - 1.0


def render_hypnosis_track_pcm(
    track_id: str, sample_rate: int = 24000, seconds: float = 3.0
) -> list[float]:
    if track_id not in HYPNOSIS_TRACKS:
        raise KeyError(f"Unknown hypnosis track: {track_id}")
    spec = HYPNOSIS_TRACKS[track_id]
    n_samples = max(1, int(sample_rate * seconds))
    fade = min(n_samples // 4, int(sample_rate * 0.25))
    out = []
    for i in range(n_samples):
        t = i / sample_rate
        lfo = 0.5 * (1.0 + math.sin(2.0 * math.pi * spec.mod_hz * t))
        mod_gain = (1.0 - spec.mod_depth) + spec.mod_depth * lfo
        env = 1.0
        if fade:
            if i < fade:
                env = i / fade
            elif i >= n_samples - fade:
                env = (n_samples - 1 - i) / fade
        out.append(triangle_sample(t * spec.carrier_hz) * mod_gain * env * spec.peak_gain)
    return out
