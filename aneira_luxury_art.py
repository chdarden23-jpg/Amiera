"""Generate theme-specific decorative artwork derivatives; originals remain
byte-identical. The allowlist preserves the Breathing Bubble, Cognitive Shuffle,
SleepScapes and the Reality Check portrait. Explicitly authorized Grief, DV and
Affirmation Machine and separate Reality Check ornamental chromatic derivatives leave the source art immutable.
No geometry or alpha changes. All generated assets are static and contain no
member data. Color conversion preserves gold, neutral and photographic skin
hues; it is not a universal filter on the application or on live controls."""
from pathlib import Path
import logging
import base64
import io
import zipfile
import numpy as np
from PIL import Image

LOG=logging.getLogger(__name__)
HERE=Path(__file__).resolve().parent
THEMES={"botanical":(151/360,.68),"amethyst":(278/360,.72),"charcoal":(0,0.0),"burgundy":(344/360,.88)}
EXTS={".webp",".jpg",".jpeg",".png"}
# Measured form boundaries excluding the separate baked navigation/footer.
CHECKIN_FRAME_FORM_BOUNDS={"rose":(394,1228),"sapphire":(369,1209)}
def transform(src, dest, theme, keep_rect=None):
    with Image.open(src) as image:
        rgba=image.convert("RGBA")
        hsv=np.asarray(rgba.convert("RGB").convert("HSV"),dtype=np.float32)/255
        h,s,v=hsv[:,:,0],hsv[:,:,1],hsv[:,:,2]
        # Smooth circular gold protection and luminance-preserving RGB blend.
        # No hard hue boundaries: these caused posterization on peach paper.
        # Pale paper approaches warm ivory, never pastel green or lavender.
        def smooth(x):
            x=np.clip(x,0,1)
            return x*x*(3-2*x)
        gold_distance=np.abs((h-42/360+.5)%1-.5)*360
        gold=np.exp(-.5*(gold_distance/13)**2)*smooth((s-.22)/.25)
        chroma=smooth((s-.025)/.15)
        strength=chroma*(1-gold)
        target,saturation=THEMES[theme]
        original_rgb=np.asarray(rgba.convert("RGB"),dtype=np.float32)/255
        mapped=np.stack([np.full_like(h,target),np.minimum(s,saturation),v],axis=-1)
        themed=np.asarray(Image.fromarray(np.round(mapped*255).astype("uint8"),"HSV").convert("RGB"),dtype=np.float32)/255
        pale=smooth((v-.65)/.25)*smooth((.62-s)/.4)*(1-gold)
        ivory=np.stack([v,v*.988,v*.966],axis=-1)
        mixed=original_rgb*(1-strength[...,None])+themed*strength[...,None]
        mixed=mixed*(1-pale[...,None])+ivory*pale[...,None]
        rgb=Image.fromarray(np.round(np.clip(mixed,0,1)*255).astype("uint8"),"RGB")
        if keep_rect:
            w,hh=rgba.size
            rect=tuple(round(n*d) for n,d in zip(keep_rect,(w,hh,w,hh)))
            rgb.paste(rgba.convert("RGB").crop(rect),rect)
        rgb.putalpha(rgba.getchannel("A"))
        dest.parent.mkdir(parents=True,exist_ok=True)
        rgb.save(dest,format="WEBP",lossless=True,method=2)

def build_art(root,target, *, public_only=False):
    root=Path(root);target=Path(target)
    assets={}
    def add(key,src,keep=None):
        src=Path(src)
        if src.is_file() and src.suffix.lower() in EXTS:
            assets[key]=(src,keep)
        else:LOG.warning("Luxury decorative asset unavailable: %s",key)
    # External organization artwork is exempt from internal retirement.
    # No internal reference derivatives are produced by this path.
    for f in (HERE / "org_access_ui").glob("*"):
        if f.suffix.lower() in EXTS: add("org-" + f.stem, f)
    rules=[]
    for theme in THEMES:
        lines=[]
        for key,(src,keep) in assets.items():
            dest=target/"art"/theme/(key+".webp")
            if theme=="burgundy":
                from aneira_authorized_palette import burgundy_derivative
                burgundy_derivative(src,dest)
            else: transform(src,dest,theme,keep)
            lines.append(f"--art-{key}:url('/static/luxury/art/{theme}/{key}.webp');")
        rules.append(f'html[data-aneira-theme="{theme}"]{{'+''.join(lines)+'}')
    for name in ("overview","tools","licensing"):
        if "org-"+name in assets:
            rules.append(f'html[data-aneira-theme] .org-master img[src*="/{name}."]{{content:var(--art-org-{name})!important}}')
    (target/"art.css").write_text("\n".join(rules),encoding="utf-8")
    return sorted(assets)
