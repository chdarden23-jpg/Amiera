"""Reproduce the isolated, synthetic-account Sleep Suite regression checks."""
import ast
import base64
import hashlib
import io
import os
import pathlib
import shutil
import subprocess
import sys
import zipfile
import pytest

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
from aneira_sleep_optimization import install_sleep_optimization


def payload(path, name):
    src = path.read_text(encoding='utf-8')
    node = next(n for n in ast.parse(src).body if isinstance(n, ast.Assign)
                and any(isinstance(t, ast.Name) and t.id == name for t in n.targets))
    return ast.literal_eval(node.value)


@pytest.fixture(scope='module')
def extracted(tmp_path_factory):
    root = tmp_path_factory.mktemp('sleep-bundle')
    with (root / 'payload.zip').open('wb') as handle:
        for path, name in [(REPO/'aneira_embedded_bundle.py','PAYLOAD_PART_ONE'),
                           (REPO/'aneira_assets.py','PAYLOAD_PART_TWO')]:
            segment = payload(path, name)
            for i in range(0, len(segment), 65535):
                handle.write(base64.b85decode(segment[i:i+65535]))
    with zipfile.ZipFile(root/'payload.zip') as z:
        assert z.testzip() is None
        z.extractall(root)
    (root/'payload.zip').unlink()
    before = {str(f.relative_to(root)): hashlib.sha256(f.read_bytes()).hexdigest()
              for f in root.rglob('*') if f.is_file()}
    install_sleep_optimization(root)
    after = {str(f.relative_to(root)): hashlib.sha256(f.read_bytes()).hexdigest()
             for f in root.rglob('*') if f.is_file()}
    assert set(before) <= set(after)
    added=set(after)-set(before)
    assert added and all(x.startswith("static/audio/aneira-new/") for x in added)
    assert "static/audio/aneira-new/manifest.json" in added
    changed = {p for p in before if before[p] != after[p]}
    assert len(changed) == 7
    assert all(not p.startswith(('static/audio/','static/images/')) for p in changed)
    return root


def test_assets_and_catalog(extracted, monkeypatch):
    monkeypatch.syspath_prepend(str(extracted))
    from sleep_suite.catalog import ENVIRONMENTS, REALMS, MASTER_STEM_IDS
    assert (len(ENVIRONMENTS), len(REALMS), len(MASTER_STEM_IDS)) == (66, 6, 21)
    for e in ENVIRONMENTS:
        for suffix in ('','__mid','__near','__depth'):
            assert (extracted/'static/images/sleep_scenes'/f"{e['id']}{suffix}.webp").is_file()
    for stem in MASTER_STEM_IDS:
        assert (extracted/'static/audio/sleep_stems'/f'{stem}.m4a').is_file()


def test_repository(extracted, tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(extracted))
    monkeypatch.setenv('ANEIRA_DB_BACKEND','sqlite')
    from sleep_suite.catalog import ENVIRONMENTS
    from sleep_suite.repository import SleepSuiteRepository
    repo = SleepSuiteRepository(tmp_path/'synthetic.sqlite')
    eid = ENVIRONMENTS[0]['id']
    mix = repo.create_mix('a','Original',eid,{'primary':.05,'mask_color':'green','secondary_stem':'green_horizon'},780)
    assert repo.toggle_favorite('a',eid) and not repo.favorites('b')
    assert repo.update_mix('b',mix['id'],{'name':'Other'}) is None
    edited = repo.update_mix('a',mix['id'],{'name':'Renamed'})
    assert edited['id']==mix['id'] and edited['mix']==mix['mix']
    updated = repo.update_mix('a',mix['id'],{'mix':{'primary':.17,'mask_color':'green'},'warmth_lpf_hz':900})
    assert updated['mix']['primary']==.17 and updated['warmth_lpf_hz']==900
    saved = repo.save_last_mix('a',eid,updated['mix'],900,eid)
    assert saved['last_played_environment_id']==eid and repo.get_last_mix('a')==saved and repo.get_last_mix('b') is None
    assert repo.log('a',dict(environment_id=eid,custom_mix_id=mix['id'],duration_listened_sec=60))
    assert repo.delete_mix('a',mix['id']) and not repo.delete_mix('b',mix['id'])


def test_audio(extracted):
    if not shutil.which('node'):
        pytest.skip('Node.js required for JavaScript playback regression')
    subprocess.run(['node',str(REPO/'tests/sleep_suite_audio_regression.js'),str(extracted/'static/js/sleep_audio_engine.js')],check=True)
