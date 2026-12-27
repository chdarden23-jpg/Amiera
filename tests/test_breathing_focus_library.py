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
    assert after.keys()-before.keys()=={f"static/audio/breathing-affirmations/motivation-{i}.mp3" for i in range(1,9)}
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
