#!/usr/bin/env python3
import subprocess,re
def g(*a):
 r=subprocess.run(["git",*a],capture_output=True)
 return r.stdout if r.returncode==0 else b""
refs=g("log","--all","--format=%H","--","main.py","aneira_assets.py","aneira_embedded_bundle.py").decode().splitlines()
print("TOTAL",len(refs))
for i in list(dict.fromkeys(list(range(0,min(301,len(refs)),10))+[min(20,len(refs)-1),min(35,len(refs)-1),len(refs)-1])):
 ref=refs[i]
 names=g("ls-tree","-r","--name-only",ref).decode().splitlines()
 targets=[x for x in names if any(k in x.lower() for k in ("disengage","chamber","bundle","asset","main.py","archive","back"))]
 dt=g("show","-s","--format=%cI",ref).decode().strip()
 head=g("show",ref+":main.py")
 assets=g("show",ref+":aneira_assets.py")
 eb=g("show",ref+":aneira_embedded_bundle.py")
 matches=[(m.start(),head[max(0,m.start()-120):m.start()+220].decode("utf8","replace").replace("\n"," ")[:320]) for m in list(re.finditer(b"disengagement",head,re.I))[:2]]
 print("SNAP",i,ref[:14],dt,"HEAD",len(head),"ASSETS",len(assets),"BUNDLE",len(eb),"FILES",targets[:25],"DISENGAGEMENT_CONTEXT",matches,flush=True)

# Decode preserved legacy ANEIRA source archives without importing application modules.
import ast,base64,io,zipfile
for legacy in ["ANEIRA_Journey_New_Link_main.py","ANEIRA_Assessments_main.py"]:
 raw=g("show","HEAD:"+legacy).decode("utf8","replace")
 try:
  t=ast.parse(raw)
  enc=next(ast.literal_eval(n.value) for n in t.body if isinstance(n,ast.Assign) and any(isinstance(q,ast.Name) and q.id=="_PAYLOAD" for q in n.targets))
  archive=zipfile.ZipFile(io.BytesIO(base64.b85decode(enc)))
  matches=[n for n in archive.namelist() if "disengagement" in n.lower() or "chamber" in n.lower()]
  print("LEGACY_ARCHIVE",legacy,"files",len(archive.namelist()),"matching",matches,flush=True)
 except Exception as e:print("LEGACY_ERROR",legacy,type(e).__name__,str(e)[:250],flush=True)
# Extract current Chamber JS to inspect exact gain and frequency math.
raw=g("show","HEAD:aneira_embedded_bundle.py").decode("utf8","replace")
other=g("show","HEAD:aneira_assets.py").decode("utf8","replace")
try:
 a=next(ast.literal_eval(n.value) for n in ast.parse(raw).body if isinstance(n,ast.Assign) and any(isinstance(q,ast.Name) and q.id=="PAYLOAD_PART_ONE" for q in n.targets))
 b=next(ast.literal_eval(n.value) for n in ast.parse(other).body if isinstance(n,ast.Assign) and any(isinstance(q,ast.Name) and q.id=="PAYLOAD_PART_TWO" for q in n.targets))
 out=io.BytesIO()
 for seg in (a,b):
  for pos in range(0,len(seg),65535):out.write(base64.b85decode(seg[pos:pos+65535]))
 out.seek(0)
 with zipfile.ZipFile(out) as archive:
  js=archive.read("static/js/disengagement_engine.js").decode("utf8")
  print("CHAMBER_JS_BEGIN\n"+js+"\nCHAMBER_JS_END",flush=True)
except Exception as e: print("CURRENT_AUDIO_ERROR",type(e).__name__,str(e)[:250],flush=True)
