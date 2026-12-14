"""ANEIRA auditable SQLite -> PostgreSQL transfer. CLI defaults to inspection only.

This tool NEVER touches the source SQLite files. The sources MUST be immutable,
verified SQLite snapshots made by snapshot.py; a final cutover requires separately
frozen application writes and approval outside this script.
"""
from __future__ import annotations
import argparse
import datetime
import hashlib
import json
import os
import re
import sqlite3
from pathlib import Path
from collections import defaultdict
from urllib.parse import quote
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from postgres_compat import convert_ddl


def _ident(name):
    if not re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*',name):
        raise ValueError('Unsafe identifier')
    return '"' + name.replace('"','""') + '"'


def _iso(v):
    if isinstance(v,(datetime.datetime,datetime.date)):
        if isinstance(v,datetime.datetime):
            if v.tzinfo is not None: v=v.astimezone(datetime.timezone.utc).replace(tzinfo=None)
            return v.isoformat(sep=' ')
        return v.isoformat()
    return v


def _normalize(v):
    v=_iso(v)
    if v is None: return ['null']
    if isinstance(v,(bytes,bytearray,memoryview)):
        return ['binary',bytes(v).hex()]
    if isinstance(v,bool):return ['integer',int(v)]
    if isinstance(v,int):return ['integer',v]
    if isinstance(v,float):return ['float64',v.hex()]
    if isinstance(v,str):return ['string',v]
    raise TypeError(f'Unsupported value type for strict reconciliation: {type(v).__name__}')


def row_digest(rows,datetime_columns=()):
    """Order-independent multiset digest, including identical duplicate rows."""
    per_row=[]
    for values in rows:
        normalized=[]
        for i,x in enumerate(values):
            if i in datetime_columns:
                if isinstance(x,str):
                    x=datetime.datetime.fromisoformat(x)
                if not isinstance(x,datetime.datetime):
                    raise TypeError('DATETIME column contains non-datetime source value')
                if x.tzinfo is not None:
                    x=x.astimezone(datetime.timezone.utc).replace(tzinfo=None)
                normalized.append(['datetime_utc',x.isoformat(sep=' ',timespec='microseconds')])
            else:normalized.append(_normalize(x))
        raw=json.dumps(normalized,ensure_ascii=False,separators=(',',':')).encode()
        per_row.append(hashlib.sha256(raw).digest())
    h=hashlib.sha256()
    for item in sorted(per_row):h.update(item)
    return h.hexdigest()


def _snapshot_file(path):
    source=Path(path)
    if not source.is_file(): raise FileNotFoundError(str(source))
    if source.stat().st_size==0:raise ValueError(f'Empty SQLite source {source.name}')
    db=sqlite3.connect(f'file:{quote(str(source.resolve()),safe="/")}?mode=ro',uri=True)
    db.execute('PRAGMA query_only=ON')
    return db


def inspect_sqlite(path):
    with _snapshot_file(path) as db:
        integrity=db.execute('PRAGMA integrity_check').fetchone()[0]
        if integrity!='ok':raise ValueError(f'Integrity check FAILED for {Path(path).name}')
        fk=db.execute('PRAGMA foreign_key_check').fetchall()
        if fk:raise ValueError(f'Foreign key check FAILED ({len(fk)} violations) in {Path(path).name}')
        result={}
        for table,ddl in db.execute("SELECT name,sql FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"):
            if not ddl:raise ValueError('No DDL for '+table)
            column_info=list(db.execute(f'PRAGMA table_info({_ident(table)})'))
            columns=[r[1] for r in column_info]
            datetime_columns=[i for i,r in enumerate(column_info) if r[2].upper() in ('DATETIME','TIMESTAMP')]
            data=list(db.execute('SELECT '+','.join(_ident(c) for c in columns)+' FROM '+_ident(table)))
            refs=[r[2] for r in db.execute(f'PRAGMA foreign_key_list({_ident(table)})')]
            result[table]={'columns':columns,'count':len(data),'digest':row_digest(data,datetime_columns),'datetime_columns':datetime_columns,'ddl':ddl,'references':sorted(set(refs))}
        if not result:raise ValueError(f'No tables in SQLite source {Path(path).name}')
        indexes={}
        for name,table,ddl in db.execute("SELECT name,tbl_name,sql FROM sqlite_master WHERE type='index' AND sql IS NOT NULL ORDER BY name"):
            indexes[name]={'table':table,'ddl':ddl}
        return {'path':str(Path(path).resolve()),'sha256':hashlib.sha256(Path(path).read_bytes()).hexdigest(),
                'tables':result,'indexes':indexes,'sqlite_integrity':'ok','foreign_key_violations':0}


