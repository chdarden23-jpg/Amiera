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
    assert after.keys()-before.keys()=={f"static/audio/breathing-affirmations/motivation-{i}.mp3" for i in range(1,9)}|{"static/breathing_lotus_night_background.jpg","static/breathing_selection_home_approved.jpg"}|{'static/breathing_ringed_lotus.jpg', 'static/breathing_kintsugi_transparent.png', 'static/breathing_winged_transparent.png', 'static/breathing_cave_waterfall.jpg', 'static/breathing_solar_orb.jpg', 'static/breathing_solar_sanctuary.jpg', 'static/breathing_blossom_canal.jpg', 'static/breathing_sunlit_waterfall.jpg', 'static/breathing_forest_stream.jpg', 'static/breathing_firefly_forest.jpg', 'static/breathing_aneira_herself.jpg', 'static/breathing_starry_cherry.jpg', 'static/breathing_firefly_forest_waterfalls.jpg'}
    assert after["static/breathing_selection_home_approved.jpg"]=="25fa1c42698df4fd0c766f02432a6f3fb0ba7ec0d02ed60ffe45ed3f06aaf42f"
    assert after["static/breathing_lotus_night_background.jpg"]=="3caef440a7aa3b9fcaa745bd72846067a38810a04b83d8e799fb70393c1c3b85"
    for name,expected in {'breathing_aneira_herself.jpg': 'a78285b826eb2b2fb2da816bf6ed9dca1b52a88abc4a96aaaa59a13038ccf0a4', 'breathing_blossom_canal.jpg': '3c849b6d411c2235193c24b37c13fe4862698278290e726649b386689113aa90', 'breathing_cave_waterfall.jpg': '86ae56e0a8f749fbb1535c42d8b57270725d666da4326dd35c98c933bab70ab4', 'breathing_firefly_forest.jpg': '1d711da7bf4b8da2214ee305861961bc6aa3a2fd4209809c048dc3f33a3e9670', 'breathing_firefly_forest_waterfalls.jpg': '6e10eaf68693a48c8eac99028be03b9a7118e73d71a5becdc54c8f4a6d456832', 'breathing_forest_stream.jpg': 'edd9c9333940ea4fb9bfece711868ca6d361f1ecac2b914e9e5e9ac8d3b5c512', 'breathing_kintsugi_transparent.png': '72b7328d48a9e738ff2cbbd192b2e68e5f722f04474035621966aa2251e6ff7f', 'breathing_ringed_lotus.jpg': '998cf67268dad03c884323872bb51404ece7f5f55b9b7b9b0780aea34fd7217f', 'breathing_solar_orb.jpg': 'b01f975a3c12ea29345cca6819b38911d9353478479a8d6c926878d7fa19cd23', 'breathing_solar_sanctuary.jpg': '4ef27f02e0a1c8048d403074c46a20b2d9cdfc7e55fc8ece4b25d232e760e578', 'breathing_starry_cherry.jpg': 'e83f146ed11970bcd87c12e1051f346e6856b1c3fa078c3c60c5c8f76cd6cbe7', 'breathing_sunlit_waterfall.jpg': 'b7099d67732ce210f9dccf4506acb8c87f11bc1a0845d5a1acac4cb184feb4a4', 'breathing_winged_transparent.png': '3e3282a9390a9977bd56205cba8fe1cb65129017f248d55812f7fcdd27b32c5b'}.items():
        assert after["static/"+name]==expected
    assert all('static/'+name not in after for name in ('breathing_kintsugi_mask.png','breathing_winged_mask.png','breathing_rose_quartz_heart.jpg','breathing_winged_heart.jpg'))
    from PIL import Image
    for name in ('breathing_kintsugi_transparent.png','breathing_winged_transparent.png'):
        with Image.open(tmp_path/'static'/name) as image:
            assert image.mode=='RGBA' and image.size==(1536,1536)
            assert image.getchannel('A').getextrema()==(0,255)
            assert image.getpixel((0,0))[3]==0
    assert before.keys()<=after.keys()
    assert before['static/js/breathing_audio_engine.js']==after['static/js/breathing_audio_engine.js']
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
    assert "phaseCuesEnabled:false," in js
    assert "playTransitionCue(p.key)" in js
    assert "s.prefs.phase_cues_enabled=false;" not in js
    assert "freq=783.99" in js and "dur=.95,volume=.014" in js
    assert "ocean_waves:" in js and "night_sky:" in js and "winged_heart:" in js
    assert "firefly_forest_waterfalls:" in js and 'data-visual="winged_heart"' in html
    assert all(name in html for name in ("breathing_kintsugi_transparent.png","breathing_winged_transparent.png"))
    assert "bb-kintsugi-seam-light" in html and "bb-new-kintsugi-seams" in html
    assert html.count('class="bb-heart-fixed-art"')==2
    assert html.count('class="bb-heart-orbit-particles"')==2
    assert "bb-owner-sphere" not in html
    css=(tmp_path/'static/css/breathing_bubble.css').read_text()
    stationary=re.search(r'\.bb-heart-fixed-art\{([^}]+)\}',css)[1]
    assert all(name+":" not in stationary for name in ("filter","transform","opacity"))
    assert "scale(calc(1 + .36 * var(--breath,0)))" in css
    assert "bb-heart-rim-shimmer" in css
    assert "opacity:calc(.04 + .96 * var(--breath,0))" in css
    assert html.count('class="bb-heart-radiant-rim"')==2
    assert "bb-kintsugi-rim-gradient" in html and "bb-winged-rim-gradient" in html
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
