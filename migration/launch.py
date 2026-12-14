"""ANEIRA Render-mounted no-Shell migration bootstrap.

Start command after review: uvicorn migration.launch:app --host 0.0.0.0 --port $PORT
Defaults to off; does not expose any migration HTTP endpoint.
"""
from __future__ import annotations
import datetime as dt
import json
import os
import secrets
import stat
from pathlib import Path
from migration import migrate, snapshot

_BACKUP_ROOT = Path('/var/data/aneira_migration_backups')


def _source_paths():
    main = Path(os.environ.get('ANEIRA_DATABASE') or '/var/data/aneira.sqlite3')
    if not main.is_absolute() or not main.resolve().is_relative_to(Path('/var/data').resolve()):
        raise RuntimeError('Refusing migration from a non-persistent SQLite path')
    education = main.with_name('aneira_education.sqlite3')
    if not main.is_file() or not education.is_file():
        raise RuntimeError('Both live SQLite databases must exist before migration')
    return main, education


def _dsn():
    dsn = os.environ.get('ANEIRA_POSTGRES_DSN')
    if not dsn:
        raise RuntimeError('ANEIRA_POSTGRES_DSN is required')
    return dsn


def _already_verified(dsn):
    import psycopg
    from psycopg.errors import UndefinedTable
    with psycopg.connect(dsn, connect_timeout=10) as conn:
        try:
            with conn.cursor() as cur:
                cur.execute('SELECT status FROM public.aneira_migration_control WHERE id=1')
                row = cur.fetchone()
        except UndefinedTable:
            conn.rollback()
            return False
    if row is None:
        return False
    if row[0] != 'verified':
        raise RuntimeError('PostgreSQL migration marker is invalid')
    return True


def _backup_folder(phase):
    if _BACKUP_ROOT.is_symlink():
        raise RuntimeError('Backup root cannot be a symlink')
    _BACKUP_ROOT.mkdir(mode=0o700, parents=True, exist_ok=True)
    _BACKUP_ROOT.chmod(0o700)
    stamp = dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S')
    path = _BACKUP_ROOT / (phase + '_' + stamp + '_' + secrets.token_hex(6))
    path.mkdir(mode=0o700)
    return path


def _save_json(path, obj):
    with path.open('x', encoding='utf-8') as fp:
        os.chmod(path, stat.S_IRUSR | stat.S_IWUSR)
        json.dump(obj, fp, indent=2, ensure_ascii=False)
        fp.flush()
        os.fsync(fp.fileno())


def _verified_snapshots(phase):
    main, education = _source_paths()
    dest = _backup_folder(phase)
    bmain = dest / 'aneira_main_snapshot.sqlite3'
    bedu = dest / 'aneira_education_snapshot.sqlite3'
    snapshot.snapshot(main, bmain)
    snapshot.snapshot(education, bedu)
    inspected = migrate.inspect_both(bmain, bedu)
    manifest = {'format': 'aneira-sqlite-backup-v1', 'sources': {}}
    for key, filepath in (('main', bmain), ('education', bedu)):
        info = inspected[key]
        manifest['sources'][key] = {
            'file': str(filepath), 'sha256': info['sha256'],
            'tables': {t: {'count': v['count'], 'digest': v['digest']}
                       for t, v in info['tables'].items()},
            'integrity_check': 'ok', 'foreign_key_violations': 0
        }
    _save_json(dest / 'verified_manifest.json', manifest)
    migrate.verify_manifest(inspected, manifest)
    return dest, bmain, bedu, inspected


def _run_migration():
    mode = os.environ.get('ANEIRA_MIGRATION_MODE', 'off').lower().strip()
    if mode == 'off':
        return
    if mode not in ('rehearsal', 'final'):
        raise RuntimeError('Invalid ANEIRA_MIGRATION_MODE')
    if mode == 'rehearsal' and os.environ.get('ANEIRA_DB_BACKEND', 'sqlite').lower() == 'postgres':
        raise RuntimeError('Cannot rehearse while PostgreSQL is live')
    dsn = _dsn()
    if mode == 'final' and _already_verified(dsn):
        os.environ['ANEIRA_DB_BACKEND'] = 'postgres'
        os.environ.pop('ANEIRA_MIGRATION_WRITE_FREEZE', None)
        print('ANEIRA MIGRATION: verified existing PostgreSQL; startup continues.', flush=True)
        return
    if mode == 'final':
        if os.environ.get('ANEIRA_OFFSERVICE_BACKUP_VERIFIED') != '1':
            raise RuntimeError('Final cutover prohibited without verified off-service backups')
        if os.environ.get('ANEIRA_MIGRATION_WRITE_FREEZE') != '1':
            raise RuntimeError('Final cutover requires enforced write freeze')
    dest, bmain, bedu, inspected = _verified_snapshots(mode)
    schema = 'public' if mode == 'final' else 'aneira_rehearsal_' + secrets.token_hex(4)
    verification = migrate.copy_to_pg(inspected, bmain, bedu, dsn, schema,
                                       create_schema=(mode == 'rehearsal'))
    _save_json(dest / 'transfer_report.json', {
        'phase': mode, 'schema': schema, 'verification': verification,
        'main_sha256': inspected['main']['sha256'],
        'education_sha256': inspected['education']['sha256'],
        'result': 'fully_reconciled_committed'})
    if mode == 'final':
        if not _already_verified(dsn):
            raise RuntimeError('PostgreSQL verification marker absent after transfer')
        os.environ['ANEIRA_DB_BACKEND'] = 'postgres'
        os.environ.pop('ANEIRA_MIGRATION_WRITE_FREEZE', None)
    print('ANEIRA MIGRATION: ' + mode + ' fully reconciled; SQLite originals preserved.', flush=True)


def _load_app():
    _run_migration()
    from main import app as original_app
    return original_app


app = _load_app()
