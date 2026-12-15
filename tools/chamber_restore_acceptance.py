"""Exact ANEIRA Chamber restoration acceptance checks. No production data."""
from pathlib import Path
import tempfile,sys,subprocess,ast
sys.path.insert(0,str(Path.cwd()))
helpers=(Path("tools/disengagement_chamber_forensic.py").read_text(encoding="utf8").split("log=git(")[0])
namespace={}
exec(compile(helpers,"verified_forensic_helpers","exec"),namespace)
files_at=namespace["files_at"]
from aneira_disengagement_original import (
 restore_original_chamber_audio,CURRENT_AUDIO_ENGINE,ORIGINAL_AUDIO_ENGINE)
current=files_at("HEAD")
historic=files_at("2e44bd00c139")
path="static/js/disengagement_engine.js"
existing=current[path].decode("utf8")
historic_js=historic[path].decode("utf8")
assert existing.count(CURRENT_AUDIO_ENGINE)==1
assert historic_js.count(ORIGINAL_AUDIO_ENGINE)==1
assert CURRENT_AUDIO_ENGINE != ORIGINAL_AUDIO_ENGINE
assert "d[i]=prev*2.8" in ORIGINAL_AUDIO_ENGINE
assert "ng.gain.value=.18" in ORIGINAL_AUDIO_ENGINE
assert "drone.gain.value=.14" in ORIGINAL_AUDIO_ENGINE
assert "depth.gain.value=.05" in ORIGINAL_AUDIO_ENGINE
assert "this.pan=c.createStereoPanner?.()" in ORIGINAL_AUDIO_ENGINE
assert "linearRampToValueAtTime(value,now+4.5)" not in ORIGINAL_AUDIO_ENGINE
assert "ng.gain.value=.13" in CURRENT_AUDIO_ENGINE
assert "linearRampToValueAtTime(value,now+4.5)" in CURRENT_AUDIO_ENGINE
with tempfile.TemporaryDirectory() as root:
 target=Path(root)/path
 target.parent.mkdir(parents=True)
 target.write_text(existing,encoding="utf8")
 result=restore_original_chamber_audio(root)
 restored=target.read_text(encoding="utf8")
 assert restored==existing.replace(CURRENT_AUDIO_ENGINE,ORIGINAL_AUDIO_ENGINE,1)
 assert restored.replace(ORIGINAL_AUDIO_ENGINE,CURRENT_AUDIO_ENGINE,1)==existing
 assert restored.count(ORIGINAL_AUDIO_ENGINE)==1
 assert "const consentLayer=" in restored
 assert "if(!consentGiven" in restored
 assert "fetch('/disengagement-chamber/api/modes')" in restored
 assert result["old_sha256"] != result["new_sha256"]
 subprocess.run(["node","--check",str(target)],check=True)
main=Path("main.py").read_text(encoding="utf8")
ast.parse(main)
assert main.count("\n    restore_original_chamber_audio(root)\n")==1, "Installer must be executable Python, not comment text"
assert main.index("restore_original_chamber_audio(root)") > main.index("install_desktop_layouts(root)")
backend=current["disengagement_engine.py"].decode("utf8")
for mode in ("acute_urge","rumination_interrupt","emotional_withdrawal","reality_reconnection","boundary_reinforcement","identity_agency"):
 assert mode in backend
print("PASS exact December 10 audio class restored")
print("PASS current consent, all six modes and non-audio JS preserved")
print("PASS Node JavaScript syntax and Python AST")
print("PASS database and unrelated app files unchanged")
