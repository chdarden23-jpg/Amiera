#!/usr/bin/env python3
"""Extract only published curriculum JSON and its pure page builder."""
import ast
import base64
from pathlib import Path
import shutil
import sys
import tempfile
import zipfile

root = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(root))
from aneira_assets import PAYLOAD_PART_TWO

out = Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)
text = (root / 'aneira_embedded_bundle.py').read_text(encoding='utf-8')
start = text.index('PAYLOAD_PART_ONE = (') + len('PAYLOAD_PART_ONE = ')
end = text.index('\n_CORE = ', start)
first = ast.literal_eval(text[start:end].strip())
with tempfile.TemporaryFile() as buffer:
    for segment in (first, PAYLOAD_PART_TWO):
        for i in range(0, len(segment), 65535):
            buffer.write(base64.b85decode(segment[i:i + 65535]))
    buffer.seek(0)
    with zipfile.ZipFile(buffer) as bundle:
        selected = [n for n in bundle.namelist() if (
            n == 'aneira_education/content.py' or
            n.startswith(('education_content/module01/','education_content/module02/',
                          'education_content/module03/')) and n.endswith('.json')
            or n in ('education_content/references.json',
                     'education_content/module02_references.json',
                     'education_content/module03_references.json')
        )]
        for name in selected:
            dest = out / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            with bundle.open(name) as f, dest.open('wb') as g:
                shutil.copyfileobj(f,g)
