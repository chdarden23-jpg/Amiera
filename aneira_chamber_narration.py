"""Install prerecorded narration only, after the original Chamber restore."""

from hashlib import sha256
import json
from pathlib import Path

from aneira_disengagement_original import _audio_class_span

SOURCE = Path(__file__).resolve().parent / "chamber_narration"
CONTROLLER = "disengagement_engine.js"
ORIGINAL_CONTROLLER_SHA256 = "dc9352c17e3ab994935699286ae7255ff34a90dded12ca4af6889c5769cbfd2b"


def _digest(data):
    return sha256(data).hexdigest()



def _apply_narration_only(original, reference):
    """Apply exactly four audited voice edits to the historical controller."""
    old_voice = b"function speechCancel(){if('speechSynthesis'in window)speechSynthesis.cancel()}function speak(t){speechCancel();if(!els.voice.checked||!('speechSynthesis'in window))return;const u=new SpeechSynthesisUtterance(t);u.rate=.88;u.pitch=.96;u.volume=Math.min(1,Number(els.volume.value)/100+.15);speechSynthesis.speak(u)}\n"
    new_voice = b"""// Prerecorded ANEIRA narration. This player is independent of the soundscape AudioEngine.
const narration=new Audio();narration.preload='auto';let narrationKey='';
function speechCancel(reset=true){narration.pause();if(reset){narrationKey='';if(narration.hasAttribute('src')){narration.removeAttribute('src');narration.load()}}}
function speak(){
 if(!els.voice.checked)return;
 const key=modeId+'-'+(step+1);
 if(narrationKey!==key){
  speechCancel();narrationKey=key;narration.src='/disengagement-chamber/api/narration/'+key+'.mp3';
 }else if(narration.ended){return}
 narration.volume=Math.min(1,Number(els.volume.value)/100+.15);
 narration.play().catch(()=>{});
}
"""
    edits = (
        (old_voice, new_voice),
        (b"speak(s.text);clearTimeout(timer);", b"speak();clearTimeout(timer);"),
        (b"state='paused';clearTimeout(timer);speechCancel();audio.stop();",
         b"state='paused';clearTimeout(timer);speechCancel(false);audio.stop();"),
        (b"els.volume.addEventListener('input',()=>audio.volume());",
         b"els.volume.addEventListener('input',()=>{audio.volume();narration.volume=Math.min(1,Number(els.volume.value)/100+.15)});"),
    )
    candidate = original
    for old, new in edits:
        if candidate.count(old) != 1:
            raise RuntimeError("Historical Chamber narration anchor changed.")
        candidate = candidate.replace(old, new, 1)
    if candidate != reference:
        raise RuntimeError("Chamber controller contains unexpected non-narration changes.")
    return candidate


def install_chamber_narration(runtime_root):
    root = Path(runtime_root)
    controller = root / "static" / "js" / CONTROLLER
    template = root / "templates" / "disengagement_chamber.html"
    original = controller.read_bytes()
    if _digest(original) != ORIGINAL_CONTROLLER_SHA256:
        raise RuntimeError("The restored Chamber controller has changed; refusing to overwrite it.")

    manifest = json.loads((SOURCE / "manifest.json").read_text(encoding="utf-8"))
    names = set(manifest) - {CONTROLLER}
    if len(names) != 25 or names != {f"audio/{p.name}" for p in (SOURCE / "audio").glob("*.mp3")}:
        raise RuntimeError("Missing or unexpected Chamber narration clips.")
    for name, expected in manifest.items():
        if _digest((SOURCE / name).read_bytes()) != expected:
            raise RuntimeError(f"Chamber narration integrity mismatch: {name}")

    update = (SOURCE / CONTROLLER).read_bytes()
    old_js, new_js = original.decode("utf-8"), update.decode("utf-8")
    a, b = _audio_class_span(old_js)
    c, d = _audio_class_span(new_js)
    if old_js[a:b] != new_js[c:d]:
        raise RuntimeError("The Chamber acoustic engine must remain identical.")

    html = template.read_bytes()
    ref = b'src="/static/js/disengagement_engine.js"'
    if html.count(ref) != 1:
        raise RuntimeError("Chamber template controller reference has changed.")
    version = manifest[CONTROLLER][:12].encode("ascii")
    new_ref = b'src="/static/js/disengagement_engine.js?v=' + version + b'"'
    routes = root / "disengagement_engine.py"
    route_source = routes.read_bytes()
    hook = (
        b"\n\nfrom aneira_chamber_narration import install_chamber_narration_route\n"
        b"install_chamber_narration_route(router)\n"
    )
    if hook in route_source:
        raise RuntimeError("Chamber narration route was already installed.")
    controller.write_bytes(_apply_narration_only(original, update))
    template.write_bytes(html.replace(ref, new_ref, 1))
    routes.write_bytes(route_source + hook)



def install_chamber_narration_route(router):
    # Look up the identical session boundary used by the Chamber modes endpoint.
    from fastapi import HTTPException
    from fastapi.responses import FileResponse
    from starlette.requests import Request

    allowed = {p.name: p for p in (SOURCE / "audio").glob("*.mp3")}

    @router.get("/api/narration/{clip}")
    def narration(clip: str, request: Request):
        import storage

        if storage.identify(request.cookies.get("aneira_session")) is None:
            raise HTTPException(401, "Authentication required")
        if clip not in allowed:
            raise HTTPException(404, "Unknown narration clip")
        return FileResponse(allowed[clip], media_type="audio/mpeg",
                            headers={"Cache-Control": "private, no-store"})
