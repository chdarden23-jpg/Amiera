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
    allowed_changed={
        'breathing_hub/breathing_bubble.html','static/css/breathing_bubble.css',
        'static/js/breathing_bubble_controller.js','breathing_hub/service.py',
        'static/js/breathing_audio_engine.js',
    }
    allowed_changed|={k for k in before if k.startswith('static/audio/breathing-affirmations/') and k.endswith('.mp3')}
    assert changed <= allowed_changed
    expected_assets = {'ANEIRA-meditating-figure.png': 'b8cd4c498dd462bcebfb6510a1332d2ad1aea4d4aeb9a337780c1d7573e03907', 'ANEIRA_true_circle_breathing_bubble.png': '7197330b3a758e2ac72f1f1dab57f822c131b5e673d02449f4c6b01947ae1701', 'rose-quartz-breathing-bubble.png': 'e8bb1605cd3c20f0dc8d9cf5a5d5732dc4ce55d7ef8790ebc7121dfc4db80092', 'winged-heart-breathing-bubble.png': 'c767bd743adab5e0aabcf4986d969b47fef85e8662e52f9a636fedc344d192c6', 'breathing_blossom_canal.jpg': '3c849b6d411c2235193c24b37c13fe4862698278290e726649b386689113aa90', 'breathing_cave_waterfall.jpg': '86ae56e0a8f749fbb1535c42d8b57270725d666da4326dd35c98c933bab70ab4', 'breathing_firefly_forest.jpg': '1d711da7bf4b8da2214ee305861961bc6aa3a2fd4209809c048dc3f33a3e9670', 'breathing_firefly_forest_waterfalls.jpg': '6e10eaf68693a48c8eac99028be03b9a7118e73d71a5becdc54c8f4a6d456832', 'breathing_forest_stream.jpg': 'edd9c9333940ea4fb9bfece711868ca6d361f1ecac2b914e9e5e9ac8d3b5c512', 'breathing_solar_sanctuary.jpg': '4ef27f02e0a1c8048d403074c46a20b2d9cdfc7e55fc8ece4b25d232e760e578', 'breathing_starry_cherry.jpg': 'e83f146ed11970bcd87c12e1051f346e6856b1c3fa078c3c60c5c8f76cd6cbe7', 'breathing_sunlit_waterfall.jpg': 'b7099d67732ce210f9dccf4506acb8c87f11bc1a0845d5a1acac4cb184feb4a4', 'breathing_selection_frame.png': 'f7be0f9bbde49ffd33f27d265e626c4b63733ecc6f3bb22b7d1afc1a1b20bd3a', 'breathing_lotus_night_background.jpg': '3caef440a7aa3b9fcaa745bd72846067a38810a04b83d8e799fb70393c1c3b85'}
    assert after.keys()-before.keys()=={f"static/audio/breathing-affirmations/motivation-{i}.mp3" for i in range(1,9)}|{"static/"+name for name in expected_assets}
    for name,expected in expected_assets.items():
        assert after["static/"+name]==expected
    assert all("static/"+name not in after for name in ("breathing_kintsugi_transparent.png","breathing_winged_transparent.png","breathing_ringed_lotus.jpg","breathing_solar_orb.jpg","breathing_aneira_herself.jpg","locked_golden_lotus.jpg","locked_rose_quartz_heart.jpg","locked_winged_heart.jpg","locked_aneira_herself.jpg"))
    assert before.keys()<=after.keys()
    assert digest(Path(__file__).resolve().parents[1]/'breathing_audio_engine.js')==after['static/js/breathing_audio_engine.js']
    assert before['static/golden_lotus.js']==after['static/golden_lotus.js']
    js=(tmp_path/'static/js/breathing_bubble_controller.js').read_text()
    html=(tmp_path/'breathing_hub/breathing_bubble.html').read_text()
    assert "installBreathingSelectorMaster" in js
    assert "bb-master-preview" in js
    assert 'data-bb-view="library"' in html
    assert 'bbWrittenBtn' in html and 'bbSpokenBtn' in html
    assert 'setLibraryView(\'session\')' in js
    assert 'source.connect(audio.voiceBus);' in js
    versions=json.loads(re.search(r'const ANEIRA_BREATH_RECORDING_VERSIONS=(\{[^;]+\});',js)[1])
    assert len(versions)==40
    assert "phaseCuesEnabled:s.prefs.phase_cues_enabled," in js
    assert "playTransitionCue(p.key)" in js
    assert "s.prefs.phase_cues_enabled=false;" not in js
    assert "freq=phase==='inhale'?783.99:587.33" in js
    assert "dur=.95,volume=.032" in js
    assert "winged_heart:" in js and "aneira_herself:" in js
    assert "firefly_forest_waterfalls:" in js and 'data-visual="winged_heart"' in html
    assert html.count('class="bb-locked-master"')==4
    assert all(name in html for name in ("ANEIRA_true_circle_breathing_bubble.png","rose-quartz-breathing-bubble.png","winged-heart-breathing-bubble.png","ANEIRA-meditating-figure.png"))
    assert "bb-heart-radiant-rim" not in html and "bb-heart-fixed-art" not in html
    css=(tmp_path/'static/css/breathing_bubble.css').read_text()
    stationary=re.search(r'\.bb-locked-master\{([^{}]+)\}',css)[1]
    assert all(name+":" not in stationary for name in ("filter","transform","opacity","clip-path"))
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

def test_filled_aura_scale_and_color():
    subprocess.run(['node', str(Path(__file__).with_name('test_breathing_light_engine.js'))], check=True)

def test_recorded_ambience_playback_and_loop():
    subprocess.run(['node', str(Path(__file__).with_name('test_breathing_recorded_ambience.js'))], check=True)

def test_transition_ding_exact_settings_and_phase_gate(tmp_path):
    """The public-source short tone is fixed pitch; only inhale/exhale trigger it."""
    from aneira_breathing_luxury import install_breathing_luxury
    from aneira_breathing_focus import install_breathing_focus
    unpack_original(tmp_path)
    install_breathing_luxury(tmp_path)
    install_breathing_focus(tmp_path)
    original=(tmp_path/'static/golden_lotus.js').read_text()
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
 const freq=phase==='inhale'?783.99:587.33;
 assert.deepEqual(events.filter(e=>e[0]==='frequency'),[['frequency','set',freq,10.02]]);
 assert.deepEqual(events.filter(e=>e[0]==='gain'),[['gain','set',.0001,10.02],['gain','ramp',.032,10.15],['gain','ramp',.0001,10.969999999999999]]);
 assert(events.some(e=>e[0]==='start'&&e[1]==='sine'));
 assert(events.some(e=>e[0]==='cueBus'));
}
assert.equal(engine.activeCues.size,2);
events=[];engine.isMuted=true;vm.runInContext('playTransitionCue("inhale")',sandbox);assert.equal(events.length,0);
engine.isMuted=false;vm.runInContext('setTransitionCue(false);playTransitionCue("exhale")',sandbox);assert.equal(events.length,0);
assert.equal(settings.aneira_breath_transition_ding,'off');
'''
    subprocess.run(['node','-e',script,str(cue)],check=True)
