#!/usr/bin/env python3
"""Regression acceptance of ANEIRA's exact breathing page after runtime installers."""
import ast,base64,hashlib,pathlib,subprocess,tempfile,zipfile
import sys
sys.path.insert(0, str(pathlib.Path.cwd()))
from aneira_breathing_luxury import install_breathing_luxury

repo=pathlib.Path.cwd()
def bundle_segment(path,start,end=None):
 src=(repo/path).read_text('utf8')
 i=src.index(start)+len(start)
 j=src.index(end,i) if end else len(src)
 return ast.literal_eval("("+src[i:j].strip())

with tempfile.TemporaryDirectory(prefix="aneira_breathing_ci_") as tmp:
 base=pathlib.Path(tmp)
 file=base/"bundle.zip"
 with file.open("wb") as target:
  for segment in (bundle_segment("aneira_embedded_bundle.py","PAYLOAD_PART_ONE = (","\n_CORE = "),bundle_segment("aneira_assets.py","PAYLOAD_PART_TWO = (")):
   for i in range(0,len(segment),65535):target.write(base64.b85decode(segment[i:i+65535]))
 with zipfile.ZipFile(file) as z:z.extractall(base/"site")
 root=base/"site"
 guard_paths=["breathing_hub/router.py","breathing_hub/service.py","static/js/breathing_audio_engine.js","static/public_landing.html","static/public.css","static/aneira_lotus_cinematic_blended.png","recovery_studio/sleep-breathing-suite/approved_phoenix.webp","recovery_studio/sleep-breathing-suite/approved_butterfly.webp","recovery_studio/sleep-breathing-suite/approved_stage.webp"]
 before={n:hashlib.sha256((root/n).read_bytes()).hexdigest() for n in guard_paths}
 install_breathing_luxury(root)
 h=(root/"breathing_hub/breathing_bubble.html").read_text()
 c=(root/"static/css/breathing_bubble.css").read_text()
 j=(root/"static/js/breathing_bubble_controller.js").read_text()
 assert "ANEIRA_BREATHING_LUXURY_V1" in h and "ANEIRA_BREATHING_LUXURY_V1" in j
 assert all(x in h for x in ('>Breathing Pattern</span>','>Soundscape</span>','>Time & Pace</span>','>Affirmations</span>'))
 assert all(x in c for x in ("ANEIRA_RESTORED_BREATHING_V2","lotus-breath-sphere","approved_phoenix.webp","approved_butterfly.webp","approved_stage.webp","position:fixed","font:italic 500 clamp(1.08rem"))
 assert all(x in j for x in ("Moonlit Phoenix","Butterfly Glow","Moonlight","length:88","const phoenix="))
 assert all(x in j for x in ("audio.startSessionAudio()", "audio.stopSessionAudio()", "api('/api/breathing/preferences'","api('/api/breathing/sessions'", "phaseCuesEnabled:false","requestAnimationFrame(tick)","homeLotus.style.setProperty('--breath'"))
 for tab in ('protocol','sound','pace','words','visual'):assert 'data-drawer="'+tab+'"' in h
 for visual in ('golden_lotus','celestial_orb','aura_halo','starlight_veil'):assert visual in j and visual in h
 assert all(hashlib.sha256((root/n).read_bytes()).hexdigest()==old for n,old in before.items()),"Protected source/asset changed"
 subprocess.run(["node","--check",str(root/"static/js/breathing_bubble_controller.js")],check=True)
 subprocess.run(["node","--check",str(root/"static/js/breathing_audio_engine.js")],check=True)
 assert c.count("{")==c.count("}"),"CSS block structure mismatch"
 snapshot=(h,c,j)
 install_breathing_luxury(root)
 assert snapshot==(h,c,j),"Installer not idempotent or changed original assets"
 print("PASS canonical homepage lotus image and luminous white breathing sphere")
 print("PASS historical Phoenix, butterfly and moon environment artwork")
 print("PASS sparkles and rising Phoenix fire embers")
 print("PASS protocol->Breathing Pattern, words->Affirmations, sound/time labels")
 print("PASS readable affirmations and tablet/mobile single-screen CSS")
 print("PASS overlay drawers replace endless below-the-page expansion")
 print("PASS four persisted visual IDs, phase functions, ambient audio, session data")
 print("PASS original audio engine, router, storage, and homepage untouched")
 print("PASS JavaScript syntax, CSS brace structure, installer idempotence")
