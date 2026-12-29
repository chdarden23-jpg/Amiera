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
    additions="\nSOUNDSCAPES[:]=[sound for sound in SOUNDSCAPES if sound['id']!='cues_only']\n"
    additions+="\nSOUNDSCAPES.extend("+repr([dict(id=i,name=n,subtitle=d) for i,n,d in [
        ('moonlit_frame_drum','Moonlit Frame Drum','Rounded frame-drum rhythms with delicate rim strikes.'),
        ('forest_wood','Forest Wood & Evening Air','Gentle wooden taps and a soft atmospheric texture.'),
        ('hearth_drum','Hearth & Earth','Warm, deep hand-drum pulse with subtle fingertip and rim accents.'),
    ]])+")\n"
    additions+="\nDECKS['motivation']=('Motivation & Strength',"+repr([(line,line,line) for line in lines])+")\nVISUAL_STYLES.clear(); VISUAL_STYLES.update({'golden_lotus':'Golden Lotus','rose_quartz_heart':'Kintsugi Heart','winged_heart':'Winged Heart','aneira_herself':'ANEIRA Herself','purple_gold_shimmer':'Purple & Gold Shimmer'})\n"
    additions+="RHYTHM_GOALS={'extended_exhale':'Longer exhales — Settle gently','physiological_sigh':'Double inhale — Fast stress reset','coherent_5':'Even 5–5 — Find steady rhythm','resonance_55':'5.5 BPM — Nervous system balance','box_breathing':'Four equal phases — Focus and ground','downregulate_478':'4–7–8 — Sleep wind-down','custom':'Your counts — Comfortable personal pace'}\n"
    if service.count("\nDURATIONS=")!=1:raise RuntimeError("Breathing catalog anchor changed")
    service=service.replace("\nDURATIONS=",additions+"\nDURATIONS=",1)
    service=once(service,"DURATIONS=(60,120,180,300,600)","DURATIONS=(60,120,180,300,600,900,1200)")
    service=once(service,"duration_seconds=180,soundscape_id=","duration_seconds=300,soundscape_id=")
    service=once(service,"duration_seconds INTEGER NOT NULL DEFAULT 180,","duration_seconds INTEGER NOT NULL DEFAULT 300,")
    service=once(service,"protocols.append(dict(id=pid,name=name,subtitle=subtitle,badge=badge,description=description,","protocols.append(dict(id=pid,name=name,subtitle=subtitle,badge=badge,goal=RHYTHM_GOALS.get(pid,'Comfortable paced breathing'),description=description,")
    service=once(service," def voice_available(self):\n  return all((self.asset_dir/n).is_file() for n in ('inhale.m4a','exhale.m4a'))\n","")
    service=once(service,",voice_cues_enabled=False","")
    service=once(service,",'voice_cues_enabled'","")
    service=once(service,"  p['voice_cues_enabled']=bool(p['voice_cues_enabled'] and self.voice_available())\n","")
    service=once(service,"  current['voice_cues_enabled']=current['voice_cues_enabled'] and self.voice_available()\n","")
    service=once(service,",voice_assets_available=self.voice_available(),voice_asset_base_url='/static/audio/breath_cues/'","")
    service=once(service,"return dict(protocols=protocols,visual_styles=", "return dict(personal_affirmation_scope=__import__('hashlib').sha256(('aneira-personal-affirmations:'+str(uid)).encode()).hexdigest()[:24],protocols=protocols,visual_styles=")
    catalog_path.write_text(service)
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
    import shutil
    shutil.copyfile(HERE/"breathing_audio_engine.js",root/"static/js/breathing_audio_engine.js")
    html=once(html,'<html lang="en">','<html lang="en" '+MARKER+' data-aneira-theme="charcoal">')
    html=once(html,'<main class="bb-shell" id="bbShell">','<main class="bb-shell" id="bbShell" data-bb-view="library">')
    # Owner-authorized original generated turquoise pool; replaces the prior
    # tagged source entirely. The existing Night Water Pool choice remains.
    night_background=(HERE/"breathing_lotus_night_background.jpg").read_bytes()
    if sha256(night_background).hexdigest()!="3caef440a7aa3b9fcaa745bd72846067a38810a04b83d8e799fb70393c1c3b85":
        raise RuntimeError("Golden Lotus background source hash mismatch")
    (root/"static/breathing_lotus_night_background.jpg").write_bytes(night_background)
    # Authorized source artwork assets are stored as a single exact-byte archive.
    expected_visuals = {'breathing_blossom_canal.jpg': '3c849b6d411c2235193c24b37c13fe4862698278290e726649b386689113aa90', 'breathing_cave_waterfall.jpg': '86ae56e0a8f749fbb1535c42d8b57270725d666da4326dd35c98c933bab70ab4', 'breathing_firefly_forest.jpg': '1d711da7bf4b8da2214ee305861961bc6aa3a2fd4209809c048dc3f33a3e9670', 'breathing_firefly_forest_waterfalls.jpg': '6e10eaf68693a48c8eac99028be03b9a7118e73d71a5becdc54c8f4a6d456832', 'breathing_forest_stream.jpg': 'edd9c9333940ea4fb9bfece711868ca6d361f1ecac2b914e9e5e9ac8d3b5c512', 'breathing_solar_sanctuary.jpg': '4ef27f02e0a1c8048d403074c46a20b2d9cdfc7e55fc8ece4b25d232e760e578', 'breathing_starry_cherry.jpg': 'e83f146ed11970bcd87c12e1051f346e6856b1c3fa078c3c60c5c8f76cd6cbe7', 'breathing_sunlit_waterfall.jpg': 'b7099d67732ce210f9dccf4506acb8c87f11bc1a0845d5a1acac4cb184feb4a4'}
    with zipfile.ZipFile(HERE/"breathing_background_artwork.zip") as artwork:
        if set(artwork.namelist())!=set(expected_visuals)|{"manifest.json"}:
            raise RuntimeError("Breathing artwork asset set mismatch")
        if json.loads(artwork.read("manifest.json"))!=expected_visuals:
            raise RuntimeError("Breathing artwork manifest mismatch")
        for name,expected_hash in expected_visuals.items():
            raw=artwork.read(name)
            if sha256(raw).hexdigest()!=expected_hash:
                raise RuntimeError("Breathing artwork hash mismatch: "+name)
            (root/"static"/name).write_bytes(raw)
    # Original transparent PNGs; figure exterior alpha only. Preserve all artwork RGB and source PNG bytes.
    locked_masters = {'ANEIRA_true_circle_breathing_bubble.png': '7197330b3a758e2ac72f1f1dab57f822c131b5e673d02449f4c6b01947ae1701', 'rose-quartz-breathing-bubble.png': 'e8bb1605cd3c20f0dc8d9cf5a5d5732dc4ce55d7ef8790ebc7121dfc4db80092', 'winged-heart-breathing-bubble.png': 'c767bd743adab5e0aabcf4986d969b47fef85e8662e52f9a636fedc344d192c6', 'ANEIRA-meditating-figure.png': 'b8cd4c498dd462bcebfb6510a1332d2ad1aea4d4aeb9a337780c1d7573e03907'}
    with zipfile.ZipFile(HERE/"breathing_locked_masters.zip") as artwork:
        if set(artwork.namelist())!=set(locked_masters)|{"manifest.json"} or json.loads(artwork.read("manifest.json"))!=locked_masters:
            raise RuntimeError("Locked breathing master asset manifest mismatch")
        for name,digest in locked_masters.items():
            raw=artwork.read(name)
            if sha256(raw).hexdigest()!=digest:
                raise RuntimeError("Locked breathing master bytes changed: "+name)
            (root/"static"/name).write_bytes(raw)
    # Retired placeholders contain no artwork and are not active choices.
    for removed in ('celestial_orb','aura_halo','starlight_veil'):
        html,count=re.subn(r'<div class="bb-visual [^"]*" data-visual="'+removed+r'"[^>]*></div>','',html,count=1)
        if count!=1:raise RuntimeError("Retired visual slot missing: "+removed)
    lotus_open='<div class="bb-visual bb-visual-lotus is-active" data-visual="golden_lotus" aria-hidden="true">'
    scenic=(HERE/"breathing_lotus_scenery.html").read_text().strip()
    html=once(html,lotus_open,lotus_open+scenic+'<img class="bb-locked-master" src="/static/ANEIRA_true_circle_breathing_bubble.png?v=7197330b3a75" alt="" draggable="false">')
    html=once(html,lotus_open,'<div class="bb-chosen-backdrop" id="bbChosenBackdrop" hidden aria-hidden="true"></div>'+lotus_open)
    phrase='<div class="bb-affirmation-line" id="bbAffirmationLine">Choose your rhythm. Follow the luminous circle.</div>'
    phase='<div class="bb-phase-pill" id="bbPhasePill" role="status" aria-live="off">Your breathing session is ready</div>'
    html=once(html,phrase,'')
    html=once(html,phase,'')
    html=once(html,'<!-- BB_VISUAL_SLOTS --></div>',(HERE/'breathing_visual_slots.html').read_text()+phase+phrase+'</div>')
    html=once(html,'<button class="bb-btn-secondary bb-spoken-btn" id="bbSpokenBtn" type="button" aria-pressed="false">Include Affirmations</button>','<button id="bbReturnLibrary" type="button" hidden>Back to Library</button>')
    html=once(html,'<section class="bb-dock" id="bbDock" aria-label="Customize your breathing session">','<section class="bb-dock" id="bbDock" aria-label="Customize your breathing session"><h2 class="bb-library-title">Choose Your Breathing Bubble</h2>')
    html=once(html,'<div class="bb-pill-bar">','<div class="bb-pill-bar">'
        '<button class="bb-dock-pill" type="button" data-drawer="visual" aria-expanded="false" aria-controls="bbDrawer"><span class="bb-dock-pill__kicker">Breathing Ball</span><span class="bb-dock-pill__value" id="bbVisualName">Golden Lotus</span><span class="bb-dock-pill__change" aria-hidden="true">Change ▾</span></button>'
        '<button class="bb-dock-pill" type="button" data-drawer="background" aria-expanded="false" aria-controls="bbDrawer"><span class="bb-dock-pill__kicker">Background</span><span class="bb-dock-pill__value" id="bbPillBackground">Original Atmosphere</span><span class="bb-dock-pill__change" aria-hidden="true">Change ▾</span></button>')
    html=once(html,'<div class="bb-drawer" id="bbDrawer" hidden>','<dialog class="bb-drawer" id="bbDrawer" aria-labelledby="bbDrawerTitle" hidden>')
    html=once(html,'<div class="bb-summary-strip" id="bbSummaryStrip"></div></div>','<div class="bb-summary-strip" id="bbSummaryStrip"></div></dialog>')
    old='<button class="bb-visual-pick" data-drawer="visual" id="bbVisualPick" type="button" aria-expanded="false" aria-controls="bbDrawer">✦ VISUAL <strong id="bbVisualName">Golden Lotus</strong> <span aria-hidden="true">▾</span></button>'
    html=once(html,old,'<button id="bbVisualPick" type="button" hidden aria-expanded="false" aria-controls="bbDrawer"></button><div class="bb-library-options"><label class="bb-toggle"><input id="bbWrittenBtn" type="checkbox">Written affirmations</label><label class="bb-toggle"><input id="bbSpokenBtn" type="checkbox">Spoken affirmations</label><label class="bb-toggle"><input id="bbSetupSound" type="checkbox" checked>Sound on</label></div><button class="bb-start-session" id="bbStartSession" type="button">Start Breathing</button>')
    start=js.index("const spokenControl=$('bbSpokenBtn');")
    stop=js.index("function enter(silent=false)",start)
    js=js[:start]+(HERE/"breathing_backgrounds.js").read_text()+"\n"+(HERE/"breathing_personal_affirmations.js").read_text()+"\n"+(HERE/"breathing_focus_controls.js").read_text()+"\n"+js[stop:]
    # The visual and background choices use the existing dialog body, not a clipped inline gallery.
    start=js.index("function drawVisual(){")
    end=js.index("const ANEIRA_BREATH_AFFIRMATIONS",start)
    js=js[:start]+js[end:]
    js=once(js,"if(tab==='visual')drawVisual();","if(tab==='visual')drawVisual();if(tab==='background')drawBackground();")
    js=once(js,"label();drawProtocols();save();if(s.status==='running'||s.status==='paused')s.phasePending=true;","label();save();if(s.status==='running'||s.status==='paused')s.phasePending=true;closeDrawer();")
    js=once(js,"$('bbVisualName').textContent=VISUAL_LABELS[id];","$('bbVisualName').textContent=VISUAL_LABELS[id];updateLibrarySelection();")
    js=once(js,"root.classList.add('is-focus-mode');$('bbBreatheBtn').textContent='Pause';$('bbStopBtn').hidden=false;","root.classList.add('is-focus-mode');setLibraryView('session');$('bbBreatheBtn').textContent='Pause';$('bbStopBtn').hidden=false;")
    js=once(js,"$('bbBreatheBtn').textContent='Begin Breathing';$('bbStopBtn').hidden=true;","$('bbBreatheBtn').textContent='Begin Breathing';$('bbStopBtn').hidden=true;setLibraryView('complete');")
    js=once(js,"$('bbAffirmationLine').textContent='Your session is complete. Return when you choose.';","$('bbAffirmationLine').textContent='Your session is complete. Return when you choose.';$('bbAffirmationLine').classList.remove('is-hidden');")
    js=once(js,"$('bbPillWords').textContent=bbNarrator.isEnabled()?d.name:'Not included';","$('bbPillWords').textContent=personalSelected?'My Affirmations (Written)':(s.prefs.affirmations_enabled||bbNarrator.isEnabled())?d.name:'Not included';")
    old_words=""" const spoken=document.createElement('input');spoken.type='checkbox';spoken.id='bbNarrationToggle';spoken.checked=bbNarrator.isEnabled();
 control(root,'Include Affirmations',spoken);
 spoken.addEventListener('change',()=>setAffirmationVoice(spoken.checked));
"""
    js=once(js,old_words,'')
    js=once(js,"d.id===s.prefs.affirmation_deck_id,'',()=>{if(s.prefs.affirmation_deck_id!==d.id){","!personalSelected&&d.id===s.prefs.affirmation_deck_id,'',()=>{if(personalSelected)setPersonalMode(false);if(s.prefs.affirmation_deck_id!==d.id){")
    js=once(js,"label();drawWords();save();});}","label();save();closeDrawer();});drawPersonalEditor(root);}")
    js=once(js,"$('bbDrawer').hidden=true;","if($('bbDrawer').open)$('bbDrawer').close();$('bbDrawer').hidden=true;")
    js=once(js,"$('bbDrawer').hidden=false;","$('bbDrawer').hidden=false;if(!$('bbDrawer').open)$('bbDrawer').showModal();")
    js=once(js,"$('bbDrawerClose').addEventListener('click',closeDrawer);","$('bbDrawerClose').addEventListener('click',closeDrawer);$('bbDrawer').addEventListener('cancel',e=>{e.preventDefault();closeDrawer();});")
    js=once(js,"$('bbSoundBtn').textContent=audio.isMuted?'Sound Off':'Sound On';$('bbSoundBtn').setAttribute('aria-pressed',String(!audio.isMuted));});document.querySelectorAll","syncSoundChoice();});document.querySelectorAll")
    js=once(js,"resize();label();summary();setVisual(s.prefs.visual_style_id);setLotus(.15);requestAnimationFrame(tick);","resize();label();summary();buildVisualLibrary();setVisual(s.prefs.visual_style_id);setLotus(.15);syncSoundChoice();requestAnimationFrame(tick);")
    js=install_approved_narration(root,js)
    js=once(js,"if(ok&&bbNarrator.isEnabled()&&!audio.isMuted){",
        "if(ok&&!personalSelected&&bbNarrator.isEnabled()&&!audio.isMuted){")
    # The short fixed-pitch homepage ding is independent of the phase cues.
    cue_js=(HERE/"breathing_transition_cue.js").read_text()
    entrance="function enter(silent=false){const p=s.phases[s.index];if(!silent){words(p.key);audio.triggerPhaseCue(p.key,p.ms/1000);}}"
    js=once(js,entrance,cue_js+"\n"+entrance.replace("audio.triggerPhaseCue(p.key,p.ms/1000);","audio.triggerPhaseCue(p.key,p.ms/1000);playTransitionCue(p.key);"))
    js=once(js,"const VISUAL_LABELS={golden_lotus:'Golden Lotus',celestial_orb:'Radiant Celestial Orb',aura_halo:'Luminous Aura Halo',starlight_veil:'Moonlight'};","const VISUAL_LABELS={golden_lotus:'Golden Lotus',rose_quartz_heart:'Kintsugi Heart',winged_heart:'Winged Heart',aneira_herself:'ANEIRA Herself',purple_gold_shimmer:'Purple & Gold Shimmer'};")
    js=once(js,"$('bbPillSound').textContent=sound.name;","$('bbPillSound').textContent=AMBIENT_IDS.has(s.prefs.soundscape_id)?sound.name:'No ambient sound';")
    start=js.index("function drawSounds(){");end=js.index("function drawPace(){",start)
    js=js[:start]+(HERE/"breathing_recorded_ambience.js").read_text()+"\n"+(HERE/"breathing_sound_preview.js").read_text()+"\n"+js[end:]
    # Clear visible affordance on the four existing settings buttons, not extra controls.
    for value_id in ("bbPillProtocol","bbPillSound","bbPillTime","bbPillWords"):
        pattern=r'(<span class="bb-dock-pill__value" id="'+value_id+r'">[^<]+</span>)(</button>)'
        html,count=re.subn(pattern,r'\1<span class="bb-dock-pill__change" aria-hidden="true">Change ▾</span>\2',html,count=1)
        if count!=1:raise RuntimeError("Breathing option affordance anchor changed: "+value_id)
    html=html.replace('class="bb-dock-pill" data-drawer=', 'class="bb-dock-pill" type="button" aria-controls="bbDrawer" data-drawer=')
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
    # Exact independently approved selection screen; never alter session artwork.
    selector_art=(HERE/"breathing_selection_frame.png").read_bytes()
    if sha256(selector_art).hexdigest()!="f7be0f9bbde49ffd33f27d265e626c4b63733ecc6f3bb22b7d1afc1a1b20bd3a":
        raise RuntimeError("Breathing selector owner artwork hash mismatch")
    (root/"static/breathing_selection_frame.png").write_bytes(selector_art)
    selector_js=(HERE/"breathing_selector_master.js").read_text()
    selector_init="resize();label();summary();buildVisualLibrary();setVisual(s.prefs.visual_style_id);setLotus(.15);syncSoundChoice();requestAnimationFrame(tick);"
    js=once(js,selector_init,selector_js+"\n"+selector_init+"installBreathingSelectorMaster();")
    light_js=(HERE/"breathing_light_engine.js").read_text()
    js=once(js,"function resize(){}\nfunction glitter(dt){}",light_js+"\nfunction resize(){resizeLight();}\nfunction glitter(dt){}")
    js=once(js,"  stage.style.setProperty('--breath-light',(.72+s.expand*.28).toFixed(4));\n stage.style.setProperty('--breath-scale',(.86+s.expand*.19).toFixed(4));\n stage.style.setProperty('--breath-glow',(.42+s.expand*.58).toFixed(3));","  paintBreathingLight(s.expand);")
    js=once(js,"$('bbVisualName').textContent=VISUAL_LABELS[id];updateLibrarySelection();","$('bbVisualName').textContent=VISUAL_LABELS[id];updateLibrarySelection();resizeLight();")
    css=(HERE/"breathing_focus.css").read_text()
    token=sha256((js+css).encode()).hexdigest()[:12]
    html=re.sub(r'/static/css/breathing_bubble.css\?v=[a-f0-9]+','/static/css/breathing_bubble.css?v='+token,html,count=1)
    html=re.sub(r'/static/js/breathing_bubble_controller.js\?v=[a-f0-9]+','/static/js/breathing_bubble_controller.js?v='+token,html,count=1)
    template.write_text(html);controller.write_text(js);styles.write_text(css)

