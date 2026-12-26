from pathlib import Path
from fastapi import FastAPI
from fastapi.testclient import TestClient

from rumination_hub.cognitive_shuffle.engine import (
    CognitiveShuffleConfig, RECORDING_MANIFEST, RECORDED_WORDS, build_recorded_session,
)
from rumination_hub.cognitive_shuffle.routes import router


def test_recording_bank_full_unique_and_anti_clustered():
    assert len(RECORDED_WORDS) == len(set(RECORDED_WORDS)) == 96
    for seed in range(1000):
        seq = build_recorded_session(96, seed)
        assert len(seq) == len({item["word"] for item in seq}) == 96
        assert set(item["word"] for item in seq) == set(RECORDED_WORDS)
        for first, second in zip(seq, seq[1:]):
            assert first["category"] != second["category"]
            assert first["word"][0] != second["word"][0]
            assert first["word"][-2:] != second["word"][-2:]


def test_actual_session_sizes_and_extra_skip_reserve():
    app = FastAPI()
    app.include_router(router)
    client = TestClient(app)
    for duration, count in [(90, 38), (120, 50), (180, 75)]:
        packet = client.get("/api/session", params={"duration_sec": duration, "seed": 95}).json()
        assert packet["word_count"] == count
        assert len({word["word"] for word in packet["words"]}) == count
        full = client.get("/api/session", params={"duration_sec": duration, "unique": True, "count": 96}).json()
        assert full["word_count"] == len({word["word"] for word in full["words"]}) == 96
    first = client.get("/api/session", params={"duration_sec": 180}).json()["words"]
    second = client.get("/api/session", params={"duration_sec": 180}).json()["words"]
    assert first != second


def test_original_tones_and_reduced_noise_only():
    cfg = CognitiveShuffleConfig()
    assert (cfg.bed_gain, cfg.noise_slope) == (0.035, "pink")
    assert (cfg.stereo_beat_enabled, cfg.beat_waveform, cfg.carrier_hz, cfg.beat_offset_hz, cfg.beat_gain, cfg.word_gap_sec) == (True,"triangle",196.0,3.5,0.08,2.4)
    static = Path(__file__).resolve().parents[1]/"rumination_hub/cognitive_shuffle/static"
    for group in RECORDING_MANIFEST:
        assert (static/group["file"]).is_file()
        assert 0 < group["clip_seconds"] < group["slot_seconds"]
