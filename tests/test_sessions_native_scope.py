"""Owner-authorized native journal modes must not replace any other existing code."""
from hashlib import sha256
from pathlib import Path
from test_breathing_engine_repair_20261220 import unpack_original
import subprocess

def hashes(root):
    return {str(p.relative_to(root)):sha256(p.read_bytes()).hexdigest() for p in root.rglob('*') if p.is_file()}

def test_only_new_journal_presentation_assets(tmp_path):
    from aneira_journal_transport_install import install_journal_transport
    from aneira_sessions_master import install_sessions_master
    from aneira_journal_focus import install_journal_focus
    from aneira_sessions_native import install_sessions_native
    unpack_original(tmp_path)
    install_journal_transport(tmp_path)
    install_sessions_master(tmp_path)
    install_journal_focus(tmp_path)
    baseline=hashes(tmp_path)
    install_sessions_native(tmp_path)
    after=hashes(tmp_path)
    assert {k for k in baseline if baseline[k]!=after.get(k)}=={'interactive_journal.html','interactive_journal.js'}
    assert after.keys()-baseline.keys()=={'static/sessions-native/sessions_native.css','static/sessions-native/sessions_native.js','static/sessions-native/zen.js','static/sessions-native/zen-reflection.mp3'}
    html=(tmp_path/'interactive_journal.html').read_text()
    assert html.count('id="aneira-sessions-native"')==1
    assert html.count('id="aneira-sessions-zen"')==1
    assert sha256((tmp_path/'static/sessions-native/zen-reflection.mp3').read_bytes()).hexdigest()=='f0ea436430bbf2d4f68d6962290e3767b68cf9966948b4ea397a4fc51cb1dd00'
    subprocess.run(['node','--check',str(tmp_path/'static/sessions-native/zen.js')],check=True)
    assert html.count('id="aneira-journal-focus"')==1
    assert '/interactive-journaling.js' in html
    assert 'data-aneira-reply-playback="off"' in html
    assert 'id="freestyle-voice-rate"' not in html
    assert 'id="freestyle-style"' in html and 'id="freestyle-memory-review"' in html
    journal_js=(tmp_path/'interactive_journal.js').read_text()
    assert 'speechSynthesis' not in journal_js and 'freestyle-listen' not in journal_js
    assert 'freestyle-memory-enabled' in journal_js and 'freestyle-detail' in journal_js
    subprocess.run(['node','--check',str(tmp_path/'interactive_journal.js')],check=True)
    script=(tmp_path/'static/sessions-native/sessions_native.js').read_text()
    assert "['hub','guided','gratitude'].includes(mode)" in script
    assert "get('via')==='dv-hub'" in script
    assert "'Change Question'" in script
    subprocess.run(['node','--check',str(tmp_path/'static/sessions-native/sessions_native.js')],check=True)
    install_sessions_native(tmp_path)
    assert hashes(tmp_path)==after
