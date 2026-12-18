from pathlib import Path
import hashlib,json
import numpy as np
import cv2
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import spsolve
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]/'achievement_center_ui'
SOURCE=ROOT/'achievement-home-approved.webp'
EXPECTED='99c3fef182b96e908b0f67581f3212e6a0157cbcc6029802c342d8f09e624f78'
assert hashlib.sha256(SOURCE.read_bytes()).hexdigest()==EXPECTED
im=Image.open(SOURCE);assert im.size==(1024,1536)
rgb=np.array(im.convert('RGB')); adjusted=rgb.copy()
# Masks refer to the exact source coordinates, and protect the original ornament, gold rim and line decoration.
regions={
 'intro':((69,387,959,531),'dark'),
 'input':((83,615,735,659),'dark'),
 'submit':((344,722,682,769),'light'),
 'workspace':((137,854,921,951),'dark'),
 'current':((109,1008,459,1096),'light'),
 'milestones':((570,1008,965,1096),'light'),
 'strategy':((122,1176,435,1267),'light'),
 'create':((590,1176,957,1267),'light'),
 'routines':((146,1343,416,1435),'light'),
 'progress':((545,1343,967,1435),'light'),
}
def restore_glyphs(zone, stencil):
    selected=stencil.astype(bool); rows,cols=np.where(selected)
    if not len(rows): return zone.copy()
    h,w=selected.shape; ids=np.full((h,w),-1,dtype=np.int32); ids[rows,cols]=np.arange(len(rows)); idx=np.arange(len(rows))
    rr=[idx];cc=[idx];diag=np.zeros(len(rows));vv=[diag];rhs=np.zeros((len(rows),3))
    for dy,dx in ((1,0),(-1,0),(0,1),(0,-1)):
        y,x=rows+dy,cols+dx;valid=(y>=0)&(y<h)&(x>=0)&(x<w);ii=idx[valid];y,x=y[valid],x[valid];diag[ii]+=1;other=ids[y,x];inside=other>=0
        rr.append(ii[inside]);cc.append(other[inside]);vv.append(np.full(inside.sum(),-1.0));rhs[ii[~inside]]+=zone[y[~inside],x[~inside]]
    matrix=coo_matrix((np.concatenate(vv),(np.concatenate(rr),np.concatenate(cc))),shape=(len(rows),len(rows))).tocsr()
    filled=zone.copy();filled[rows,cols]=np.clip(np.rint(spsolve(matrix,rhs)),0,255).astype(np.uint8)
    return filled
mask=np.zeros(rgb.shape[:2],np.uint8);placeholder_mask=np.zeros_like(mask)
for name,(box,kind) in regions.items():
 l,t,r,b=box;z=rgb[t:b,l:r].astype(np.int16)
 if kind=='dark':
  # Burgundy and near-black letter pixels on light champagne/cream.
  selected=(z[:,:,1]<166)&(z[:,:,0]-z[:,:,1]>21)&(z[:,:,2]<190)
 else:
  # Cream/gold glyphs on burgundy. The localized bounds exclude rims and lower gold line.
  selected=(z[:,:,0]>157)&(z[:,:,1]>115)&(z[:,:,2]>73)
 m=cv2.dilate(selected.astype(np.uint8)*255,np.ones((5,5),np.uint8))
 mask[t:b,l:r]=m
 if name=='input':placeholder_mask[t:b,l:r]=m
 # Vertical harmonic-style interpolation from nearby source rows is less prone to halos
 # than painting a rectangular solid fill; only actual dilated glyph pixels are touched.
 patch=restore_glyphs(rgb[t:b,l:r],m)
 adjusted[t:b,l:r]=patch
assert np.array_equal(adjusted[mask==0],rgb[mask==0])
desktop=rgb.copy();desktop[placeholder_mask>0]=adjusted[placeholder_mask>0]

# Source bands remain exactly full-width. Three-slice vertical rendering will stretch
# only the clean central background and straight frame sides, never corners or ornaments.
bands={'hero':(0,385),'intro':(385,542),'divider':(542,589),'input':(589,699),'submit':(699,797),'wave':(797,851),'workspace':(851,975),'row1':(975,1143),'row2':(1143,1312),'row3':(1312,1484),'foot':(1484,1536)}
for name,(t,b) in bands.items():
 if name in {"hero","divider","wave","foot"}: continue
 Image.fromarray(adjusted[t:b]).save(ROOT/f'achievement-home-{name}.webp',lossless=True,method=4)
manifest={'source_sha256':EXPECTED,'source_dimensions':[1024,1536],'regions':{name:{'bounds':box,'kind':kind} for name,(box,kind) in regions.items()},'bands':bands,'changed_source_pixels':int(np.any(adjusted!=rgb,axis=2).sum()),'outside_masks_unchanged':True}
(ROOT/'achievement-home-geometry.json').write_text(json.dumps(manifest,indent=2)+'\n')
print(json.dumps(manifest));print(sum(p.stat().st_size for p in ROOT.glob('achievement-home-*.webp')))
