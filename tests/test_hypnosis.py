import math

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from rumination_hub import create_rumination_hub_router, mount_hub_static
from rumination_hub.hypnosis.engine import HYPNOSIS_TRACKS, render_hypnosis_track_pcm, triangle_sample


def test_track_specs_and_pcm():
    expected = {
        "down_regulation": (174.0, 6.0, 0.45, 0.22, 720, 5.5),
        "trauma_bond_unwinding": (196.0, 5.0, 0.40, 0.20, 720, 4.5),
        "deep_restorative_focus": (136.1, 3.5, 0.50, 0.19, 900, 3.5),
    }
    assert set(HYPNOSIS_TRACKS) == set(expected)
    assert [triangle_sample(p) for p in (0, 0.25, 0.5, 0.75, 1)] == [1, 0, -1, 0, 1]
    for track_id, values in expected.items():
        spec = HYPNOSIS_TRACKS[track_id]
        assert (spec.carrier_hz, spec.mod_hz, spec.mod_depth, spec.peak_gain,
                spec.duration_sec, spec.stereo_offset_hz) == values
        assert spec.waveform == "triangle"
        pcm = render_hypnosis_track_pcm(track_id, sample_rate=1000, seconds=1)
        assert len(pcm) == 1000
        assert pcm[0] == pcm[-1] == 0
        i = 500
        t = i / 1000
        mod = 1 - spec.mod_depth / 2 + spec.mod_depth / 2 * math.sin(2 * math.pi * spec.mod_hz * t)
        assert pcm[i] == pytest.approx(triangle_sample(t * spec.carrier_hz) * mod * spec.peak_gain)
        assert max(map(abs, pcm)) <= spec.peak_gain
    with pytest.raises(KeyError):
        render_hypnosis_track_pcm("unknown")


def test_hypnosis_page_and_api():
    app = FastAPI()
    app.include_router(create_rumination_hub_router())
    mount_hub_static(app)
    client = TestClient(app)
    page = client.get("/rumination-hub/hypnosis/")
    assert page.status_code == 200
    assert 'href="/"' in page.text
    assert 'href="/rumination-hub/"' in page.text
    assert page.text.count('class="pulse-ring"') == 1
    assert "hub_theme.js" in page.text
    assert "theme-pill" not in page.text
    assert "hyp-bed-vol" not in page.text
    tracks = client.get("/rumination-hub/hypnosis/api/tracks").json()["tracks"]
    assert [track["track_id"] for track in tracks] == list(HYPNOSIS_TRACKS)
    for track in tracks:
        assert client.get("/rumination-hub/hypnosis/api/tracks/" + track["track_id"]).json() == track
    assert client.get("/rumination-hub/hypnosis/api/tracks/unknown").status_code == 404
