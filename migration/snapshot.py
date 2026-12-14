"""Safe SQLite online backups, to be run where the real source DB files are mounted.

Records integrity, FK checks, and non-sensitive per-table SHA256 digests.
For FINAL cutover, application writes must be frozen BEFORE executing this script.
This script never modifies the source databases.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import sqlite3
import sys
import os
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from migrate import inspect_both


def snapshot(source,dest):
    src=Path(source);out=Path(dest)
    if not src.is_file():raise FileNotFoundError(str(src))
    if out.exists():raise FileExistsError('Backup output already exists: '+str(out))
    if src.resolve()==out.resolve():raise ValueError('Source cannot be backup destination')
    out.parent.mkdir(parents=True,exist_ok=True)
    # SQLite's backup API includes committed WAL content in a consistent snapshot.
    s=sqlite3.connect(f'file:{src.resolve()}?mode=ro',uri=True)
    try:
        with sqlite3.connect(str(out)) as target:s.backup(target,pages=64,sleep=.05)
    finally:s.close()
    os.chmod(out,0o600)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source-main',required=True)
    p.add_argument('--source-education',required=True)
    p.add_argument('--backup-dir',required=True)
    args=p.parse_args()
    folder=Path(args.backup_dir)
    if folder.exists() and any(folder.iterdir()):raise FileExistsError('Backup directory must be new or empty')
    folder.mkdir(parents=True,exist_ok=True,mode=0o700)
    main_path=folder/'aneira_main_snapshot.sqlite3'
    edu_path=folder/'aneira_education_snapshot.sqlite3'
    snapshot(args.source_main,main_path)
    snapshot(args.source_education,edu_path)
    results=inspect_both(main_path,edu_path)
    manifest={'format':'aneira-sqlite-backup-v1','sources':{}}
    for k in ('main','education'):
        x=results[k]
        manifest['sources'][k]={'file':str(main_path if k=='main' else edu_path),
            'sha256':x['sha256'],
            'tables':{t:{'count':v['count'],'digest':v['digest']} for t,v in x['tables'].items()},
            'integrity_check':'ok','foreign_key_violations':0}
    manifest_path=folder/'verified_manifest.json'
    manifest_path.write_text(json.dumps(manifest,indent=2))
    os.chmod(manifest_path,0o600)
    print(json.dumps({'backup_dir':str(folder),'main_tables':len(results['main']['tables']),
      'education_tables':len(results['education']['tables']),'integrity_check':'ok'}))

if __name__=='__main__':main()
