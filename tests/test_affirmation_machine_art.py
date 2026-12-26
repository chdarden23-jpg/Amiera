from pathlib import Path

from PIL import Image, ImageChops
import pytest

from aneira_affirmation_machine import CARD_LAYOUTS, END, H, OPTIONS, SOURCE, TOP, W, approved_assets, install_affirmation_machine, prepare_graphics
from aneira_unified_affirmations import Selection, normalized_input
from datetime import date

ROOT=Path(__file__).resolve().parents[1]

def test_exact_sources_and_dynamic_text_mask(tmp_path):
    approved_assets()
    prepare_graphics(tmp_path)
    for i in range(1,6):
        assert (tmp_path/f"approved-{i}.jpg").read_bytes()==(SOURCE/f"{i}.jpg").read_bytes()
    for name,number in (("teal",1),("purple",5)):
        with Image.open(SOURCE/f"{number}.jpg") as original,Image.open(tmp_path/f"{name}-top.png") as top,Image.open(tmp_path/f"{name}-bottom.png") as bottom:
            assert ImageChops.difference(original.crop((0,0,W,TOP)),top).getbbox() is None
            assert ImageChops.difference(original.crop((0,END,W,H)),bottom).getbbox() is None
    with Image.open(SOURCE/"5.jpg") as original,Image.open(tmp_path/"dispense.png") as masked:
        assert ImageChops.difference(original.crop((0,TOP,W,END)),masked).getbbox() is not None
        for _,_,(x,y,r,b) in CARD_LAYOUTS:
            masked.paste(original.crop((x,y,r,b)),(x,y-TOP))
        assert ImageChops.difference(original.crop((0,TOP,W,END)),masked).getbbox() is None

def test_all_approved_labels_keep_their_exact_wording_in_the_existing_engine():
    assert all(len(items)==len(set(items))==({"feelings":15,"needs":12,"desired":12}[key]) for key,items in OPTIONS.items())
    p=Selection(local_date=date.today(),**{k:list(v) for k,v in OPTIONS.items()})
    assert all(normalized_input(p)[key]==list(items) for key,items in OPTIONS.items())

def test_active_machine_preserves_original_functions_without_legacy_art(tmp_path):
    dashboard=tmp_path/"dashboard"
    dashboard.mkdir()
    template=dashboard/"affirmation_calibrator.html"
    original=(ROOT/"unified_affirmation_ui"/"index.html").read_text()
    template.write_text(original)
    install_affirmation_machine(tmp_path)
    actual=template.read_text()
    for marker in ('id="affirmation-form"','id="results"','id="vault"','id="record"','id="print-vault"','id="download-vault"','id="adaptive-workspace"'):
        assert actual.count(marker)==original.count(marker)==1
    assert actual.count('id="am-v2"')==actual.count('id="am-tools"')==1
    assert 'id="am-machine"' not in actual
    assert '/static/affirmation-machine/' not in actual
    assert '</dialog><div id="print-root" aria-hidden="true"></div></body>' in actual
    assert (tmp_path/"static/affirmation-machine-v2/release-ready.json").is_file()
