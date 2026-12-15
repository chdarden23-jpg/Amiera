#!/usr/bin/env python3
"""ANEIRA read-only Disengagement Chamber Git forensic; does not import app."""
import ast,base64,hashlib,io,re,subprocess,zipfile,difflib

def git(*a):
 return subprocess.run(["git",*a],check=True,capture_output=True).stdout

def source(ref,p):
 try:return git("show",ref+":"+p).decode("utf-8")
 except subprocess.CalledProcessError:return None

def literal(s,name):
 for n in ast.parse(s).body:
  if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id==name for t in n.targets):
   try:return ast.literal_eval(n.value)
   except (ValueError,TypeError):return None
 return None

def archive(ref):
 main=source(ref,"main.py")
 if not main:raise ValueError("Missing main.py")
 full=literal(main,"_PAYLOAD")
 if isinstance(full,str):
  segments=[full]
 else:
  second=source(ref,"aneira_assets.py")
  part1=literal(main,"PAYLOAD_PART_ONE")
  if not part1:
   embedded=source(ref,"aneira_embedded_bundle.py")
   part1=literal(embedded,"PAYLOAD_PART_ONE") if embedded else None
  part2=literal(second,"PAYLOAD_PART_TWO") if second else None
  if not isinstance(part1,str) or not isinstance(part2,str):raise ValueError("Missing base85 string")
  segments=[part1,part2]
 buf=io.BytesIO()
 for seg in segments:
  for i in range(0,len(seg),65535):buf.write(base64.b85decode(seg[i:i+65535]))
 buf.seek(0)
 return zipfile.ZipFile(buf)

def relevant(name,b):
 n=name.lower()
 return "disengagement" in n or "chamber" in n or b"disengagement-chamber" in b.lower() or b"disengagement chamber" in b.lower()

def files_at(ref):
 out={}
 with archive(ref) as z:
  for info in z.infolist():
   if info.filename not in {"disengagement_engine.py","static/css/disengagement_chamber.css","static/js/disengagement_engine.js","templates/disengagement_chamber.html"}:continue
   data=z.read(info.filename)
   if relevant(info.filename,data):out[info.filename]=data
 return out

def h(b):return hashlib.sha256(b).hexdigest()[:20]
def date(ref):return git("show","-s","--format=%cI",ref).decode().strip()
def audiolines(b):
 pat=re.compile(r"gain|volume|ceiling|limit|compress|distort|audio|oscillat|filter|0\\.35|0\\.3|db",re.I)
 return [(i,s.strip()[:220]) for i,s in enumerate(b.decode("utf8","replace").splitlines(),1) if pat.search(s)]

log=git("log","--all","--format=%H","--","main.py","aneira_assets.py","aneira_embedded_bundle.py").decode().splitlines()
refs=list(dict.fromkeys(["HEAD"]+log))
print("COMMITS_FOUND",len(log),"TO_ANALYZE",len(refs),flush=True)
snap=[]
for i,ref in enumerate(refs):
 try:
  files=files_at(ref); hashes={n:h(b) for n,b in files.items()}
  snap.append((ref,files,hashes))
  if not snap or (len(snap)>1 and hashes!=snap[-2][2]):print("REV",i,ref[:12],date(ref),"FILES",hashes,flush=True)
  if i==0:
   for name,body in files.items():
    lines=audiolines(body)
    print("CURRENT",name,"AUDIO_LINE_COUNT",len(lines),flush=True)
    for no,t in lines[:80]:print("CURRENT_AUDIO",name,no,t,flush=True)
 except Exception as e:
  if i%20==0:print("SKIP",i,ref[:12],type(e).__name__,str(e)[:100],flush=True)
for i in range(len(snap)-1):
 newer,nfiles,nh=snap[i];older,ofiles,oh=snap[i+1]
 for p in sorted(set(nh)|set(oh)):
  if nh.get(p)==oh.get(p):continue
  print("CHANGE",p,"OLDER",older[:12],oh.get(p),"NEWER",newer[:12],nh.get(p),flush=True)
  old=ofiles.get(p,b"").decode("utf8","replace").splitlines()
  new=nfiles.get(p,b"").decode("utf8","replace").splitlines()
  for s in list(difflib.unified_diff(old,new,fromfile=older[:12],tofile=newer[:12],n=1))[:45]:
   print("DIFF",s[:260],flush=True)
print("DONE")
