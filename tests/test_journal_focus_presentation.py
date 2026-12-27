"""The member journal presentation must not change response logic or artwork."""
from hashlib import sha256
from pathlib import Path
import subprocess
from test_breathing_engine_repair_20261220 import unpack_original

def hashes(root):
    return {str(p.relative_to(root)):sha256(p.read_bytes()).hexdigest() for p in root.rglob('*') if p.is_file()}

def test_native_journal_installer_is_presentation_only(tmp_path):
    from aneira_journal_transport_install import install_journal_transport
    from aneira_sessions_master import install_sessions_master
    from aneira_journal_focus import install_journal_focus
    unpack_original(tmp_path)
    install_journal_transport(tmp_path)
    install_sessions_master(tmp_path)
    before=hashes(tmp_path)
    install_journal_focus(tmp_path)
    after=hashes(tmp_path)
    assert {k for k in before if before[k]!=after.get(k)}=={'interactive_journal.html'}
    assert after.keys()-before.keys()=={'static/journal-focus/journal_focus.css','static/journal-focus/journal_focus.js'}
    html=(tmp_path/'interactive_journal.html').read_text()
    assert html.count('id="aneira-journal-focus"')==1
    assert '/interactive-journaling.js' in html
    assert 'id="freestyle-voice-rate"' in html
    subprocess.run(['node','--check',str(tmp_path/'static/journal-focus/journal_focus.js')],check=True)
    install_journal_focus(tmp_path)
    assert hashes(tmp_path)==after
