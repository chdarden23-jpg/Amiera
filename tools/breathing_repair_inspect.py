#!/usr/bin/env python3
import ast,base64,io,re,zipfile,pathlib,tempfile
root=pathlib.Path.cwd()
def v(path,start,end=None):
 s=(root/path).read_text('utf8')
 a=s.index(start)+len(start)
 b=s.index(end,a) if end else len(s)
 return ast.literal_eval('('+s[a:b].strip())
part1=v('aneira_embedded_bundle.py','PAYLOAD_PART_ONE = (','\n_CORE = ')
part2=v('aneira_assets.py','PAYLOAD_PART_TWO = (')
with tempfile.TemporaryFile(mode='w+b') as out:
 for part in (part1,part2):
  for i in range(0,len(part),65535):out.write(base64.b85decode(part[i:i+65535]))
 out.seek(0)
 with zipfile.ZipFile(out) as z:
  relevant=[x for x in z.namelist() if any(term in x.lower() for term in ('breath','public_landing','public.css','phoenix','lotus'))]
  print('RELEVANT_FILES',[(f,z.getinfo(f).file_size) for f in relevant],flush=True)
  for f in ['breathing_hub/breathing_bubble.html','static/css/breathing_bubble.css','static/js/breathing_bubble_controller.js','breathing_hub/router.py','static/public_landing.html','static/public.css']:
   try:txt=z.read(f).decode('utf8')
   except KeyError:continue
   print('\n===FILE',f,'SIZE',len(txt),'===',flush=True)
   if f.endswith('breathing_bubble.html'):
    print(txt[:28000],flush=True)
   elif f.endswith('breathing_bubble.css'):
    print(txt[:27000],flush=True)
   elif f.endswith('breathing_bubble_controller.js'):
    print('JS_FULL_START',txt[:13000],flush=True)
    for i,line in enumerate(txt.splitlines(),1):
     if any(k in line.lower() for k in ('protocol','affirm','word','visual','pattern','phoenix','particle','moon','spark','glitter','phase','sheet','menu','chooser','label')):
      print('JS',i,line[:1200],flush=True)
   elif f.endswith('router.py'):
    print(txt[:4000],flush=True)
   elif f.endswith('public_landing.html'):
    for term in ['lotus-stage','lotus-cinematic','lotus-breath-sphere','lotus-particles','lotusBloom']:
     ix=txt.find(term);print('HOME',term,'at',ix,'context',txt[max(0,ix-450):ix+550],flush=True)
   elif f.endswith('public.css'):
    for line in txt.splitlines():
     if any(q in line for q in ['lotus-breath-sphere','lotus-particles','lotus-cinematic','lotus-art']):
      print('HOME_CSS',line[:2200],flush=True)