def inspect_both(main,education):
    results={'main':inspect_sqlite(main),'education':inspect_sqlite(education)}
    overlaps=set(results['main']['tables']) & set(results['education']['tables'])
    if overlaps: raise ValueError(f'Table-name collisions across source databases: {sorted(overlaps)}')
    return results


def verify_manifest(report,manifest):
    if manifest.get('format')!='aneira-sqlite-backup-v1':
        raise ValueError('Unverified backup manifest format')
    for name in ('main','education'):
        recorded=manifest['sources'][name]
        actual=report[name]
        if recorded['sha256']!=actual['sha256']:
            raise ValueError(name+': backup checksum mismatch; aborting')
        tables=recorded['tables']
        if tables!={t:{'count':v['count'],'digest':v['digest']} for t,v in actual['tables'].items()}:
            raise ValueError(name+': backup table content mismatch; aborting')


def order_tables(all_tables):
    waiting={t:set(info['references']) & set(all_tables) - {t} for t,info in all_tables.items()}
    result=[]
    while waiting:
        ready=sorted(t for t,deps in waiting.items() if not deps)
        if not ready:raise ValueError('Foreign key cycles require explicit review: '+repr(waiting))
        for t in ready:result.append(t);del waiting[t]
        for deps in waiting.values():deps.difference_update(ready)
    return result


def pg_ddl(ddl):
    sql=convert_ddl(ddl)
    # SQLAlchemy-on-SQLite emitted column "id INTEGER NOT NULL" plus table-level PK.
    # Postgres requires its own identity sequence for subsequent ORM inserts.
    if re.search(r'(?is)PRIMARY\s+KEY\s*\(\s*id\s*\)',sql):
        sql=re.sub(r'(?i)\bid\s+BIGINT\s+NOT\s+NULL', 'id BIGSERIAL NOT NULL',sql,count=1)
    return sql


def all_tables_from(report):
    return {**report['main']['tables'],**report['education']['tables']}


def _validate_empty(pg, schema):
    with pg.cursor() as c:
        c.execute('SELECT count(*) FROM information_schema.tables WHERE table_schema=%s',(schema,))
        count=c.fetchone()[0]
        if count:raise ValueError(f'Unsafe target: schema {schema} already has {count} tables; migration aborted')


