"""Compare packed ANEIRA production code against PostgreSQL staging source.

Print only file paths and digest status. No member data or secrets.
Run in GitHub Actions with a fetched origin/main branch.
"""
from __future__ import annotations
import ast
import base64
import hashlib
import io
import subprocess
import sys
import zipfile


def source(ref, filename):
    return subprocess.check_output(['git','show',f'{ref}:{filename}']).decode()


def literal(source_text, identifier):
    tree = ast.parse(source_text)
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(
            isinstance(target, ast.Name) and target.id == identifier
            for target in node.targets
        ):
            return ast.literal_eval(node.value)
    raise RuntimeError(f'Missing required packed variable {identifier}')


def inspection(ref):
    main = source(ref,'main.py')
    core = literal(main,'_CORE')
    if 'from aneira_runtime_archive import write_runtime_archive' in main:
        manifest=literal(source(ref,'aneira_runtime_archive.py'),'PARTS')
        zipbytes=io.BytesIO()
        for name,size,digest in manifest:
            blob=subprocess.check_output(['git','show',f'{ref}:runtime_payload/{name}'])
            if len(blob)!=size or hashlib.sha256(blob).hexdigest()!=digest:
                raise RuntimeError("Runtime part integrity mismatch: "+name)
            zipbytes.write(blob)
    else:
        assets = source(ref,'aneira_assets.py')
        # Modern production main.py loads the *unchanged* first packed segment
        # from aneira_embedded_bundle.py. Resolve that literal without executing
        # application code; legacy origin/main keeps the inline literal.
        try:
            first = literal(main, 'PAYLOAD_PART_ONE')
        except ValueError:
            if 'PAYLOAD_PART_ONE = _load_embedded_payload()' not in main:
                raise
            bundle = source(ref, 'aneira_embedded_bundle.py')
            first = literal(bundle, 'PAYLOAD_PART_ONE')
        chunks = (first, literal(assets,'PAYLOAD_PART_TWO'))
        zipbytes = io.BytesIO()
        for chunk in chunks:
            for offset in range(0,len(chunk),65535):
                zipbytes.write(base64.b85decode(chunk[offset:offset+65535]))
    zipbytes.seek(0)
    files = {}
    with zipfile.ZipFile(zipbytes) as z:
        for name in z.namelist():
            if not name.endswith('/'):
                files[name] = hashlib.sha256(z.read(name)).hexdigest()
    return files, hashlib.sha256(core.encode()).hexdigest(), len(core)


def main():
    base, base_core, base_chars = inspection('origin/main')
    new, new_core, new_chars = inspection('HEAD')
    allnames = set(base) | set(new)
    changed = sorted(name for name in allnames if base.get(name) != new.get(name))
    added = sorted(set(new)-set(base))
    removed = sorted(set(base)-set(new))
    print(f'PACKAGED BASE: {len(base)} files')
    print(f'PACKAGED STAGED: {len(new)} files')
    print(f'CORE: {"CHANGED" if base_core != new_core else "IDENTICAL"} '
          f'(base {base_chars}, staged {new_chars} characters)')
    print(f'CHANGED FILES: {len(changed)}')
    for name in changed[:1000]:
        label = 'ADDED' if name in added else 'REMOVED' if name in removed else 'MODIFIED'
        print(f' {label} {name}')
    if len(changed)>1000:
        print(f' ... {len(changed)-1000} paths omitted')
    approved_visual_removals={"static/aneira_lotus_cinematic.webp","static/aneira_lotus_cinematic_blended.png","static/aneira_lotus_public.webp"}
    if set(removed)-approved_visual_removals:
        print('ERROR: Unreviewed packaged file removals')
        raise SystemExit(1)


if __name__=='__main__':
    main()
