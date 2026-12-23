"""Owner-authorized palette source audit and geometry-preserving artwork derivatives."""
from pathlib import Path
import json
import re
from collections import Counter

SPEC = json.loads((Path(__file__).parent / "luxury_ui" / "authorized-palettes.json").read_text())
PALETTES = SPEC["themes"]
METAL = SPEC["metal"]
GOLD_ACTION = SPEC["gold_action"]
EDGE_COLORS = {key: ("#" + item["core"][5]).encode("ascii") for key,item in PALETTES.items()}
HEX = re.compile(r"(?<![\w-])#([0-9a-fA-F]{8}|[0-9a-fA-F]{6}|[0-9a-fA-F]{4}|[0-9a-fA-F]{3})(?![\w-])")

def burgundy_derivative(source, destination):
    """New colorway from intact source geometry. No crop, scale or alpha edit."""
    from PIL import Image
    import numpy as np
    source, destination = Path(source), Path(destination)
    with Image.open(source) as original:
        rgba = original.convert("RGBA")
        rgb = np.array(rgba, dtype=np.uint8)
        hsv = np.asarray(rgba.convert("RGB").convert("HSV"), dtype=np.float32)/255
        h,s,v = hsv[:,:,0],hsv[:,:,1],hsv[:,:,2]
        def smooth(x):
            x=np.clip(x,0,1)
            return x*x*(3-2*x)
        # Preserve existing gold, pale paper, neutral pixels and alpha.
        dist=np.abs((h-0.83+0.5)%1-0.5)
        weight=smooth((0.25-dist)/0.12)*smooth((s-0.08)/0.22)
        colors=("380410","490615","710B27","880E30","9B1537","B82548","EFB8B4")
        stops=np.array([[int(x[i:i+2],16) for i in (0,2,4)] for x in colors],dtype=np.float32)
        levels=np.array([0,.14,.30,.44,.58,.73,1.0])
        mapped=np.stack([np.interp(v,levels,stops[:,i]) for i in range(3)],axis=-1)
        result=rgb.copy()
        result[:,:,:3]=np.rint(rgb[:,:,:3]*(1-weight[...,None])+mapped*weight[...,None]).astype(np.uint8)
        assert np.array_equal(result[:,:,3],rgb[:,:,3])
        assert np.array_equal(result[weight==0],rgb[weight==0])
        image=Image.fromarray(result,"RGBA")
        destination.parent.mkdir(parents=True,exist_ok=True)
        if destination.suffix.lower() in (".jpg",".jpeg"):
            image.convert("RGB").save(destination,quality=96,subsampling=0)
        elif destination.suffix.lower()==".webp":
            image.save(destination,lossless=True,method=1)
        else:
            image.save(destination)
        with Image.open(destination) as check:
            assert check.size==original.size

def inventory(root):
    """Enumerate unresolved literal colors. Not a browser certification."""
    root=Path(root)
    allowed=set(METAL+GOLD_ACTION+SPEC["shared_light"]+SPEC["metal_additional"])
    for p in PALETTES.values():
        for value in p.values():
            if isinstance(value,list):allowed.update(value)
            elif isinstance(value,str):allowed.add(value)
    report={}
    for path in sorted(root.rglob("*")):
        if not path.is_file() or path.suffix not in (".css",".svg",".html"):continue
        if any(x in path.parts for x in (".git","node_modules","dv_exact_ui","grief_home_ui","dv_emotional_mobile","education_phone_ui")):continue
        values=Counter()
        for match in HEX.finditer(path.read_text(errors="replace")):
            value=match.group(1).upper()
            if len(value) in (3,4):value="".join(c*2 for c in value[:3])
            else:value=value[:6]
            if value not in allowed:values[value]+=1
        if values:report[str(path.relative_to(root))]=dict(values)
    return report

if __name__=="__main__":
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument("--root",default=".")
    parser.add_argument("--out",default="palette-audit.json")
    args=parser.parse_args()
    result=inventory(args.root)
    Path(args.out).write_text(json.dumps(result,indent=2))
    print("Unresolved source literals:",sum(sum(v.values()) for v in result.values()),"files:",len(result))
