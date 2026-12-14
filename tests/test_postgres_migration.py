"""No production connection required: adapter contract and safe snapshot smoke tests."""
import json
import sqlite3
from pathlib import Path
from types import SimpleNamespace

import pytest
from postgres_compat import LegacyRow,ConnectionCompat,_replace_placeholders,_split_script,convert_ddl
from migration.migrate import row_digest,inspect_both,verify_manifest,pg_ddl,order_tables
from migration.snapshot import snapshot


class FakeCursor:
    def __init__(self):
        self.queries=[]
        self.description=[SimpleNamespace(name='id')]
        self.rowcount=1
        self.rows=[]
    def execute(self,sql,params):
        self.queries.append((sql,params))
        if 'RETURNING id' in sql:self.rows=[(47,)]
        elif 'SELECT' in sql:self.rows=[(1,)]
        else:self.rows=[]
    def fetchone(self):return self.rows.pop(0) if self.rows else None
    def fetchall(self):
        r=self.rows[:];self.rows.clear();return r
    def __iter__(self):
        while self.rows:yield self.fetchone()

class FakeConnection:
    def __init__(self): self.cursors=[];self.commit_count=0;self.rollback_count=0;self.closed=False
    def cursor(self):
        x=FakeCursor();self.cursors.append(x);return x
    def commit(self):self.commit_count+=1
    def rollback(self):self.rollback_count+=1
    def close(self):self.closed=True
    @property
    def last_query(self):return self.cursors[-1].queries[-1][0]


def test_legacy_row_supports_both_lookup_styles_and_mapping():
    row=LegacyRow(['email','id'],['a@example.com',2])
    assert row[0]==row['email']=='a@example.com'
    assert row[1]==2 and dict(row)=={'email':'a@example.com','id':2}


def test_qmark_translation_preserves_sql_literals_and_comments():
    sql="SELECT '?' AS literal, col FROM t WHERE a=? AND b='?' AND c LIKE 'individual_%' -- ?\n AND d=?"
    translated=_replace_placeholders(sql)
    assert "'?' AS literal" in translated
    assert "LIKE 'individual_%%'" in translated
    assert '-- ?' in translated
    assert translated.count('%s')==2


def test_ddl_preserves_int64_float64_and_binary():
    sql='CREATE TABLE records(id INTEGER PRIMARY KEY, user_id INTEGER, score REAL, payload BLOB, created DATETIME)'
    translated=convert_ddl(sql)
    assert 'id BIGSERIAL PRIMARY KEY' in translated
    assert 'user_id BIGINT' in translated
    assert 'score DOUBLE PRECISION' in translated
    assert 'payload BYTEA' in translated
    assert 'created TIMESTAMPTZ' in translated


def test_sqlalchemy_education_primary_key_gets_generated_id():
    ddl='CREATE TABLE aneira_edu_page_progress (id INTEGER NOT NULL, user_id VARCHAR(128) NOT NULL, PRIMARY KEY (id))'
    assert 'id BIGSERIAL NOT NULL' in pg_ddl(ddl)


def test_sql_script_split_keeps_semicolon_inside_string():
    assert list(_split_script("CREATE TABLE x(t TEXT DEFAULT 'a;b'); CREATE INDEX ix ON x(t);")) == [
        "CREATE TABLE x(t TEXT DEFAULT 'a;b')",'CREATE INDEX ix ON x(t)']


def test_insert_lastrowid_uses_returning_for_real_serial_table():
    raw=FakeConnection()
    with ConnectionCompat(raw) as db:
        result=db.execute('INSERT INTO users(email,password_hash,created) VALUES(?,?,?)',('a','hash',1.0))
        assert result.lastrowid==47
        assert '%s' in raw.last_query
        assert 'RETURNING id' in raw.last_query
    assert raw.commit_count==1 and raw.closed


def test_insert_or_ignore_for_user_id_pk_never_requires_nonexistent_id():
    raw=FakeConnection()
    with ConnectionCompat(raw) as db:
        db.execute('INSERT OR IGNORE INTO aneira_complimentary_memberships(user_id,created_at,granted_by) VALUES(?,?,?)',(1,1.0,2))
        assert 'ON CONFLICT DO NOTHING' in raw.last_query
        assert 'RETURNING id' not in raw.last_query


