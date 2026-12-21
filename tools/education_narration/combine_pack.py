"""Pack only authenticated ciphertext and metadata, never authored audio in clear."""
import json
from pathlib import Path
import re
import shutil
import sys

source,dest=map(Path,sys.argv[1:3])
dest.mkdir(parents=True,exist_ok=True)
all_pages={}
wrapped={}
profile=None
for shard in sorted(source.glob('voice-*')):
 payload=json.loads((shard/'manifest.json').read_text())
 if profile is not None and payload['profile']!=profile:
  raise ValueError('Mixed voice profiles')
 profile=payload['profile']
 ident=payload['shard']
 if ident in wrapped or not payload['wrapped_key']:
  raise ValueError('Invalid sealed pack shard')
 wrapped[ident]=payload['wrapped_key']
 for key,entry in payload['pages'].items():
  if key in all_pages or not re.fullmatch(r'm0[1-3]-c\d\d-p\d\d',key):
   raise ValueError('Invalid or duplicated reading page')
  src=shard/f'{key}.enc'
  with src.open('rb') as f:
   if not f.read(8).startswith(b'gAAAAA'):
    raise ValueError('The publish step accepts encrypted recordings only')
  shutil.copyfile(src,dest/src.name)
  all_pages[key]={**entry,'shard':ident}
if len(all_pages)!=204 or len(wrapped)!=12:
 raise ValueError(f'incomplete pack: {len(all_pages)} pages, {len(wrapped)} shards')
result={'profile':profile,'wrapped_keys':wrapped,'pages':all_pages}
(dest/'manifest.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n',encoding='utf-8')
