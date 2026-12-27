"""Owner-directed library and focus presentation; acoustic engine untouched."""
from hashlib import sha256
from pathlib import Path
import re
import base64
import io
import json
import zipfile

MARKER='data-aneira-breathing-library="true"'
HERE=Path(__file__).resolve().parent

def once(source,old,new):
    if source.count(old)!=1:raise RuntimeError("Breathing library anchor changed: "+old[:90])
    return source.replace(old,new,1)

def install_approved_narration(root,js):
    # Kokoro v1.0 af_nicole renders the same 32 sentences; no speech service at runtime.
    """Install the owner-approved female voice only, with the original words and bus."""
    archive=base64.b64decode((HERE/"breathing_approved_voice.b64").read_text())
    original=json.loads((HERE/"breathing_affirmation_audio/manifest.json").read_text())
    with zipfile.ZipFile(io.BytesIO(archive)) as recordings:
        approved=json.loads(recordings.read("manifest.json"))
        if {k:v["text"] for k,v in approved.items()}!={k:v["text"] for k,v in original.items()}:
            raise RuntimeError("Approved narration does not match original affirmation catalog")
        target=root/"static/audio/breathing-affirmations"
        for key,record in approved.items():
            raw=recordings.read(key+".mp3")
            if sha256(raw).hexdigest()!=record["sha256"]:
                raise RuntimeError("Approved narration hash mismatch: "+key)
            (target/(key+".mp3")).write_bytes(raw)
    versions={key:record["sha256"][:16] for key,record in approved.items()}
    js,count=re.subn(r'const ANEIRA_BREATH_RECORDING_VERSIONS=\{[^;]*\};',
        "const ANEIRA_BREATH_RECORDING_VERSIONS="+json.dumps(versions)+";",js,count=1)
    if count!=1:raise RuntimeError("Approved narration cache binding missing")
    return js

def install_motivation_and_visuals(root,js):
    import json
    catalog_path=root/"breathing_hub/service.py"
    service=catalog_path.read_text()
    lines=["I am motivated.","I am strong.","I am capable.","I am resilient.","I am focused.","I am determined.","I am ready to begin.","I am committed to my progress."]
    with zipfile.ZipFile(io.BytesIO(base64.b64decode((HERE/"breathing_motivation_voice.b64").read_text()))) as z:
        manifest=json.loads(z.read("manifest.json"))
        expected={f"motivation-{i+1}":line for i,line in enumerate(lines)}
        if {k:v["text"] for k,v in manifest.items()}!=expected:raise RuntimeError("Motivation recording text mismatch")
        for key,record in manifest.items():
            clip=z.read(key+".mp3")
            if sha256(clip).hexdigest()!=record["sha256"]:raise RuntimeError("Motivation recording hash mismatch")
            (root/"static/audio/breathing-affirmations"/(key+".mp3")).write_bytes(clip)
    additions="\nDECKS['motivation']=('Motivation & Strength',"+repr([(line,line,line) for line in lines])+")\nVISUAL_STYLES.update({'ocean_waves':'Ocean Waves','night_sky':'Night Sky'})\n"
    if service.count("\nDURATIONS=")!=1:raise RuntimeError("Breathing catalog anchor changed")
    catalog_path.write_text(service.replace("\nDURATIONS=",additions+"\nDURATIONS=",1))
    for name,add in (("ANEIRA_BREATH_AFFIRMATIONS",{"motivation":lines}),("ANEIRA_BREATH_RECORDING_VERSIONS",{k:v["sha256"][:16] for k,v in manifest.items()})):
        pattern=r"const "+name+r"=(\{[^;]*\});"
        found=re.search(pattern,js)
        if not found:raise RuntimeError("Breathing catalog binding missing: "+name)
        data=json.loads(found.group(1));data.update(add)
        js=js[:found.start()]+"const "+name+"="+json.dumps(data,ensure_ascii=False)+";"+js[found.end():]
    return js

