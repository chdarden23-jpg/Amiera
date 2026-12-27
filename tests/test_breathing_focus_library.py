"""Focused regression checks against the actual packaged member runtime."""
import hashlib
import json
import re
import subprocess
from pathlib import Path
from test_breathing_engine_repair_20261220 import unpack_original

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def test_focus_installer_preserves_engine_and_unrelated_pages(tmp_path):
    from aneira_breathing_luxury import install_breathing_luxury
    from aneira_breathing_focus import install_breathing_focus
    unpack_original(tmp_path)
    install_breathing_luxury(tmp_path)
    before={str(p.relative_to(tmp_path)):digest(p) for p in tmp_path.rglob('*') if p.is_file()}
    install_breathing_focus(tmp_path)
    after={str(p.relative_to(tmp_path)):digest(p) for p in tmp_path.rglob('*') if p.is_file()}
    changed={k for k in before if before[k]!=after.get(k)}
    assert changed-{'breathing_hub/breathing_bubble.html','static/css/breathing_bubble.css',
                    'static/js/breathing_bubble_controller.js','breathing_hub/service.py'} <= {
                    k for k in before if k.startswith('static/audio/breathing-affirmations/') and k.endswith('.mp3')}
    assert after.keys()-before.keys()=={f"static/audio/breathing-affirmations/motivation-{i}.mp3" for i in range(1,9)}|{"static/breathing_lotus_night_background.jpg"}
    assert after["static/breathing_lotus_night_background.jpg"]=="6f4ce792e7b8ae88c32049f777dcdb715baa7cb9908a12eaa4b3140779bbf309"
    assert before.keys()<=after.keys()
    assert before['static/js/breathing_audio_engine.js']==after['static/js/breathing_audio_engine.js']
    assert before['static/golden_lotus.js']==after['static/golden_lotus.js']
    js=(tmp_path/'static/js/breathing_bubble_controller.js').read_text()
    html=(tmp_path/'breathing_hub/breathing_bubble.html').read_text()
    assert 'data-bb-view="library"' in html
    assert 'bbWrittenBtn' in html and 'bbSpokenBtn' in html
    assert 'setLibraryView(\'session\')' in js
    assert 'source.connect(audio.voiceBus);' in js
    versions=json.loads(re.search(r'const ANEIRA_BREATH_RECORDING_VERSIONS=(\{[^;]+\});',js)[1])
    assert len(versions)==40
    assert "phaseCuesEnabled:false," in js
    assert "playTransitionCue(p.key)" in js
    assert "s.prefs.phase_cues_enabled=false;" not in js
    assert "freq=783.99" in js and "dur=.95,volume=.014" in js
    assert "ocean_waves:" in js and "night_sky:" in js
    assert "motivation" in (tmp_path/"breathing_hub/service.py").read_text()
    for name,version in versions.items():
        assert digest(tmp_path/'static/audio/breathing-affirmations'/f'{name}.mp3').startswith(version)
    subprocess.run(['node','--check',str(tmp_path/'static/js/breathing_bubble_controller.js')],check=True)
    install_breathing_focus(tmp_path)
    assert after=={str(p.relative_to(tmp_path)):digest(p) for p in tmp_path.rglob('*') if p.is_file()}

def test_focus_theme_scope():
    from aneira_luxury_presentation import decorate_html
    html=b'<html lang="en" data-aneira-breathing-library="true" data-aneira-theme="charcoal"><head><meta name="theme-color" content="#2D1E3E"></head></html>'
    for theme in ('charcoal','amethyst','botanical'):
        rendered=decorate_html(html,'/breathing-bubble/',theme)
        assert ('data-aneira-theme="'+theme+'"').encode() in rendered
        assert b'/static/luxury/master.css' not in rendered

def test_transition_ding_exact_settings_and_phase_gate(tmp_path):
    """The public-source short tone is fixed pitch; only inhale/exhale trigger it."""
    from aneira_breathing_luxury import install_breathing_luxury
    from aneira_breathing_focus import install_breathing_focus
    unpack_original(tmp_path)
    install_breathing_luxury(tmp_path)
    install_breathing_focus(tmp_path)
    original=(tmp_path/'static/golden_lotus.js').read_text()
    assert 'tone(783.99,now,.95,.014)' in original
    assert "osc.type='sine'" in original
    assert 'filter.frequency.value=1800' in original
    js=(tmp_path/'static/js/breathing_bubble_controller.js').read_text()
    begin=js.index('const TRANSITION_CUE_KEY=')
    end=js.index('function enter(silent=false)',begin)
    cue=tmp_path/'transition-cue-test.js'
    cue.write_text(js[begin:end])
    script=r'''
const assert=require('assert'),fs=require('fs'),vm=require('vm');
let events=[],settings={};
function param(label){return{
setValueAtTime:(v,t)=>events.push([label,'set',v,t]),
exponentialRampToValueAtTime:(v,t)=>events.push([label,'ramp',v,t])
}}
const cueBus={name:'existingCueBus'};
const ctx={currentTime:10,createOscillator(){return{frequency:param('frequency'),connect(){},start(t){events.push(['start',this.type,t])},stop(t){events.push(['stop',t])},disconnect(){}}},createGain(){return{gain:param('gain'),connect(dest){if(dest===cueBus)events.push(['cueBus'])},disconnect(){}}},createBiquadFilter(){return{frequency:{value:0},connect(){},disconnect(){}}}};
const engine={ctx,cueBus,isMuted:false,isRunning:true,activeCues:new Set()};
const sandbox={audio:engine,localStorage:{getItem:k=>settings[k],setItem:(k,v)=>settings[k]=v}};
vm.createContext(sandbox);
vm.runInContext(fs.readFileSync(process.argv[1],'utf8'),sandbox);
for(const phase of ['settle_in','hold_full','hold_empty','inhale_topup','complete'])vm.runInContext('playTransitionCue('+JSON.stringify(phase)+')',sandbox);
assert.equal(events.length,0);
for(const phase of ['inhale','exhale']){
 events=[];vm.runInContext('playTransitionCue('+JSON.stringify(phase)+')',sandbox);
 assert.deepEqual(events.filter(e=>e[0]==='frequency'),[['frequency','set',783.99,10.02]]);
 assert.deepEqual(events.filter(e=>e[0]==='gain'),[['gain','set',.0001,10.02],['gain','ramp',.014,10.15],['gain','ramp',.0001,10.969999999999999]]);
 assert(events.some(e=>e[0]==='start'&&e[1]==='sine'));
 assert(events.some(e=>e[0]==='cueBus'));
}
assert.equal(engine.activeCues.size,2);
events=[];engine.isMuted=true;vm.runInContext('playTransitionCue("inhale")',sandbox);assert.equal(events.length,0);
engine.isMuted=false;vm.runInContext('setTransitionCue(false);playTransitionCue("exhale")',sandbox);assert.equal(events.length,0);
assert.equal(settings.aneira_breath_transition_ding,'off');
'''
    subprocess.run(['node','-e',script,str(cue)],check=True)