def test_sqlite_critical_write_uses_pg_advisory_transaction_lock():
    raw=FakeConnection()
    with ConnectionCompat(raw) as db:
        db.execute('BEGIN IMMEDIATE')
        assert 'pg_advisory_xact_lock' in raw.last_query


def test_schema_queries_do_not_refer_to_sqlite_catalog():
    raw=FakeConnection()
    with ConnectionCompat(raw) as db:
        db.execute('PRAGMA table_info("users")')
        assert 'information_schema.columns' in raw.last_query
        db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")
        assert 'pg_tables' in raw.last_query
        db.execute('PRAGMA foreign_key_list("records")')
        assert 'pg_constraint' in raw.last_query


def test_error_rolls_back_and_releases_connection():
    raw=FakeConnection()
    with pytest.raises(ZeroDivisionError):
        with ConnectionCompat(raw):
            1/0
    assert raw.rollback_count==1 and raw.closed


def test_reconciliation_hash_is_order_independent_and_byte_sensitive():
    a=[(1,'🌹hello\nworld',b'\x00\xff',0.125),(2,'two',b'\x01',2.0)]
    assert row_digest(a)==row_digest(list(reversed(a)))
    assert row_digest(a)!=row_digest([(1,'🌹hello\nworld',b'\x00\xfe',0.125),a[1]])


def test_timestamp_normalization_uses_fixed_microseconds():
    import datetime
    assert row_digest([('2026-12-14 04:00:00.000000',)],(0,)) == row_digest([
        (datetime.datetime(2026,12,14,4,0,tzinfo=datetime.timezone.utc),)],(0,))


def test_ref_order_parents_first():
    tables={'child':{'references':['parent']},'parent':{'references':[]}}
    assert order_tables(tables)==['parent','child']


def test_snapshot_audit_and_tamper_detection(tmp_path):
    source_main=tmp_path/'main.sqlite3'
    source_edu=tmp_path/'edu.sqlite3'
    with sqlite3.connect(source_main) as db:
        db.execute('CREATE TABLE users(id INTEGER PRIMARY KEY,email TEXT UNIQUE NOT NULL,created REAL)')
        db.execute('INSERT INTO users VALUES (1,?,?)',('utf8-🌹@example.com',1.125))
        db.execute('CREATE TABLE records(id INTEGER PRIMARY KEY,user_id INTEGER REFERENCES users(id),payload BLOB)')
        db.execute('INSERT INTO records VALUES (11,1,?)',(b'\x00\xff',))
    with sqlite3.connect(source_edu) as db:
        db.execute('CREATE TABLE aneira_edu_page_progress(id INTEGER PRIMARY KEY,user_id TEXT)')
        db.execute('INSERT INTO aneira_edu_page_progress VALUES (9,?)',('1',))
    snapshots=tmp_path/'snapshots';snapshots.mkdir()
    main_copy=snapshots/'main.sqlite3';edu_copy=snapshots/'edu.sqlite3'
    snapshot(source_main,main_copy)
    snapshot(source_edu,edu_copy)
    result=inspect_both(main_copy,edu_copy)
    assert len(result['main']['tables'])==2
    assert result['main']['tables']['records']['count']==1
    manifest={'format':'aneira-sqlite-backup-v1','sources':{
        k:{'sha256':result[k]['sha256'],'tables':{t:{'count':x['count'],'digest':x['digest']}
        for t,x in result[k]['tables'].items()}} for k in ('main','education')}}
    verify_manifest(result,manifest)
    # Tamper with backup after checksum generation => migration must stop.
    with sqlite3.connect(main_copy) as db:db.execute('UPDATE users SET email=? WHERE id=1',('modified@example.com',))
    with pytest.raises(ValueError,match='checksum mismatch'):
        verify_manifest(inspect_both(main_copy,edu_copy),manifest)
