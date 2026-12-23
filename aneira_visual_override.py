#!/usr/bin/env python3
"""ANEIRA owner-only presentation retirement gates; never deploys production.

Use on design/aneira-owner-visual-contract-20261223:
    python3 aneira_visual_override.py --apply
    python3 aneira_visual_override.py --verify
"""
from __future__ import annotations
import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parent
TARGET="design/aneira-owner-visual-contract-20261223"
PROD="aneira-postgres-migration"
BASE="475b314817b0b4de559568e241ee639547cfc222"
CSS=ROOT/"luxury_ui"/"owner-native.css"
STYLE=ROOT/"docs"/"aneira_style_retirement_manifest.md"
ART=ROOT/"docs"/"aneira_reference_art_manifest.md"
ORDER="@layer aneira-reset, aneira-legacy, aneira-tokens, aneira-owner-native, aneira-utilities;"
LAYER="@layer aneira-owner-native {"
FUNCTIONAL=(" :is([hidden],[data-an-retired])", "#gh-approved-home[hidden]", "body:has(#result:not([hidden])) #dc-locked", "#sleepBlackoutWake:not([hidden])", "#gh-approved-home .gh-sr")
PRESERVE=("dv_exact_ui/mobile.css","grief_home_ui/mobile.css","achievement_center_ui/home-v2.css","sessions_master/master.css","aneira_routines_luxe.css")

def git(*args):
    return subprocess.run(["git",*args],cwd=ROOT,text=True,capture_output=True)

def strip_important(code):
    """Lexically remove CSS priorities outside strings and comments."""
    out=[]; i=0; q=""; comment=False; removed=0
    while i<len(code):
        c=code[i]; nxt=code[i+1:i+2]
        if comment:
            if c=="*" and nxt=="/":out.append("*/");i+=2;comment=False
            else:out.append(c);i+=1
            continue
        if q:
            out.append(c)
            if c=="\\":out.append(nxt);i+=2;continue
            if c==q:q=""
            i+=1;continue
        if c=="/" and nxt=="*":out.append("/*");i+=2;comment=True;continue
        if c in ("'",'"'):q=c;out.append(c);i+=1;continue
        m=re.match(r"!\s*important\b",code[i:],re.I) if c=="!" else None
        if m:i+=m.end();removed+=1;continue
        out.append(c);i+=1
    return "".join(out),removed

def is_functional(line):
    return any(fragment.strip() in line for fragment in FUNCTIONAL)

def transform(css):
    if css.startswith(ORDER) and LAYER in css:
        return css,0
    removed=0;out=[]
    for line in css.splitlines():
        if is_functional(line):out.append(line)
        else:
            fixed,n=strip_important(line);removed+=n;out.append(fixed)
    final=ORDER+"\n"+LAYER+"\n"+"\n".join(out).strip()+"\n}\n"
    return final,removed

def check_protected():
    result=git("diff","--name-only",BASE)
    if result.returncode:
        return ["git diff failed: "+result.stderr.strip()]
    blocked=[]
    exact={"aneira_public_home_approved.py","intelligence.py","reality_check_engine.py"}
    for name in result.stdout.splitlines():
        low=name.lower()
        if name in exact or any(x in low for x in ("admin","stripe","public_home","public_brand","legal","auth","migration")):
            blocked.append(name)
        if name.endswith(".py") and name not in ("aneira_owner_visual.py","aneira_visual_standard.py","aneira_authorized_palette.py","aneira_visual_override.py") and not name.startswith("test") and not name.startswith("tests/") and name not in ("aneira_owner_home.py","aneira_luxury_presentation.py","luxury_ui/owner_visual_qa.py"):
            blocked.append(name+" [review Python presentation versus logic]")
    return sorted(set(blocked))

def main():
    p=argparse.ArgumentParser(); mode=p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--apply",action="store_true");mode.add_argument("--verify",action="store_true")
    args=p.parse_args()
    branch=git("branch","--show-current")
    if branch.returncode or branch.stdout.strip()!=TARGET:
        print("ABORT branch mismatch: "+branch.stdout.strip()+" "+branch.stderr.strip(),file=sys.stderr);return 2
    before=CSS.read_text(); after,removed=transform(before)
    if args.apply and after!=before:
        backup=ROOT/".aneira_override_backup"/"owner-native.css.bak"
        backup.parent.mkdir(parents=True,exist_ok=True)
        if not backup.exists():shutil.copy2(CSS,backup)
        CSS.write_text(after)
    actual=CSS.read_text()
    # Do not touch existing owner manifests on repeat execution.
    if args.apply and not STYLE.exists():raise RuntimeError("Required retirement manifest missing; do not invent retirements")
    if args.apply and not ART.exists():raise RuntimeError("Required artwork dependency manifest missing")
    remaining=len(re.findall(r"!\s*important\b",actual,re.I))
    failures=[]
    if not actual.startswith(ORDER) or LAYER not in actual:failures.append("authoritative cascade missing")
    if remaining>11:failures.append("excess owner important: "+str(remaining))
    for rel in PRESERVE:
        x=(ROOT/rel).read_text()
        if not x.lstrip().startswith("@layer aneira-legacy {"):failures.append(rel+" not source layered")
    from aneira_visual_standard import THEMES
    if set(THEMES)!={"amethyst","botanical","burgundy","charcoal"}:failures.append("theme identifiers changed")
    font=(ROOT/"luxury_ui/fonts.css").read_text()
    if not all(x in font for x in ("Playfair Display","Inter")):failures.append("fonts missing")
    protected=check_protected()
    if protected:failures.append("protected diff review: "+repr(protected))
    artdir=ROOT/"luxury_ui/reference-art"
    actual_art=len([x for x in artdir.rglob("*") if x.is_file()]) if artdir.exists() else 0
    print(json.dumps({"mode":"apply" if args.apply else "verify","branch":TARGET,"owner_important_before":len(re.findall(r"!\s*important\b",before,re.I)),"owner_important_after":remaining,"removed_this_run":removed,"reference_art_count":actual_art,"protected_diff_review":protected,"failures":failures},indent=2))
    if failures:
        print("GATE FAILED: "+"; ".join(failures),file=sys.stderr);return 2
    return 0
if __name__=="__main__":raise SystemExit(main())
