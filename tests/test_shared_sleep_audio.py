from pathlib import Path
from hashlib import sha256
import json
from aneira_shared_sleep_audio import install_aneira_new_audio, REQUIRED_SOUNDS

def test_verified_new_audio_assets_install_in_separate_namespace(tmp_path):
    original=tmp_path/"static/audio/sleep_stems/original.m4a"
    original.parent.mkdir(parents=True)
    original.write_bytes(b"original protected fixture")
    old=sha256(original.read_bytes()).hexdigest()
    install_aneira_new_audio(tmp_path)
    root=tmp_path/"static/audio/aneira-new"
    records=json.loads((root/"manifest.json").read_text())
    assert {r["category"] for r in records}=={"soundscapes","guided","affirmations","stories"}
    assert REQUIRED_SOUNDS<={r["id"] for r in records}
    for r in records:assert sha256((root/r["filename"]).read_bytes()).hexdigest()==r["sha256"]
    assert sha256(original.read_bytes()).hexdigest()==old
    before={x.name:sha256(x.read_bytes()).hexdigest() for x in root.iterdir()}
    install_aneira_new_audio(tmp_path)
    assert before=={x.name:sha256(x.read_bytes()).hexdigest() for x in root.iterdir()}