def install_breathing_focus(root):
    root=Path(root)
    template=root/"breathing_hub/breathing_bubble.html"
    controller=root/"static/js/breathing_bubble_controller.js"
    styles=root/"static/css/breathing_bubble.css"
    html,js=template.read_text(),controller.read_text()
    if MARKER in html:return
    html=once(html,'<html lang="en">','<html lang="en" '+MARKER+' data-aneira-theme="charcoal">')
    html=once(html,'<main class="bb-shell" id="bbShell">','<main class="bb-shell" id="bbShell" data-bb-view="library">')
    # Exact owner-supplied night-water artwork; the viewBox excludes phone UI
    # without modifying its source bytes or the original visual credit.
    night_background=(HERE/"breathing_lotus_night_background.jpg").read_bytes()
    if sha256(night_background).hexdigest()!="6f4ce792e7b8ae88c32049f777dcdb715baa7cb9908a12eaa4b3140779bbf309":
        raise RuntimeError("Golden Lotus background source hash mismatch")
    (root/"static/breathing_lotus_night_background.jpg").write_bytes(night_background)
    lotus_open='<div class="bb-visual bb-visual-lotus is-active" data-visual="golden_lotus" aria-hidden="true">'
    scenic=(HERE/"breathing_lotus_scenery.html").read_text().strip()
    html=once(html,lotus_open,lotus_open+scenic)
    phrase='<div class="bb-affirmation-line" id="bbAffirmationLine">Choose your rhythm. Follow the luminous circle.</div>'
    phase='<div class="bb-phase-pill" id="bbPhasePill" role="status" aria-live="off">Your breathing session is ready</div>'
    html=once(html,phrase,'')
    html=once(html,phase,'')
    html=once(html,'<div class="bb-bubble-ring" aria-hidden="true"></div></div>',(HERE/'breathing_extended_visuals.html').read_text()+'<div class="bb-bubble-ring" aria-hidden="true"></div>'+phase+phrase+'</div>')
    html=once(html,'<button class="bb-btn-secondary bb-spoken-btn" id="bbSpokenBtn" type="button" aria-pressed="false">Include Affirmations</button>','<button id="bbReturnLibrary" type="button" hidden>Back to Library</button>')
    html=once(html,'<section class="bb-dock" id="bbDock" aria-label="Customize your breathing session">','<section class="bb-dock" id="bbDock" aria-label="Customize your breathing session"><h2 class="bb-library-title">Choose Your Breathing Bubble</h2><div class="bb-visual-library" id="bbVisualLibrary" aria-label="Breathing visuals"></div>')
    html=once(html,'<div class="bb-drawer" id="bbDrawer" hidden>','<dialog class="bb-drawer" id="bbDrawer" aria-labelledby="bbDrawerTitle" hidden>')
    html=once(html,'<div class="bb-summary-strip" id="bbSummaryStrip"></div></div>','<div class="bb-summary-strip" id="bbSummaryStrip"></div></dialog>')
    old='<button class="bb-visual-pick" data-drawer="visual" id="bbVisualPick" type="button" aria-expanded="false" aria-controls="bbDrawer">✦ VISUAL <strong id="bbVisualName">Golden Lotus</strong> <span aria-hidden="true">▾</span></button>'
    html=once(html,old,'<button id="bbVisualPick" type="button" hidden aria-expanded="false" aria-controls="bbDrawer"><strong id="bbVisualName">Golden Lotus</strong></button><div class="bb-library-options"><label class="bb-toggle"><input id="bbWrittenBtn" type="checkbox">Written affirmations</label><label class="bb-toggle"><input id="bbSpokenBtn" type="checkbox">Spoken affirmations</label><label class="bb-toggle"><input id="bbSetupSound" type="checkbox" checked>Sound on</label></div><button class="bb-start-session" id="bbStartSession" type="button">Start Breathing</button>')
    start=js.index("const spokenControl=$('bbSpokenBtn');")
    stop=js.index("function enter(silent=false)",start)
    js=js[:start]+(HERE/"breathing_focus_controls.js").read_text()+"\n"+js[stop:]
    js=once(js,"$('bbVisualName').textContent=VISUAL_LABELS[id];","$('bbVisualName').textContent=VISUAL_LABELS[id];updateLibrarySelection();")
    js=once(js,"root.classList.add('is-focus-mode');$('bbBreatheBtn').textContent='Pause';$('bbStopBtn').hidden=false;","root.classList.add('is-focus-mode');setLibraryView('session');$('bbBreatheBtn').textContent='Pause';$('bbStopBtn').hidden=false;")
    js=once(js,"$('bbBreatheBtn').textContent='Begin Breathing';$('bbStopBtn').hidden=true;","$('bbBreatheBtn').textContent='Begin Breathing';$('bbStopBtn').hidden=true;setLibraryView('complete');")
    js=once(js,"$('bbAffirmationLine').textContent='Your session is complete. Return when you choose.';","$('bbAffirmationLine').textContent='Your session is complete. Return when you choose.';$('bbAffirmationLine').classList.remove('is-hidden');")
    js=once(js,"$('bbPillWords').textContent=bbNarrator.isEnabled()?d.name:'Not included';","$('bbPillWords').textContent=(s.prefs.affirmations_enabled||bbNarrator.isEnabled())?d.name:'Not included';")
    old_words=""" const spoken=document.createElement('input');spoken.type='checkbox';spoken.id='bbNarrationToggle';spoken.checked=bbNarrator.isEnabled();
 control(root,'Include Affirmations',spoken);
 spoken.addEventListener('change',()=>setAffirmationVoice(spoken.checked));
"""
    js=once(js,old_words,'')
    js=once(js,"$('bbDrawer').hidden=true;","if($('bbDrawer').open)$('bbDrawer').close();$('bbDrawer').hidden=true;")
    js=once(js,"$('bbDrawer').hidden=false;","$('bbDrawer').hidden=false;if(!$('bbDrawer').open)$('bbDrawer').showModal();")
    js=once(js,"$('bbDrawerClose').addEventListener('click',closeDrawer);","$('bbDrawerClose').addEventListener('click',closeDrawer);$('bbDrawer').addEventListener('cancel',e=>{e.preventDefault();closeDrawer();});")
    js=once(js,"$('bbSoundBtn').textContent=audio.isMuted?'Sound Off':'Sound On';$('bbSoundBtn').setAttribute('aria-pressed',String(!audio.isMuted));});document.querySelectorAll","syncSoundChoice();});document.querySelectorAll")
    js=once(js,"resize();label();summary();setVisual(s.prefs.visual_style_id);setLotus(.15);requestAnimationFrame(tick);","resize();label();summary();buildVisualLibrary();setVisual(s.prefs.visual_style_id);setLotus(.15);syncSoundChoice();requestAnimationFrame(tick);")
    js=install_approved_narration(root,js)
    # Turn off only the requested phase pads. Original synthesis, ambient and narration buses are untouched.
    js=once(js,"phaseCuesEnabled:s.prefs.phase_cues_enabled,","phaseCuesEnabled:false,")
    # The short fixed-pitch homepage ding is independent of the disabled swept pads.
    cue_js=(HERE/"breathing_transition_cue.js").read_text()
    entrance="function enter(silent=false){const p=s.phases[s.index];if(!silent){words(p.key);audio.triggerPhaseCue(p.key,p.ms/1000);}}"
    js=once(js,entrance,cue_js+"\n"+entrance.replace("audio.triggerPhaseCue(p.key,p.ms/1000);","audio.triggerPhaseCue(p.key,p.ms/1000);playTransitionCue(p.key);"))
    js=once(js,"starlight_veil:'Moonlight'};","starlight_veil:'Moonlight',ocean_waves:'Ocean Waves',night_sky:'Night Sky'};")
    js=once(js,"$('bbPillSound').textContent=sound.name;","$('bbPillSound').textContent=AMBIENT_IDS.has(s.prefs.soundscape_id)?sound.name:'No ambient sound';")
    start=js.index("function drawSounds(){");end=js.index("function drawPace(){",start)
    js=js[:start]+(HERE/"breathing_sound_preview.js").read_text()+"\n"+js[end:]
    js=once(js,"function closeDrawer(){s.drawer=null;","function closeDrawer(){stopSoundPreview();s.drawer=null;")
    js=once(js,"window.addEventListener('pagehide',()=>{","window.addEventListener('pagehide',()=>{stopSoundPreview();")
    if js.count("labelText+': '+s.prefs[key]")!=2:raise RuntimeError("Breathing slider label anchor changed")
    js=js.replace("labelText+': '+s.prefs[key]","labelText+': '+Number(s.prefs[key].toFixed(2))")
    old_save="function save(){clearTimeout(s.saveTimer);s.saveTimer=setTimeout(async()=>{try{const result=await api('/api/breathing/preferences','POST',s.prefs);s.prefs=result.preferences;}catch(e){notice(e.message);}},400);}"
    new_save="""let preferenceRevision=0,preferenceQueue=Promise.resolve();
function save(){
 const revision=++preferenceRevision,snapshot={...s.prefs};
 clearTimeout(s.saveTimer);
 s.saveTimer=setTimeout(()=>{
  preferenceQueue=preferenceQueue.catch(()=>{}).then(async()=>{
   try{const result=await api('/api/breathing/preferences','POST',snapshot);
    if(revision===preferenceRevision)s.prefs=result.preferences;
   }catch(e){if(revision===preferenceRevision)notice(e.message);}
  });
 },400);
}"""
    js=once(js,old_save,new_save)
    js=install_motivation_and_visuals(root,js)
    css=(HERE/"breathing_focus.css").read_text()
    token=sha256((js+css).encode()).hexdigest()[:12]
    html=re.sub(r'/static/css/breathing_bubble.css\?v=[a-f0-9]+','/static/css/breathing_bubble.css?v='+token,html,count=1)
    html=re.sub(r'/static/js/breathing_bubble_controller.js\?v=[a-f0-9]+','/static/js/breathing_bubble_controller.js?v='+token,html,count=1)
    template.write_text(html);controller.write_text(js);styles.write_text(css)
