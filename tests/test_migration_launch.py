"""Safety tests: import startup coordinator without starting the application."""
import os
import sys
import types
from pathlib import Path
import pytest

SOURCE=Path(__file__).resolve().parents[1]/'migration'/'launch.py'

def _launcher():
    source=SOURCE.read_text(encoding='utf-8')
    source=source.replace('app = _load_app()', '# app = _load_app()')
    sys.path.insert(0,str(SOURCE.parents[1]))
    m=types.ModuleType('migration_launch_test')
    exec(compile(source,str(SOURCE),'exec'),m.__dict__)
    return m

def test_disabled_has_no_side_effects(monkeypatch):
    m=_launcher()
    monkeypatch.delenv('ANEIRA_MIGRATION_MODE',raising=False)
    monkeypatch.delenv('ANEIRA_POSTGRES_DSN',raising=False)
    m._run_migration()

def test_reject_unknown_mode(monkeypatch):
    m=_launcher()
    monkeypatch.setenv('ANEIRA_MIGRATION_MODE','invalid')
    with pytest.raises(RuntimeError,match='Invalid'):
        m._run_migration()

def test_rehearsal_archives_and_verifies_before_transferring(monkeypatch):
    m=_launcher()
    monkeypatch.setenv('ANEIRA_MIGRATION_MODE','rehearsal')
    monkeypatch.setenv('ANEIRA_POSTGRES_DSN','postgresql://example')
    monkeypatch.setenv('ANEIRA_DB_BACKEND','sqlite')
    from migration import offservice
    events=[]
    monkeypatch.setattr(m,'_verified_snapshots', lambda _: (Path('/tmp'),Path('/tmp/a'),Path('/tmp/b'),
        {'main':{'sha256':'a'},'education':{'sha256':'b'}}))
    monkeypatch.setattr(m,'_save_json',lambda *args:None)
    monkeypatch.setattr(offservice,'store_and_verify',lambda *args:events.append('archive') or 'id')
    monkeypatch.setattr(m.migrate,'copy_to_pg',lambda *args,**kwargs:events.append('transfer') or {})
    m._run_migration()
    assert events==['archive','transfer']
    assert os.environ['ANEIRA_DB_BACKEND']=='sqlite'


def test_final_requires_freeze(monkeypatch):
    m=_launcher()
    monkeypatch.setenv('ANEIRA_MIGRATION_MODE','final')
    monkeypatch.setenv('ANEIRA_POSTGRES_DSN','postgresql://example')
    monkeypatch.setenv('ANEIRA_OFFSERVICE_BACKUP_VERIFIED','1')
    monkeypatch.delenv('ANEIRA_MIGRATION_WRITE_FREEZE',raising=False)
    monkeypatch.setattr(m,'_already_verified',lambda _:False)
    with pytest.raises(RuntimeError,match='write freeze'):
        m._run_migration()

def test_existing_verified_postgres_never_migrates_twice(monkeypatch):
    m=_launcher()
    monkeypatch.setenv('ANEIRA_MIGRATION_MODE','final')
    monkeypatch.setenv('ANEIRA_POSTGRES_DSN','postgresql://example')
    monkeypatch.setenv('ANEIRA_MIGRATION_WRITE_FREEZE','1')
    monkeypatch.setattr(m,'_already_verified',lambda _:True)
    monkeypatch.setattr(m,'_verified_snapshots',lambda _:pytest.fail('backup rerun'))
    m._run_migration()
    assert os.environ['ANEIRA_DB_BACKEND']=='postgres'
    assert os.environ['ANEIRA_MIGRATION_WRITE_FREEZE']=='1'

def test_no_dsn_blocks_rehearsal(monkeypatch):
    m=_launcher()
    monkeypatch.setenv('ANEIRA_MIGRATION_MODE','rehearsal')
    monkeypatch.setenv('ANEIRA_DB_BACKEND','sqlite')
    monkeypatch.delenv('ANEIRA_POSTGRES_DSN',raising=False)
    with pytest.raises(RuntimeError,match='ANEIRA_POSTGRES_DSN'):
        m._run_migration()
