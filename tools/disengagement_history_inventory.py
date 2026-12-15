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
