"""Reproduce original PCM WAVs using the unchanged manufactured engine.

Every WAV must be byte-identical to the original reference before copying.
The original measured manifest is retained without recalculation.
The four-channel reference is kept outside member-facing audio.
"""
from pathlib import Path
import hashlib
import json
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
MODULE = ROOT / "betrayal_recovery"
EXPECTED = {
    "binaural_6.wav": "0b2a8433e15ba8eaa14aa7e8f93612ad4fc353ae55271a1778897b9c61f6dd5e",
    "binaural_zero.wav": "e99633e7ef8f5d8a22fa267683796e881177c92197ac2efe5d1e471e22034b81",
    "convergence_flat.wav": "d41685f0ec037ab32d5b501771c47f16943fdfff2367afae2b8dc4b24927bfc2",
    "convergence_jitter.wav": "eb320e1fe72852f4a8d0a0c904f1997183996ca1ea0e7e47fa6a5af4db9a2171",
    "convergence_mono.wav": "68928906ebd33514e2db56ff0b45d9022a9e07fc1eb3179c1a28783505721de8",
    "convergence_regular.wav": "a34acda038c048beb00000d0a0095974c610a655b38e5d1ad9feeb2a868c4241",
    "fm_wavetable.wav": "03e25c342ba9bb428936fad6f603e5806dcc1a666de4902c865fbe79b20235fc",
    "granular_field.wav": "f03e38ea58800c6c5d797e211a74d20e3470dedb505aa766d4f7f8d6563a0ca8",
    "monaural_6.wav": "1af5cb5bac598edfe56e56b50fec74c37e85979641edcb5924f2404599b0954b",
    "plucked_field.wav": "6d1b32716417986206f628358d65bf1a19b452ac85d1a2ea75c0c0505a6b1a6e",
    "ritual_harmonic.wav": "8c5bca691212d444a232e16d79b72ee84e3d2a827031b301c5516133b7a4c9d7",
    "ritual_modal.wav": "573ec042660b90628f92b30439c6c7e603375cadd3a3d6d733bab2d240f0a8e7",
    "spectral_field.wav": "c0969a00f4cf2c416d7afe0628450de5a645b33b401a1fc7966e260531ec40fc",
    "tone_520.wav": "9aca60ff01334c7a16aa1b96d1d51e2a93d182596e50949dad4121721a6bcdda",
    "tone_528.wav": "7e0deefe55126c4c0c468909404233360e7e2075f40f28244d49c4ed2e13025f",
    "tuning_432.wav": "2a733e023e6e3d594d7460e1ad8b652f5216b5d6c70875e09d986489a1fcf4ea",
    "tuning_440.wav": "7aa343b01fc68f63293861749274c7469a31455816e893b0ce726f5273a2ee47",
    "spatial_foa.wav": "2ad758ccd132fade6adc830b058b0feec64e48b87d6a518026fe402e637d7066"
}
SOURCE_GIT_BLOBS = {
    "__init__.py": "e69de29bb2d1d6434b8b29ae775ad8c2e48c5391",
    "integration.py": "f5d05c57dba40f33dc009a9ac52ee475951ae87c",
    "recovery_engine.py": "e668c7b503057f20dc025fc253e842d277edd3e6",
    "schemas.py": "f64f82df0be01098e8eb1778562cc8fc8da89320",
    "signal_engine.py": "433a6dd07baefce853f05e3fee4081bb7e96587c",
    "audio/manifest.json": "1db0fc5e1b2e2cf83bd189b102fb00e95adceae2",
    "web/index.html": "84fbf3117702b8e9cc4ced2130cb759a958786ac",
    "web/lab.css": "310a7072423d42ccdc93cf6c179061ae7e285df0",
    "web/lab.js": "e148ec8fcc64af9fbc6e081b3280fc364146aaf6"
}

def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()

def verify_sources():
    for name, digest in SOURCE_GIT_BLOBS.items():
        actual = subprocess.check_output(["git","hash-object",str(MODULE / name)],text=True).strip()
        if actual != digest:
            raise RuntimeError(f"Source mismatch: {name}")

def target(name):
    if name == "spatial_foa.wav":
        return ROOT / "release_preflight" / "research_audio" / name
    return MODULE / "audio" / name

def verify_audio():
    for name, digest in EXPECTED.items():
        file = target(name)
        if not file.is_file() or sha(file) != digest:
            raise RuntimeError(f"Original WAV mismatch: {name}")
    print("18/18 original PCM WAV checksums verified")

def main():
    verify_sources()
    if all(target(name).is_file() for name in EXPECTED):
        verify_audio()
        return
    from betrayal_recovery.signal_engine import manufacture
    with tempfile.TemporaryDirectory() as d:
        stage = Path(d)
        manufacture(stage)
        for name, digest in EXPECTED.items():
            if sha(stage / name) != digest:
                raise RuntimeError(f"Reproduced WAV differs from original: {name}; no asset published")
        for name in EXPECTED:
            file = target(name)
            if file.exists() and sha(file) != EXPECTED[name]:
                raise RuntimeError(f"Existing asset differs: {name}; no overwrite")
        for name in EXPECTED:
            file = target(name)
            file.parent.mkdir(parents=True, exist_ok=True)
            if not file.exists():
                shutil.copyfile(stage / name, file)
    verify_audio()

if __name__ == "__main__":
    main()
