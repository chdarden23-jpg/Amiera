"""Regenerate exact homepage sections from the immutable JPEG. Requires Pillow, NumPy, SciPy and OpenCV."""
from pathlib import Path
import hashlib
import json
import cv2
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import spsolve
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / 'static/member-home/garamond-master/exact'
EXPECTED = '422e67aba012e0d7191800e8747ee80e96fb2699313990e73552604376d7086c'
SLICES = {
    'header': (0, 94), 'affirmation': (94, 343),
    'daily-heading': (343, 416), 'daily': (416, 667),
    'core-heading': (667, 742), 'core-first': (742, 863),
    'core-second': (863, 989), 'core-third': (989, 1135),
    'support-heading': (1135, 1217), 'support': (1217, 1352),
    'lotus': (1352, 1536),
}
# Each box limits its glyph mask. All coordinates are left/top inclusive, right/bottom exclusive.
MASKS = {
    'affirmation': ((208, 204, 824, 315), 'dark'),
    'streak': ((487, 526, 538, 590), 'gold'),
    'breathing-caption': ((140, 784, 426, 809), 'dark'),
    'rumination-caption': ((100, 1030, 459, 1074), 'dark'),
}

def fill_from_surrounding_pixels(zone, mask):
    # Discrete harmonic interpolation, constrained exclusively by the existing source pixels.
    selected = mask.astype(bool)
    rows, cols = np.where(selected)
    ids = np.full(selected.shape, -1, dtype=np.int32)
    ids[rows, cols] = np.arange(len(rows))
    indices = np.arange(len(rows))
    out_rows, out_cols, out_values = [indices], [indices], [np.zeros(len(rows))]
    rhs = np.zeros((len(rows), 3))
    center = out_values[0]
    for dy, dx in ((1,0),(-1,0),(0,1),(0,-1)):
        ny, nx = rows+dy, cols+dx
        valid = (ny>=0)&(nx>=0)&(ny<zone.shape[0])&(nx<zone.shape[1])
        center[valid] += 1
        my, mx = ny[valid], nx[valid]
        idx = indices[valid]
        other = ids[my,mx]
        inside = other >= 0
        out_rows.append(idx[inside])
        out_cols.append(other[inside])
        out_values.append(np.full(inside.sum(), -1))
        rhs[idx[~inside]] += zone[my[~inside],mx[~inside]]
    a=coo_matrix((np.concatenate(out_values),(np.concatenate(out_rows),np.concatenate(out_cols))),
                 shape=(len(rows),len(rows))).tocsr()
    solution=spsolve(a,rhs)
    patched=zone.copy()
    patched[rows,cols]=np.clip(np.rint(solution),0,255).astype(np.uint8)
    return patched


def main():
    p = DEST / 'source-422e67a.jpg'
    digest = hashlib.sha256(p.read_bytes()).hexdigest()
    if digest != EXPECTED:
        raise SystemExit(f'Unapproved source SHA-256: {digest}')
    with Image.open(p) as opened:
        if opened.size != (1024,1536) or opened.format != 'JPEG':
            raise SystemExit('Unapproved source geometry or format')
        rgb = np.array(opened.convert('RGB'))
    adjusted = rgb.copy()
    stencil = np.zeros(rgb.shape[:2], np.uint8)
    for coords, mode in MASKS.values():
        l,t,r,b = coords
        # Find actual glyph pixels; protect surrounding cream grain, lighting and gold ornaments.
        zone = rgb[t:b,l:r]
        val = zone.astype(np.int16).mean(axis=2)
        points = val < 189 if mode == 'dark' else (val > 135) & (zone[:,:,1] > 125)
        mask = cv2.dilate(points.astype(np.uint8)*255, np.ones((5,5),dtype=np.uint8))
        stencil[t:b,l:r] = mask
        patch = fill_from_surrounding_pixels(zone, mask)
        adjusted[t:b,l:r] = patch
    assert np.array_equal(adjusted[stencil==0],rgb[stencil==0])
    for name,(top,bottom) in SLICES.items():
        cropped = Image.fromarray(adjusted[top:bottom])
        out = DEST / f'{name}.webp'
        cropped.save(out, lossless=True, quality=100, method=3)
        with Image.open(out) as decoded:
            assert np.array_equal(np.array(decoded.convert('RGB')),adjusted[top:bottom])
    # One image plane for the browser; avoids subpixel sampling differences at slice seams.
    composite=DEST/'composition.webp'
    Image.fromarray(adjusted).save(composite,lossless=True,quality=100,method=3)
    with Image.open(composite) as decoded:
        assert np.array_equal(np.array(decoded.convert('RGB')),adjusted)
    output = {'source_sha256': digest,'source_dimensions':[1024,1536],
        'extraction_boxes':{n:[0,t,1024,b] for n,(t,b) in SLICES.items()},
        'glyph_mask_bounds':{n:list(bounds) for n,(bounds,_) in MASKS.items()},
        'modified_source_pixels':int(np.any(rgb!=adjusted,axis=2).sum()),
        'matching_pixels_outside_masks':True}
    (DEST/'geometry.json').write_text(json.dumps(output,indent=2)+'\n')
    print(json.dumps(output))
if __name__ == '__main__':
    main()
