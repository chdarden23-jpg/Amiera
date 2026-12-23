from pathlib import Path
import re
from aneira_authorized_palette import PALETTES, METAL, GOLD_ACTION, EDGE_COLORS, inventory, burgundy_derivative
ROOT=Path(__file__).resolve().parents[1]

def test_authorized_palette_source():
    master=(ROOT/"luxury_ui/master.css").read_text()
    assert set(PALETTES)=={"botanical","amethyst","burgundy","charcoal"}
    assert ",".join("#"+x for x in METAL) in master
    assert ",".join("#"+x for x in GOLD_ACTION) in master
    keys=("brand","feature","cta","paper","canvas","metal","gold-action","ink","muted","depth-color")
    for filename in ("integration.css","royal_luxury_finish.css"):
        css=(ROOT/"luxury_ui"/filename).read_text()
        for key in keys:
            assert not re.search(r"--an-"+key+r"\s*:",css), (filename,key)
    account=(ROOT/"account_ui/index.html").read_text()
    for theme in PALETTES:
        assert 'value="'+theme+'"' in account
    assert EDGE_COLORS=={"botanical":b"#328568","amethyst":b"#76368A","charcoal":b"#696970","burgundy":b"#B82548"}

def test_burgundy_art_keeps_original_and_geometry(tmp_path):
    from PIL import Image
    src=tmp_path/"original.png"
    dest=tmp_path/"burgundy.png"
    im=Image.new("RGBA",(9,7),(100,20,120,190))
    im.putpixel((0,0),(255,230,176,255))
    im.save(src)
    original=src.read_bytes()
    burgundy_derivative(src,dest)
    assert src.read_bytes()==original
    with Image.open(dest) as result:
        assert result.size==im.size
        assert result.getchannel("A").tobytes()==im.getchannel("A").tobytes()
        assert result.getpixel((0,0))==im.getpixel((0,0))
        assert result.getpixel((1,1))!=im.getpixel((1,1))