def copy_to_pg(report,main_path,education_path,dsn,schema,create_schema=False):
    import psycopg
    from psycopg import sql
    tables=all_tables_from(report)
    order=order_tables(tables)
    # One transaction for entire schema + data + checks. Any exception rolls back.
    with psycopg.connect(dsn,connect_timeout=10,autocommit=False) as pg:
        with pg.cursor() as c:
            if create_schema:
                c.execute(sql.SQL('CREATE SCHEMA {}').format(sql.Identifier(schema)))
            else:
                c.execute('SELECT 1 FROM pg_namespace WHERE nspname=%s',(schema,))
                if not c.fetchone():raise ValueError(f'Target schema does not exist: {schema}')
            _validate_empty(pg,schema)
            c.execute(sql.SQL('SET LOCAL search_path TO {}').format(sql.Identifier(schema)))
            c.execute("SET LOCAL TIME ZONE 'UTC'")
            # Enforce source FK semantics, not deferred or disabled constraints.
            for table in order:
                c.execute(pg_ddl(tables[table]['ddl']))
            for table in order:
                source_path=main_path if table in report['main']['tables'] else education_path
                with _snapshot_file(source_path) as source:
                    columns=tables[table]['columns']
                    cols=','.join(_ident(k) for k in columns)
                    sel='SELECT '+cols+' FROM '+_ident(table)
                    insert='INSERT INTO '+_ident(table)+' ('+cols+') VALUES ('+','.join('%s' for _ in columns)+')'
                    for row in source.execute(sel):
                        c.execute(insert,tuple(row))
                # Validate every table before proceeding (full reconciliation also follows).
                c.execute('SELECT count(*) FROM '+_ident(table))
                if c.fetchone()[0]!=tables[table]['count']:
                    raise ValueError(f'Table count mismatch: {table}')
            for name in ('main','education'):
                for index in report[name]['indexes'].values():
                    c.execute(index['ddl'])
            # Keep generated IDs above explicit imported identifiers.
            for table in order:
                if 'id' not in tables[table]['columns']:continue
                c.execute('SELECT pg_get_serial_sequence(%s,%s)',(schema+'.'+table,'id'))
                sequence=c.fetchone()[0]
                if not sequence:continue
                c.execute('SELECT max(id) FROM '+_ident(table))
                max_id=c.fetchone()[0]
                if max_id is None:
                    c.execute('SELECT setval(%s,1,false)',(sequence,))
                else:
                    c.execute('SELECT setval(%s,%s,true)',(sequence,max_id))
            # DML checksum, exact source row counts, and FKs via enforced PG constraints.
            verification={}
            for table in order:
                columns=tables[table]['columns']
                q='SELECT '+','.join(_ident(k) for k in columns)+' FROM '+_ident(table)
                c.execute(q)
                data=c.fetchall()
                expected=tables[table]
                got=row_digest(data,expected['datetime_columns'])
                verification[table]={'count':len(data),'digest_match':got==expected['digest']}
                if len(data)!=expected['count'] or got!=expected['digest']:
                    raise ValueError(f'FATAL: reconciliation mismatch in {table}')
            c.execute('SELECT count(*) FROM information_schema.tables WHERE table_schema=%s',(schema,))
            if c.fetchone()[0]!=len(tables):raise ValueError('Unexpected destination table inventory')
            # Commit-ready sentinel is created LAST, transactionally with fully
            # verified member rows, encrypted content, entitlements, and education.
            c.execute("""CREATE TABLE aneira_migration_control (
                id BIGINT PRIMARY KEY CHECK(id=1), status TEXT NOT NULL CHECK(status='verified'),
                main_sha256 TEXT NOT NULL, education_sha256 TEXT NOT NULL,
                verified_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
            )""")
            c.execute('INSERT INTO aneira_migration_control(id,status,main_sha256,education_sha256) VALUES (1,%s,%s,%s)',
                      ('verified',report['main']['sha256'],report['education']['sha256']))
        # pg commits only after every validation succeeds.
    return verification


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--main-snapshot',required=True)
    p.add_argument('--education-snapshot',required=True)
    p.add_argument('--backup-manifest',required=True)
    p.add_argument('--report',required=True)
    p.add_argument('--apply',action='store_true',help='Writes to explicitly selected target schema; must be preceded by tested backup')
    p.add_argument('--target-schema',default='aneira_rehearsal',help='Must be empty; never reuse public for a rehearsal')
    p.add_argument('--create-schema',action='store_true',help='Create new isolated rehearsal schema; name must not exist')
    p.add_argument('--final-cutover-authorized',action='store_true',help='Final migration requires separately enforced write freeze')
    args=p.parse_args()
    report=inspect_both(args.main_snapshot,args.education_snapshot)
    manifest=json.loads(Path(args.backup_manifest).read_text())
    verify_manifest(report,manifest)
    result={'source_counts':{k:{t:v['count'] for t,v in report[k]['tables'].items()} for k in ('main','education')},
            'source_digests':{k:{t:v['digest'] for t,v in report[k]['tables'].items()} for k in ('main','education')},
            'source_sha256':{k:report[k]['sha256'] for k in ('main','education')},
            'sqlite_integrity':'ok','backup_manifest_verified':True,'target_schema':args.target_schema,
            'destination_status':'not_touched'}
    if args.apply:
        if args.target_schema=='public' and not args.final_cutover_authorized:
            raise ValueError('Public schema writes refused without --final-cutover-authorized')
        if args.target_schema!='public' and args.final_cutover_authorized:
            raise ValueError('Do not combine final flag with rehearsal schema')
        dsn=os.environ.get('ANEIRA_POSTGRES_DSN') or os.environ.get('DATABASE_URL')
        if not dsn:raise RuntimeError('Database connection must come from secure environment, not command line')
        v=copy_to_pg(report,args.main_snapshot,args.education_snapshot,dsn,args.target_schema,args.create_schema)
        result['destination_status']='fully_reconciled_committed'
        result['destination_verification']=v
    destination=Path(args.report)
    destination.parent.mkdir(parents=True,exist_ok=True)
    destination.write_text(json.dumps(result,indent=2,ensure_ascii=False))
    print(json.dumps({'report':str(destination),'destination_status':result['destination_status'],
                      'table_count':sum(len(x['tables']) for x in report.values())}))

if __name__=='__main__':main()
