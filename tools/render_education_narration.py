#!/usr/bin/env python3
"""Render the published Education reading pages in the existing ANEIRA voice.

Offline only. No sessions, saved answers, private records, or speech APIs.
Run against a directory extracted from main.py's source bundle, not a database.
"""
from __future__ import annotations
import argparse
import base64
import importlib.util
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

PROFILE = {"engine":"Kokoro v1.0", "voice":"af_heart", "locale":"en-us", "speed":0.96}
model = None

def lessons(root):
    spec = importlib.util.spec_from_file_location(
        "education_published_pages", root / "aneira_education" / "content.py")
    catalog = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(catalog)
    chapter, build_pages = catalog.chapter, catalog.build_pages
    refs = catalog.references()
    citation = re.compile(r'\[([A-Z][A-Z0-9]{2,})\]|\*\*([^*]+)\*\*|\*([^*]+)\*')
    def spoken(m):
        return ('' if m[1] in refs else m[0]) if m[1] else m[2] or m[3]
    for module, numbers, offset in [(1,range(1,7),0),(2,range(1,9),6),(3,range(15,21),0)]:
        for n in numbers:
            ch = chapter(f'ANEIRA-M{module:02d}',n)
            for p in build_pages(ch):
                if p['kind']!='reading':
                    continue
                idx=p['page_number']
                titles = [ch['chapter_title'], p['title']] if idx==1 else [p['title']]
                prose = [' '.join(citation.sub(spoken,v).split()) for v in re.split(r'\n\n+',p['text'])]
                yield f'm{module:02d}-c{n+offset:02d}-p{idx:02d}', [*titles, *filter(None,prose)]


def init(voice_dir, threads, secret):
    os.environ['OMP_NUM_THREADS']=str(threads)
    os.environ['OPENBLAS_NUM_THREADS']='1'
    import onnxruntime as ort
    from kokoro_onnx import Kokoro
    options=ort.SessionOptions()
    options.intra_op_num_threads=threads
    options.inter_op_num_threads=1
    options.log_severity_level=3
    session=ort.InferenceSession(str(voice_dir/'kokoro-v1.0.onnx'),sess_options=options,
                                 providers=['CPUExecutionProvider'])
    global model, cipher
    if secret is not None:
        from cryptography.fernet import Fernet
        cipher=Fernet(secret)
    else:
        cipher=None
    model=Kokoro.from_session(session,str(voice_dir/'voices-v1.0.bin'))


def make(item):
    key, blocks, out = item
    import numpy as np
    final=out/f'{key}.enc' if cipher else out/f'{key}.mp3'
    audio=[]
    for n,p in enumerate(blocks):
        a, sr = model.create(p, voice=PROFILE['voice'], speed=PROFILE['speed'], lang=PROFILE['locale'])
        if not len(a) or not np.isfinite(a).all() or sr!=24000:
            raise RuntimeError(f'Invalid speech for {key} block {n}')
        audio.append(a)
        audio.append(np.zeros(4800 if n<2 else 2700,dtype=np.float32))
    combined=np.concatenate(audio).astype('<f4',copy=False)
    with tempfile.NamedTemporaryFile(dir=out,suffix='.mp3',delete=False) as f:
        tmp=Path(f.name)
    try:
        encoder = shutil.which('ffmpeg')
        if encoder is None:
            from imageio_ffmpeg import get_ffmpeg_exe
            encoder = get_ffmpeg_exe()
        subprocess.run([encoder,'-hide_banner','-loglevel','error','-y','-f','f32le','-ar','24000','-ac','1',
                        '-i','pipe:0','-c:a','libmp3lame','-b:a','40k','-write_xing','1',str(tmp)],
                       input=combined.tobytes(),check=True)
        recording=tmp.read_bytes()
        if cipher:
            final.write_bytes(cipher.encrypt(recording))
        else:
            tmp.replace(final)
    finally:
        tmp.unlink(missing_ok=True)
    return key, {"sha256":sha256(recording).hexdigest(),
                 "source_sha256":sha256('\n'.join(blocks).encode()).hexdigest(),
                 "seconds":round(len(combined)/24000,3), "bytes":len(recording)}


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--runtime',type=Path,required=True)
    p.add_argument('--voice-dir',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--workers',type=int,default=3)
    p.add_argument('--threads',type=int,default=2)
    p.add_argument('--limit',type=int,default=0)
    p.add_argument('--shards',type=int,default=1)
    p.add_argument('--shard',type=int,default=0)
    p.add_argument('--seal',type=Path,help='RSA public key. Never write a clear MP3 into the published pack.')
    args=p.parse_args()
    args.output.mkdir(parents=True,exist_ok=True)
    items=list(lessons(args.runtime))
    if len(items)!=204:
        raise RuntimeError(f'Expected all 204 authored reading pages; found {len(items)}')
    if not 0 <= args.shard < args.shards:
        raise ValueError('Invalid shard')
    items=items[args.shard::args.shards]
    if args.limit:items=items[:args.limit]
    wrapped=None
    secret=None
    if args.seal:
        from cryptography.fernet import Fernet
        from cryptography.hazmat.primitives import hashes, serialization
        from cryptography.hazmat.primitives.asymmetric import padding
        recipient=serialization.load_pem_public_key(args.seal.read_bytes())
        secret=Fernet.generate_key()
        encrypted=recipient.encrypt(secret,padding.OAEP(
            mgf=padding.MGF1(algorithm=hashes.SHA256()),algorithm=hashes.SHA256(),label=None))
        wrapped=base64.b64encode(encrypted).decode('ascii')
    pending=[(key,blocks,args.output) for key,blocks in items]
    result={}
    with ProcessPoolExecutor(max_workers=args.workers,initializer=init,
                             initargs=(args.voice_dir,args.threads,secret)) as pool:
        for k,v in pool.map(make,pending):
            result[k]=v
            print(f'{len(result)}/{len(pending)} {k} {v["seconds"]:.1f}s',flush=True)
    (args.output/'manifest.json').write_text(json.dumps({'profile':PROFILE,'shard':str(args.shard),'wrapped_key':wrapped,'pages':result},indent=2)+'\n')

if __name__=='__main__':
    main()
