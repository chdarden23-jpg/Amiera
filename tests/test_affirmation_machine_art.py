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
    assert all(len(items)==len(set(items))==12 for items in OPTIONS.values())
    p=Selection(local_date=date.today(),**{k:list(v) for k,v in OPTIONS.items()})
    assert all(normalized_input(p)[key]==list(items) for key,items in OPTIONS.items())

def test_machine_markup_keeps_vault_controls_and_original_form(tmp_path, monkeypatch):
    monkeypatch.delenv("RENDER_SERVICE_ID",raising=False)
    dashboard=tmp_path/"dashboard"
    dashboard.mkdir()
    template=dashboard/"affirmation_calibrator.html"
    original=(ROOT/"unified_affirmation_ui"/"index.html").read_text()
    template.write_text(original)
    install_affirmation_machine(tmp_path)
    actual=template.read_text()
    for marker in ('id="affirmation-form"','id="results"','id="vault"','id="record"','id="print-vault"','id="download-vault"'):
        assert actual.count(marker)==original.count(marker)==1
    assert actual.count('id="am-machine"')==actual.count('id="am-tools"')==1
    assert actual.count('class="am-results-actions"')==actual.count('id="am-card-dialog"')==1
    assert '</dialog><div id="print-root" aria-hidden="true"></div></body>' in actual
    for label in ("Generate More", "Save to Vault", "Print"):
        assert f">{label}</button>" in actual
    assert (tmp_path/"static/affirmation-machine/release-ready.json").is_file()

def test_production_keeps_existing_interface_until_live_provider_check_passes(tmp_path,monkeypatch):
    from types import SimpleNamespace
    import aneira_affirmation_machine as machine
    monkeypatch.setenv("RENDER_SERVICE_ID","srv-db5j8najnfac73amo9i0")
    monkeypatch.setattr(machine,"RECEIPT_DIR",tmp_path)
    class Immediate:
        def __init__(self, target, **unused):
            self.target=target
        def start(self):
            self.target()
    monkeypatch.setattr(machine,"Thread",Immediate)
    monkeypatch.setattr(machine,"prepare_graphics",lambda p:p.mkdir(parents=True,exist_ok=True))
    dash=tmp_path/"dashboard";dash.mkdir()
    template=dash/"affirmation_calibrator.html"
    legacy=(ROOT/"unified_affirmation_ui"/"index.html").read_text()
    template.write_text(legacy)
    events=[]
    app=SimpleNamespace(router=SimpleNamespace(add_event_handler=lambda name,callback:events.append(callback)))
    def fail(*args):
        raise OSError("Provider unavailable")
    machine.install_affirmation_machine(tmp_path,app,fail)
    assert template.read_text()==legacy
    events.pop()()
    assert template.read_text()==legacy
    def live(inputs,previous,checkin):
        assert not previous and checkin is None
        assert all(inputs[key] for key in ("feelings","needs","desired"))
        return [{"type":t,"text":"Synthetic response used in this test only."} for t in ("reality","mantra","standard")]
    machine.install_affirmation_machine(tmp_path,app,live)
    events.pop()()
    assert 'id="am-machine"' in template.read_text()
    assert (tmp_path/"static/affirmation-machine/release-ready.json").is_file()
