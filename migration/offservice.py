"""Encrypted verified backups on separate managed PostgreSQL service.

Source SQLite remains on Render web service persistent disk. The archive is
encrypted and kept in a private schema outside the application public schema.
"""
from __future__ import annotations
import base64
import hashlib
import json
import os
import secrets
import stat
import tempfile
from pathlib import Path
from migration import migrate

_ARCHIVE_SCHEMA = 'aneira_migration_private_archive'


def _cryptor():
    from cryptography.fernet import Fernet
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.kdf.hkdf import HKDF
    owner_key = os.environ.get('ANEIRA_ENCRYPTION_KEY')
    if not owner_key:
        raise RuntimeError('Archive encryption requires existing ANEIRA_ENCRYPTION_KEY')
    try:
        secret = base64.urlsafe_b64decode(owner_key)
    except (ValueError, TypeError) as exc:
        raise RuntimeError('Invalid archive encryption input key') from exc
    if len(secret) != 32:
        raise RuntimeError('Archive encryption key has invalid length')
    derived = HKDF(algorithm=hashes.SHA256(), length=32, salt=None,
                   info=b'ANEIRA verified off-service SQLite migration backup v1').derive(secret)
    return Fernet(base64.urlsafe_b64encode(derived))


def store_and_verify(dsn, source_main, source_education, manifest_path, phase):
    """Store encrypted snapshots and restore them through a new connection.

    Returns non-sensitive archive ID only after full SQLite reinspection.
    """
    import psycopg
    fernet = _cryptor()
    main = Path(source_main).read_bytes()
    education = Path(source_education).read_bytes()
    manifest = Path(manifest_path).read_bytes()
    archive_id = secrets.token_hex(16)
    with psycopg.connect(dsn, connect_timeout=10, autocommit=False) as conn:
        with conn.cursor() as cur:
            cur.execute(f'CREATE SCHEMA IF NOT EXISTS {_ARCHIVE_SCHEMA}')
            cur.execute(f'''CREATE TABLE IF NOT EXISTS {_ARCHIVE_SCHEMA}.snapshots (
                archive_id TEXT PRIMARY KEY,
                phase TEXT NOT NULL,
                created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
                encrypted_main BYTEA NOT NULL,
                encrypted_education BYTEA NOT NULL,
                encrypted_manifest BYTEA NOT NULL
            )''')
            cur.execute(f'''INSERT INTO {_ARCHIVE_SCHEMA}.snapshots
                (archive_id, phase, encrypted_main, encrypted_education, encrypted_manifest)
                VALUES (%s,%s,%s,%s,%s)''',
                (archive_id, phase, fernet.encrypt(main),
                 fernet.encrypt(education), fernet.encrypt(manifest)))
    # Restore encrypted blobs into disposable isolated files, then validate the
    # full per-table source manifest and hashes against the original snapshots.
    with tempfile.TemporaryDirectory(prefix='aneira_archive_restore_') as folder:
        restore(archive_id, dsn, Path(folder))
        a = Path(folder)/'aneira_main_snapshot.sqlite3'
        b = Path(folder)/'aneira_education_snapshot.sqlite3'
        m = Path(folder)/'verified_manifest.json'
        report = migrate.inspect_both(a, b)
        migrate.verify_manifest(report, json.loads(m.read_text()))
        if hashlib.sha256(a.read_bytes()).digest() != hashlib.sha256(main).digest():
            raise RuntimeError('Restored main backup mismatch')
        if hashlib.sha256(b.read_bytes()).digest() != hashlib.sha256(education).digest():
            raise RuntimeError('Restored education backup mismatch')
    return archive_id


def restore(archive_id, dsn, destination):
    """Restore backup to a new empty directory; never overwrite existing files."""
    import psycopg
    if (not isinstance(archive_id, str) or len(archive_id) != 32 or
        any(c not in '0123456789abcdef' for c in archive_id)):
        raise ValueError('Invalid archive ID')
    destination = Path(destination)
    if not destination.is_dir() or any(destination.iterdir()):
        raise ValueError('Restoration destination must be existing empty directory')
    with psycopg.connect(dsn, connect_timeout=10) as conn:
        with conn.cursor() as cur:
            cur.execute(f'''SELECT encrypted_main, encrypted_education, encrypted_manifest
                FROM {_ARCHIVE_SCHEMA}.snapshots WHERE archive_id=%s''', (archive_id,))
            row = cur.fetchone()
    if row is None:
        raise LookupError('Requested archive not found')
    fernet = _cryptor()
    for name, raw in zip(('aneira_main_snapshot.sqlite3',
                          'aneira_education_snapshot.sqlite3',
                          'verified_manifest.json'), row):
        path = destination/name
        with path.open('xb') as fd:
            os.chmod(path, stat.S_IRUSR | stat.S_IWUSR)
            fd.write(fernet.decrypt(bytes(raw)))
            fd.flush()
            os.fsync(fd.fileno())
