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


refs=["2e44bd00c139","HEAD"]
js={}
for ref in refs:
 files=files_at(ref)
 data=files["static/js/disengagement_engine.js"].decode("utf8","replace")
 js[ref]=data
 audio=re.search(r"class AudioEngine{.*?(?=const audio=new AudioEngine)",data,re.S)
 print("AUDIO_BEGIN",ref)
 print(audio.group(0) if audio else "NOT_FOUND")
 print("AUDIO_END",ref)
 print("TOTAL_LINES",ref,len(data.splitlines()),"LEN",len(data))
a,b=js[refs[0]],js[refs[1]]
matcher=difflib.SequenceMatcher(None,a,b,autojunk=False)
for tag,i,j,k,l in matcher.get_opcodes():
 if tag=="equal":continue
 print("DELTA",tag,"FROM",i,j,repr(a[max(0,i-90):min(len(a),j+90)]),"TO",k,l,repr(b[max(0,k-90):min(len(b),l+90)]))
