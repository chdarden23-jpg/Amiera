import pytest
from install import InstallationError, patch_goal_html, patch_goal_tracker


def test_html_patch_approved_anchor():
    text='''<html><head><link rel="stylesheet" href="/goals/tracker.css"><script src="/goals/tracker.js" defer></script></head><body><main><h1>My Goals &amp; Progress</h1><section id="goals" aria-label="Your goals"></section></main></body></html>'''
    result=patch_goal_html(text)
    assert 'id="aai-intelligence"' in result
    assert 'href="/goals/aai.css"' in result
    assert 'class="aai-match"' in result
    assert 'aai-approved-banner' in result
    assert 'aai-original-lotus' in result
    assert 'aai-approved-footer' in result
    assert result.count('data-aai-tool=') == 2
    assert result.count('id="goals"')==1
    with pytest.raises(InstallationError):
        patch_goal_html(result)


def test_goal_tracker_patch_guard():
    src='''    @router.get('/goals/{asset}',include_in_schema=False)
    if asset not in ('tracker.css','tracker.js'):raise HTTPException(404)
            if g.status==GoalStatus.ACTIVE and g.goal_id not in {c.goal_id for c in cards}:
                # Existing active records remain editable in the drawer, without rewriting their saved status.
                section='someday'
            else:section=g.status.value
    obj={'status':('paused' if p.status=='paused' else state.status.value)}
    owners,old=target[0]'''
    fixed=patch_goal_tracker(src)
    assert 'install_achievement_intelligence(router' in fixed
    assert "'aai.css','aai.js'" in fixed
    assert 'original_routines_art' in fixed
    assert '/goals/approved-art/{asset}' in fixed
    assert "p.status.value if isinstance" in fixed
    with pytest.raises(InstallationError):
        patch_goal_tracker(fixed)


def _local_checkout_fixture(tmp_path):
    repo = tmp_path / 'Amiera'
    html = '<!doctype html><html><head><link rel="stylesheet" href="/goals/tracker.css"><script src="/goals/tracker.js" defer></script></head><body><main><h1>My Goals &amp; Progress</h1><section id="goals" aria-label="Your goals"></section></main></body></html>'
    tracker = '''    @router.get('/goals/{asset}',include_in_schema=False)
    if asset not in ('tracker.css','tracker.js'):raise HTTPException(404)
            if g.status==GoalStatus.ACTIVE and g.goal_id not in {c.goal_id for c in cards}:
                # Existing active records remain editable in the drawer, without rewriting their saved status.
                section='someday'
            else:section=g.status.value
    obj={'status':('paused' if p.status=='paused' else state.status.value)}
    owners,old=target[0]'''
    paths = {
        'aneira_goal_tracker_live.py': tracker,
        'goal_program/index.html': html,
        'goal_program/tracker.css': 'existing tracker css — must remain untouched',
        'goal_program/tracker.js': 'existing tracker js — must remain untouched',
        'aneira_goal_engine/engine.py': 'existing engine — must remain untouched',
        'aneira_routines_luxe.css': 'approved routine css — must remain untouched',
        'aneira_routines_design_assets.base64.txt': 'approved art archive — must remain untouched',
        'static/checkin-master/approved.css': 'approved checkin css — must remain untouched',
    }
    for path, data in paths.items():
        target=repo/path
        target.parent.mkdir(parents=True,exist_ok=True)
        target.write_text(data,encoding='utf-8')
    return repo,paths


def test_real_file_installer_dry_run_then_apply_with_backup(tmp_path):
    from install import install
    repo,original=_local_checkout_fixture(tmp_path)
    pre=install(repo,False,None)
    assert pre['status']=='validated_read_only'
    assert len(pre['changed_files_if_applied'])==8
    assert not (repo/'aneira_aai/core.py').exists()
    assert (repo/'aneira_goal_tracker_live.py').read_text()==original['aneira_goal_tracker_live.py']
    backup=tmp_path/'backups'
    result=install(repo,True,backup)
    assert result['status']=='installed_to_local_checkout' and result['deployed'] is False
    assert (backup/'aneira_goal_tracker_live.py').read_text()==original['aneira_goal_tracker_live.py']
    assert (backup/'goal_program/index.html').read_text()==original['goal_program/index.html']
    assert (repo/'aneira_aai/core.py').is_file()
    assert (repo/'aneira_aai/art.py').is_file()
    for old in ['goal_program/tracker.css','goal_program/tracker.js',
                'aneira_goal_engine/engine.py','aneira_routines_luxe.css',
                'aneira_routines_design_assets.base64.txt',
                'static/checkin-master/approved.css']:
        assert (repo/old).read_text()==original[old]


def test_real_file_installer_refuses_rerun_and_incompatible_source(tmp_path):
    from install import install
    repo,original=_local_checkout_fixture(tmp_path)
    (repo/'aneira_goal_tracker_live.py').write_text('new incompatible app')
    with pytest.raises(InstallationError):
        install(repo,False,None)
    assert not (repo/'aneira_aai/core.py').exists()
