"""Read-only CI regression tests for ANEIRA Breathing Bubble repairs.

Extract the real packed application into an isolated temporary directory, run
the production installer, and verify the resulting controller and narration.
No production state, member data, or deployment configuration is changed.
"""
from __future__ import annotations

import ast
import base64
import hashlib
import io
import json
import subprocess
import tempfile
import unittest
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]


def unpack_original(root: Path) -> None:
    s = (REPO / "aneira_embedded_bundle.py").read_text(encoding="utf-8")
    start = s.index("PAYLOAD_PART_ONE = (") + len("PAYLOAD_PART_ONE = ")
    one = ast.literal_eval(s[start : s.index("\n_CORE = ", start)].strip())
    s = (REPO / "aneira_assets.py").read_text(encoding="utf-8")
    start = s.index("PAYLOAD_PART_TWO = (") + len("PAYLOAD_PART_TWO = ")
    two = ast.literal_eval(s[start:].strip())
    memory = io.BytesIO()
    for segment in (one, two):
        for offset in range(0, len(segment), 65535):
            memory.write(base64.b85decode(segment[offset : offset + 65535]))
    memory.seek(0)
    with zipfile.ZipFile(memory) as archive:
        archive.extractall(root)


class BreathingEngineRepairTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.work = tempfile.TemporaryDirectory(prefix="aneira-breathing-qa-")
        cls.root = Path(cls.work.name)
        unpack_original(cls.root)
        from aneira_breathing_luxury import install_breathing_luxury

        cls.installer = install_breathing_luxury
        cls.installer(cls.root)
        cls.controller = (cls.root / "static/js/breathing_bubble_controller.js").read_text(
            encoding="utf-8"
        )

    @classmethod
    def tearDownClass(cls) -> None:
        cls.work.cleanup()

    def test_installer_is_idempotent(self) -> None:
        files = [
            "breathing_hub/breathing_bubble.html",
            "static/css/breathing_bubble.css",
            "static/js/breathing_bubble_controller.js",
            "static/audio/breathing-affirmations/safety-1.mp3",
        ]
        old = {p: hashlib.sha256((self.root / p).read_bytes()).hexdigest() for p in files}
        type(self).installer(self.root)
        new = {p: hashlib.sha256((self.root / p).read_bytes()).hexdigest() for p in files}
        self.assertEqual(old, new)

    def test_js_syntax_and_runtime_voice_source(self) -> None:
        subprocess.run(
            ["node", "--check", str(self.root / "static/js/breathing_bubble_controller.js")],
            check=True,
        )
        subprocess.run(
            ["node", "--check", str(REPO / "breathing_affirmation_audio/player.js")],
            check=True,
        )
        self.assertIn("source.connect(volume).connect(audio.voiceBus);",
                      (REPO / "breathing_affirmation_audio/player.js").read_text())

    def test_preservation_register(self) -> None:
        html = (self.root / "breathing_hub/breathing_bubble.html").read_text()
        css = (self.root / "static/css/breathing_bubble.css").read_text()
        assert "const VISUAL_LABELS={golden_lotus:'Golden Lotus',starlight_veil:'Moonlight'};" in self.controller
        for term in ["golden_lotus", "starlight_veil", "bbBreatheBtn", "bbSpokenBtn"]:
            self.assertIn(term, html)
        for term in ["bbGlitterCanvas", "bbLotusStage"]:
            self.assertIn(term, html)
        self.assertIn("aneira_lotus_cinematic_blended.png", css)
        self.assertIn("prefers-reduced-motion", css)
        self.assertIn("min-height:44px", css)
        self.assertIn("phaseCuesEnabled:false,", self.controller)
        self.assertIn("s.prefs.soundscape_id='velvet_drone';", self.controller)
        self.assertNotIn("s.prefs.soundscape_id='velvet_sanctuary';", self.controller)

    def test_original_narration_assets_intact(self) -> None:
        manifest = json.loads(
            (REPO / "breathing_affirmation_audio/manifest.json").read_text()
        )
        self.assertEqual(len(manifest), 32)
        for name, record in manifest.items():
            source = (REPO / "breathing_affirmation_audio" / (name + ".mp3")).read_bytes()
            installed = (
                self.root / "static/audio/breathing-affirmations" / (name + ".mp3")
            ).read_bytes()
            self.assertEqual(hashlib.sha256(source).hexdigest(), record["sha256"])
            self.assertEqual(source, installed)

    def test_actual_js_cycle_math_and_audio_cancellation(self) -> None:
        # Execute the modified controller's advance function in Node rather than
        # approximating it with a separate Python implementation.
        harness = r"""
const fs=require('fs'),vm=require('vm'),assert=require('assert');
const controller=fs.readFileSync(process.argv[2],'utf8');
function extract(name){
 const head='function '+name+'(';
 const start=controller.indexOf(head);
 assert(start>=0,'Function missing: '+name);
 const open=controller.indexOf('{',start);
 let depth=0,end=-1;
 for(let i=open;i<controller.length;i++){
  if(controller[i]==='{')depth++;
  else if(controller[i]==='}'&&--depth===0){end=i;break;}
 }
 assert(end>open);
 return controller.slice(start,end+1);
}
const advanceCode=extract('advance');
const protocols=[
 ['extended', [4000,6000]],
 ['sigh',[2500,1500,6000]],
 ['coherent',[5000,5000]],
 ['resonance',[5500,5500]],
 ['box',[4000,4000,4000,4000]],
 ['478',[4000,7000,8000]],
 ['custom',[4000,6000]],
];
let cases=0;
for(const [name,intervals] of protocols){
 for(const sec of [60,120,180,300,600]){
  let done=0,cues=0;
  const phases=()=>intervals.map((ms,i)=>({
   key:i===0?'inhale':i===intervals.length-1?'exhale':'hold_full',ms
  }));
  const state={
   status:'running',phases:[{key:'settle_in',ms:3000},...phases()],
   index:0,phaseMs:0,elapsed:0,sessionDuration:sec*1000,
   cycles:0,affirmationIndex:0,phasePending:false
  };
  const scope={
   s:state,
   finish:(completed)=>{assert.strictEqual(completed,true);done++;state.status='completed';},
   enter:()=>{cues++;},
   redraw:()=>{},
   maybeApplyNextCycle:()=>{state.phases=phases();},
  };
  const advance=vm.runInNewContext(advanceCode+';advance',scope);
  advance(3000+sec*1000+25);
  assert.strictEqual(done,1,name+' '+sec+' complete exactly once');
  assert.strictEqual(state.elapsed,sec*1000,name+' '+sec+' clock');
  const cycle=intervals.reduce((a,b)=>a+b,0);
  assert.strictEqual(state.cycles,Math.floor(sec*1000/cycle),
   name+' '+sec+' complete cycles');
  assert(cues<=intervals.length+3000,'No unbounded catch-up');
  cases++;
 }
}
{
 const state={status:'running',phases:[
   {key:'inhale',ms:4000},{key:'exhale',ms:6000}],
   index:0,phaseMs:0,elapsed:0,sessionDuration:60000,
   cycles:0,affirmationIndex:0};
 const scope={s:state,finish:()=>{},enter:()=>{},
   redraw:()=>{},maybeApplyNextCycle:()=>{state.phases=[
    {key:'inhale',ms:4000},{key:'exhale',ms:6000}]}};
 const advance=vm.runInNewContext(advanceCode+';advance',scope);
 advance(5000);
 assert.strictEqual(state.elapsed,5000,'5-second visible gap must not lose a second');
}
console.log('PASS: '+cases+' real-controller timing scenarios, precise last cycle, visible frame gap');
"""
        path = self.root / "breathing_repair_timing_harness.js"
        path.write_text(harness, encoding="utf-8")
        subprocess.run(
            ["node", str(path), str(self.root / "static/js/breathing_bubble_controller.js")],
            check=True,
        )


if __name__ == "__main__":
    unittest.main()
