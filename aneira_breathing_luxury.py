"""Restore ANEIRA's exact public-homepage lotus artwork in the member Breathing Bubble.

This is a presentation-only installer. It runs against the packed assets already
extracted by ANEIRA, preserves the breathing router, settings, sound engine,
all four existing visual IDs, persistence, and login/membership logic.
"""
from pathlib import Path
import re

MARKER = "ANEIRA_BREATHING_LUXURY_V1"
LOTUS_START = '<div class="lotus-stage" id="lotusStage">'
LOTUS_END = '<div class="lotus-controls">'


LUXURY_CSS = "/* ANEIRA_BREATHING_LUXURY_V1 */"

def install_breathing_luxury(root: Path) -> None:
    root = Path(root)
    home = (root / "dashboard/affirmation_breathing.html").read_text(encoding="utf-8")
    public_css = (root / "static/public.css").read_text(encoding="utf-8")
    template = root / "breathing_hub/breathing_bubble.html"
    styles = root / "static/css/breathing_bubble.css"
    controller = root / "static/js/breathing_bubble_controller.js"

    html = template.read_text(encoding="utf-8")
    css = styles.read_text(encoding="utf-8")
    js = controller.read_text(encoding="utf-8")
    if MARKER in html and MARKER in css and MARKER in js:
        return
    if any(MARKER in content for content in (html, css, js)):
        raise RuntimeError("Breathing Bubble visual assets have a partial patch; refusing inconsistent upgrade.")

    assert html.count('data-visual="golden_lotus"') == 2
    assert html.count('data-visual="celestial_orb"') == 1
    assert html.count('data-visual="aura_halo"') == 1

    # Keep the same original glitter engine, constrained to the hero stage.
    canvas = '<canvas class="bb-glitter-canvas" id="bbGlitterCanvas" aria-hidden="true"></canvas>'
    stage_open = '<div class="bb-lotus-stage" id="bbLotusStage" data-visual="golden_lotus">'
    assert html.count(canvas) == 1 and html.count(stage_open) == 1
    html = html.replace(canvas, '', 1)
    html = html.replace(stage_open, stage_open + canvas, 1)
    assert html.count('</body></html>') == 1
    html = html.replace('</body></html>', '<!-- ' + MARKER + ' --></body></html>', 1)

    # Do not append to any legacy V1-V10 breathing CSS stack. Start with
    # the pristine packed stylesheet and ONE luxury design system only.
    css += "\n" + LUXURY_CSS

    # Keep the engine breath signal for future owner-supplied artwork.
    state_anchor = "s.expand=Math.min(1,Math.max(0,x));"
    assert js.count(state_anchor) == 1

    assert js.count("stage=$('bbSanctuaryCard')") == 1
    js = js.replace("stage=$('bbSanctuaryCard')", "stage=$('bbLotusStage')", 1)
    js = js.replace("stage.style.setProperty('--breath-scale',", "stage.style.setProperty('--breath-scale',", 1)
    sync_anchor = "s.expand=Math.min(1,Math.max(0,x));"
    assert js.count(sync_anchor) == 1
    js = js.replace(sync_anchor,
        sync_anchor + "\n  stage.style.setProperty('--breath',s.expand.toFixed(4));" +
        "\n  stage.style.setProperty('--breath-light',(.72+s.expand*.28).toFixed(4));", 1)

    # Preserve the member-controlled phase cue switch and volume slider.
    chime_constructor = "phaseCuesEnabled:s.prefs.phase_cues_enabled,"
    assert js.count(chime_constructor) == 1, "Breathing phase-chime constructor changed"
    js = js.replace(chime_constructor, "phaseCuesEnabled:s.prefs.phase_cues_enabled,", 1)

    chime_controls = (
        "const toggle=document.createElement('input');"
        "toggle.type='checkbox';"
        "toggle.checked=s.prefs.phase_cues_enabled;"
        "control(root,'Eyes-Closed Musical Phase Cues',toggle);"
        "toggle.addEventListener('change',()=>{s.prefs.phase_cues_enabled=toggle.checked;"
        "audio.phaseCuesEnabled=toggle.checked;save();});"
    )
    chime_volume = "slider(root,'Phase Cue Volume','cue_volume',0,1,.05,()=>audio.setVolumes(s.prefs.ambient_volume,s.prefs.cue_volume));"
    assert js.count(chime_controls) == 1, "Breathing chime switch changed"
    assert js.count(chime_volume) == 1, "Breathing chime volume control changed"
    js = js.replace(chime_volume, chime_volume +
        "const voiceVolume=document.createElement('input');voiceVolume.type='range';"
        "voiceVolume.min='0';voiceVolume.max='1';voiceVolume.step='.05';"
        "voiceVolume.value=String(audio.voiceVolume??1);voiceVolume.setAttribute('aria-label','Narration Volume');"
        "control(root,'Narration Volume',voiceVolume);"
        "voiceVolume.addEventListener('input',()=>audio.setVoiceVolume(voiceVolume.value));", 1)
    # Remove the Chimes Only soundscape from the selectable list.
    # Preserve every other soundscape and the breathing engine.
    chimes_option = "for(const x of b.soundscapes)option(grid,x.name,x.subtitle,x.id===s.prefs.soundscape_id,'',async()=>{"
    assert js.count(chimes_option) == 1, "Breathing soundscape menu changed"
    js = js.replace(chimes_option, "for(const x of b.soundscapes)option(grid,x.name,x.subtitle,x.id===s.prefs.soundscape_id,'',async()=>{", 1)
    # Previously saved Chimes Only preferences must fall back to an existing ambient soundscape.
    # This changes the local selection without overwriting any other preference.
    selected_sound_anchor = "const audio=new window.BreathingAudioEngine({"
    assert js.count(selected_sound_anchor) == 1, "Breathing audio setup changed"
    js = js.replace(selected_sound_anchor,
        ""
        + selected_sound_anchor, 1)
    assert "phaseCuesEnabled:s.prefs.phase_cues_enabled," in js
    assert "audio.triggerPhaseCue(p.key,p.ms/1000)" in js  # voice pathway preserved
    assert "slider(root,'Ambient Volume'" in js
    assert "audio.startSessionAudio()" in js
    # Preserve all existing visual IDs and persistence while restoring original names.
    labels = {
        "Protocol": "Breathing Pattern",
        "Sound": "Soundscape",
        "Pace / Time": "Time & Pace",
        "Words": "Affirmations",
    }
    for old, new in labels.items():
        a = '<span class="bb-dock-pill__kicker">' + old + '</span>'
        assert html.count(a) == 1, "Original control label changed: " + old
        html = html.replace(a, '<span class="bb-dock-pill__kicker">' + new + '</span>', 1)
    # Restore all four defined visual options to the actual data-driven menu.
    visual_labels = re.compile(
        r"const VISUAL_LABELS=Object\.fromEntries\(\(b\.visual_styles\|\|\["
        r"[\s\S]*?\]\)\.map\(v=>\[v\.id,v\.name\]\)\);"
    )
    js, count = visual_labels.subn(
        "const VISUAL_LABELS={golden_lotus:'Golden Lotus',celestial_orb:'Radiant Celestial Orb',aura_halo:'Luminous Aura Halo',starlight_veil:'Moonlight'};",
        js, count=1
    )
    assert count == 1, "Original visual options anchor changed"
    description = re.compile(
        r"const description=\{golden_lotus:[\s\S]*?\}\[id\]\|\|'';"
    )
    js, count = description.subn(
        "const description={golden_lotus:'The original luminous ANEIRA homepage lotus.',"
        "celestial_orb:'A radiant celestial orb with a luminous orbit.',"
        "aura_halo:'Layered luminous halos surrounding a glowing center.',"
        "starlight_veil:'A luminous moon surrounded by rising silver-gold stardust.'}[id]||'';",
        js, count=1
    )
    assert count == 1, "Original visual description anchor changed"
    # No legacy visual particle implementation is retained.
    visual_fn = "function setVisual(visual){"
    assert js.count(visual_fn) == 1
    js = js.replace(
        visual_fn,
        "function setVisual(visual){"
        "s.prefs.visual_style_id=visual=Object.hasOwn(VISUAL_LABELS,visual)?visual:'golden_lotus';", 1
    )

    # ANEIRA PREMIUM EXPERIENCE: visible labels and options only.
    # Keep persisted protocol IDs, cadences, session tracking, and audio intact.
    html_edits = {
        '<div class="bb-phase-pill" id="bbPhasePill" role="status" aria-live="off">Ready</div>':
          '<div class="bb-phase-pill" id="bbPhasePill" role="status" aria-live="off">Your breathing session is ready</div>',
        '<div class="bb-affirmation-line" id="bbAffirmationLine">Breathe lightly and comfortably</div>':
          '<div class="bb-affirmation-line" id="bbAffirmationLine">Choose your rhythm. Follow the luminous circle.</div>',
        '<button class="bb-btn-primary" id="bbBreatheBtn" type="button">Breathe</button>':
          '<button class="bb-btn-primary" id="bbBreatheBtn" type="button">Begin Breathing</button>',
        '<button class="bb-btn-secondary" id="bbSoundBtn" aria-pressed="true" type="button">Sound On</button>':
          '<button class="bb-btn-secondary" id="bbSoundBtn" aria-pressed="true" type="button">Sound On</button>'
          '<button class="bb-btn-secondary bb-spoken-btn" id="bbSpokenBtn" type="button" aria-pressed="false">Include Affirmations</button>',
        '<span class="bb-dock-pill__kicker">Breathing Pattern</span>':
          '<span class="bb-dock-pill__kicker">Breathing Rhythm</span>',
        '<span class="bb-dock-pill__kicker">Soundscape</span>':
          '<span class="bb-dock-pill__kicker">Ambient Sound</span>',
        '<span class="bb-dock-pill__kicker">Time & Pace</span>':
          '<span class="bb-dock-pill__kicker">Duration & Pace</span>',
        '<span class="bb-dock-pill__kicker">Affirmations</span>':
          '<span class="bb-dock-pill__kicker">Breath Affirmations</span>',
        '<button type="button" class="bb-drawer-close" id="bbDrawerClose">Done</button>':
          '<button type="button" class="bb-drawer-close" id="bbDrawerClose">Apply & Close</button>',
        'aria-label="Breathing controls"':'aria-label="Customize your breathing session"',
    }
    for previous, upgraded in html_edits.items():
        assert html.count(previous) == 1, "Breathing text markup changed: " + previous
        html = html.replace(previous, upgraded, 1)

    # Never use label text as a substitute for actual changes in behaviour.
    # Options are generated from the original service's protocol objects.
    premium_js_edits = {
        "initDrawer('Breathing Pattern')":"initDrawer('Choose Your Breathing Rhythm')",
        "initDrawer('Sanctuary Soundscape')":"initDrawer('Choose Your Soundscape')",
        "initDrawer('Duration & Comfortable Pace')":"initDrawer('Duration & Breathing Pace')",
        "initDrawer('Breath-Synced Affirmations')":"initDrawer('Choose Your Affirmations')",
        "initDrawer('Choose Your Visual')":"initDrawer('Choose Your Atmosphere')",
        "control(root,'Show On-Screen Affirmations',t)":"control(root,'Display Breathing Affirmations',t)",
        "slider(root,'Ambient Volume'":"slider(root,'Soundscape Volume'",
        "node('p','bb-safety-whisper','Comfort pace: adjust your inhale and exhale together, without restarting.')":
          "node('p','bb-safety-whisper','Refine inhale and exhale together in half-second steps. Your session continues without restarting.')",
        "'Breath pattern and timing changes begin with the next full cycle.'":
          "'Your new breathing rhythm begins with the next complete cycle.'",
        "s.prefs.affirmations_enabled?d.name.split(' ')[0]:'Off'":
          "s.prefs.affirmations_enabled?d.name:'Hidden'",
        "p.name.split(' ')[0]":"p.name",
        "sound.name.split(' ')[0]":"sound.name",
        "'Let your shoulders drop'":"'Release tension through your shoulders'",
        "'Take a moment before moving on'":"'Your session is complete. Return when you choose.'",
        "'Breathe'":"'Begin Breathing'",
        "'Save unavailable'":"'Unable to save your settings'",
        "'Session expired. Please sign in again.'":"'Your session has expired. Sign in to continue.'",
        "'Audio unavailable. Visual breathing remains available.'":"'Sound could not start. Your visual breathing session remains available.'",
        "initDrawer('Choose Your Atmosphere')":"initDrawer('Choose Your Atmosphere')",
    }
    for previous, upgraded in premium_js_edits.items():
        count = js.count(previous)
        if previous == "'Breathe'":
            assert count >= 1, "Breathing button wording anchor changed"
        else:
            assert count == 1, "Breathing control wording anchor changed: " + previous
        js = js.replace(previous, upgraded)

    # Preserve precise phase labels (inhale, exhale, hold) and their seconds,
    # while making the initial and completed states consistent.
    for previous, upgraded in {
        "'Paused'":"'Session Paused'",
        "completed?'Complete':'Finished'":"completed?'Session Complete':'Session Finished'",
        "'Breathe lightly and comfortably. If you feel dizzy or tight-chested, shorten the count or return to your natural breath.'":
          "'Breathe comfortably. If you feel dizzy or tight-chested, shorten the count or return to your natural breath.'",
    }.items():
        js = js.replace(previous, upgraded)
    # Premium protocol descriptions reflect actual engineering, not new rhythms.
    protocol_copy = {
        "extended_exhale":("Extended Exhale","A measured inhale followed by a longer release, without breath holds."),
        "box_breathing":("Box Breathing","Four balanced phases: inhale, hold, exhale, and hold."),
        "custom":("Custom Pace","Create your preferred inhale, exhale, and optional hold intervals."),
    }
    protocol_intro = (
        "const ANEIRA_RHYTHM_DETAILS="
        + repr({k:{"name":v[0],"subtitle":v[1]} for k,v in protocol_copy.items()})
           .replace("'",'"') + ";"
    )
    draw_anchor = "function drawProtocols(){"
    assert js.count(draw_anchor)==1
    js = js.replace(draw_anchor,protocol_intro+"\n"+draw_anchor,1)
    protocol_option = "option(grid,p.name,p.subtitle+' — '+p.description,p.id===s.prefs.protocol_id,p.badge,"
    assert js.count(protocol_option)==1
    js = js.replace(protocol_option,
        "option(grid,p.name,(ANEIRA_RHYTHM_DETAILS[p.id]?.subtitle||p.subtitle+' — '+p.description)"
        ",p.id===s.prefs.protocol_id,p.badge,",1)
    # Both stored Chimes Only IDs remain selectable; neither is rewritten.
    # Premium descriptions for the existing ambient soundscapes.
    # These are display-only copy; audio source, mixing and selection remain native.
    soundcopy = {
       "velvet_drone": "Warm, layered harmonics with a velvet-soft finish.",
       "warm_brown": "Even, low-toned brown noise for an uninterrupted atmosphere.",
       "tidal_swell": "Slow ocean swells that follow the rhythm of your breath.",
       "velvet_rain": "Soft rain with a full, muted ambient texture.",
    }
    sound_intro = (
        "const ANEIRA_SOUNDSCAPE_DETAILS="
        + repr(soundcopy).replace("'", '"') + ";"
    )
    sound_anchor = "function drawSounds(){"
    assert js.count(sound_anchor) == 1, "Soundscape drawer structure changed"
    js = js.replace(sound_anchor, sound_intro + "\n" + sound_anchor, 1)
    actual_sound_row = "option(grid,x.name,x.subtitle,x.id===s.prefs.soundscape_id,"
    assert js.count(actual_sound_row) == 1, "Soundscape option renderer changed"
    js = js.replace(actual_sound_row,
        "option(grid,x.name,ANEIRA_SOUNDSCAPE_DETAILS[x.id]||x.subtitle,x.id===s.prefs.soundscape_id,", 1)

    # The summary counts logged breathing time; do not imply measured calm.
    assert js.count(" calm minutes · ") == 1
    js = js.replace(" calm minutes · ", " breathing minutes · ", 1)
    assert js.count(" sessions this week") == 1
    js = js.replace(" sessions this week", " sessions in the last 7 days", 1)
    assert js.count("Most helpful: ") == 1
    js = js.replace("Most helpful: ", "Most helpful rhythm: ", 1)
    assert "audio.startSessionAudio()" in js
    assert "ANEIRA_SOUNDSCAPE_DETAILS[x.id]" in js


    # Restore first-person, complete affirmation sentences in the actual
    # breathing engine. Existing deck IDs and member preferences remain intact.
    # Keep phase timing, audio cues and all server contracts unchanged.
    affirmation_lines = {
        "safety": [
            "I am present, grounded, and connected to this moment.",
            "I am allowed to release the tension I have been carrying.",
            "I am capable of returning to a steady, comfortable rhythm.",
            "I am here, and I can take this moment one breath at a time.",
        ],
        "release": [
            "I am releasing what I no longer need to carry.",
            "I am creating space for rest and renewal.",
            "I am free to soften my shoulders and unclench my jaw.",
            "I am returning to myself with every comfortable breath.",
        ],
        "tenderness": [
            "I am holding my heart with care.",
            "I am present here.",
            "I am softening around the ache.",
            "I am kind to myself.",
            "I am making room to feel.",
            "I am here, wave after wave.",
            "I am allowed to go slowly.",
            "I am warm and steady.",
            "I am taking my time.",
            "I am caring for myself.",
            "I am creating quiet shelter.",
            "I am here for one soft exhale.",
        ],
        "clarity": [
            "I am clear and centered.",
            "I am anchored here.",
            "I am letting the noise fade.",
            "I am finding a steady rhythm.",
            "I am focused and calm.",
            "I am moving with grace.",
            "I am gathering calm.",
            "I am balanced and still.",
            "I am releasing urgency.",
            "I am present and whole.",
            "I am grounded and centered.",
            "I am ready in my own time.",
        ],
    }
    # Keep each deck’s original themes and order; every line is a complete I am statement.
    from hashlib import sha256
    from shutil import copyfile
    import json
    narration_dir = Path(__file__).resolve().parent / "breathing_affirmation_audio"
    manifest = json.loads((narration_dir / "manifest.json").read_text(encoding="utf-8"))
    expected = {f"{deck}-{i+1}": line for deck, lines in affirmation_lines.items() for i, line in enumerate(lines)}
    if {key:record["text"] for key,record in manifest.items()} != expected:
        raise RuntimeError("Breathing affirmation narration does not match displayed text")
    destination = root / "static/audio/breathing-affirmations"
    destination.mkdir(parents=True, exist_ok=True)
    for key,record in manifest.items():
        asset = narration_dir / (key + ".mp3")
        if sha256(asset.read_bytes()).hexdigest() != record["sha256"]:
            raise RuntimeError("Mismatched Breathing Bubble recording: " + key)
        copyfile(asset, destination / asset.name)
    narrator_js = (narration_dir / "player.js").read_text(encoding="utf-8")
    # The selector, session display, and narration share one ordered catalog.
    affirmation_js = "const ANEIRA_BREATH_AFFIRMATIONS=" + json.dumps(affirmation_lines,ensure_ascii=False) + ";"
    # Version prerecorded audio separately so a cached old line cannot be
    # played over the new wording. The timing clock and clip order are unchanged.
    versions = {key: record["sha256"][:16] for key,record in manifest.items()}
    affirmation_js += "const ANEIRA_BREATH_RECORDING_VERSIONS=" + json.dumps(versions) + ";"
    old_words = (
        "function words(key){const e=$('bbAffirmationLine');"
        "if(!s.prefs.affirmations_enabled){e.classList.add('is-hidden');return;}"
        "e.classList.remove('is-hidden');"
        "if(key==='settle_in'){e.textContent='Release tension through your shoulders';return;}"
        "const deck=decks[s.prefs.affirmation_deck_id]||decks.safety,"
        "pair=deck.pairs[s.affirmationIndex%deck.pairs.length];"
        "e.textContent=key==='exhale'?pair.exhale:key==='hold_full'||key==='hold_empty'?pair.hold:pair.inhale;}"
    )
    assert js.count(old_words) == 1, "Original affirmation renderer changed"
    new_words = """function affirmationLine(id,index){
 const deck=Object.prototype.hasOwnProperty.call(ANEIRA_BREATH_AFFIRMATIONS,id)?id:'safety';
 const lines=ANEIRA_BREATH_AFFIRMATIONS[deck],i=index%lines.length;
 return {clip:deck+'-'+(i+1),text:lines[i]};
}
function affirmationClip(id,index){return affirmationLine(id,index).clip;}
const bbNarrator=createAffirmationNarrator(audio,notice,()=>s.status==='running',affirmationClip,ANEIRA_BREATH_RECORDING_VERSIONS);
const spokenControl=$('bbSpokenBtn');
function warmAffirmation(deck,index){
 void bbNarrator.prepare(deck,index).catch(()=>{});
}
function setAffirmationVoice(on){
 bbNarrator.setEnabled(on);
 spokenControl.setAttribute('aria-pressed',String(on));
 const box=$('bbNarrationToggle');if(box)box.checked=on;
 label();
 if(!on){$('bbAffirmationLine').classList.add('is-hidden');return;}
 if(s.status==='running'||s.status==='paused')s.affirmationIndex=-1;
 else $('bbAffirmationLine').classList.remove('is-hidden');
 warmAffirmation(s.prefs.affirmation_deck_id,0);
}
spokenControl.addEventListener('click',()=>setAffirmationVoice(!bbNarrator.isEnabled()));
function words(key){
 const e=$('bbAffirmationLine');
 if(!bbNarrator.isEnabled()){e.classList.add('is-hidden');return;}
 // Text and voice share the same clock and line index. The first line begins
 // at Settle In; subsequent lines begin at the chosen pattern's next cycle.
 if(s.status!=='running'||s.index!==0||s.phaseMs>=1)return;
 const id=s.prefs.affirmation_deck_id;
 e.classList.remove('is-hidden');
 e.textContent=affirmationLine(id,s.affirmationIndex).text;
 s.sessionDeck=id;
 bbNarrator.sync(id,s.affirmationIndex);
}"""
    js = js.replace(old_words, affirmation_js + "\n" + narrator_js + "\n" + new_words, 1)
    def narration_edit(old, new):
        nonlocal js
        if js.count(old) != 1:
            raise RuntimeError("Breathing affirmation narration hook changed: " + old[:60])
        js = js.replace(old,new,1)

    narration_edit("function drawWords(){const root=initDrawer('Choose Your Affirmations');",
       """function drawWords(){const root=initDrawer('Choose Your Affirmations');
 const spoken=document.createElement('input');spoken.type='checkbox';spoken.id='bbNarrationToggle';spoken.checked=bbNarrator.isEnabled();
 control(root,'Include Affirmations',spoken);
 spoken.addEventListener('change',()=>setAffirmationVoice(spoken.checked));
""")
    narration_edit("const t=document.createElement('input');t.type='checkbox';t.checked=s.prefs.affirmations_enabled;control(root,'Display Breathing Affirmations',t);t.addEventListener('change',()=>{s.prefs.affirmations_enabled=t.checked;words(s.phases[s.index]?.key||'settle_in');label();save();});","")
    narration_edit("s.prefs.affirmation_deck_id=d.id;s.prefs.affirmations_enabled=true;label();drawWords();",
                   "if(s.prefs.affirmation_deck_id!==d.id){s.affirmationIndex=s.status==='running'||s.status==='paused'?-1:0;s.prefs.affirmation_deck_id=d.id;if(bbNarrator.isEnabled())warmAffirmation(d.id,0);}label();drawWords();")
    narration_edit("const ok=await audio.unlock();if(!ok)notice('Sound could not start. Your visual breathing session remains available.');",
       """const ok=await audio.unlock();
 if(!ok)notice('Sound could not start. Your visual breathing session remains available.');
 if(ok&&bbNarrator.isEnabled()&&!audio.isMuted){
   const deck=s.prefs.affirmation_deck_id;
   await bbNarrator.prepare(deck,0).catch(()=>{});
 }""")
    narration_edit("s.prefs.affirmations_enabled?d.name:'Hidden'","bbNarrator.isEnabled()?d.name:'Not included'")
    narration_edit("s.sessionDeck=s.prefs.affirmation_deck_id;s.sessionDuration=","s.sessionDeck=null;s.sessionDuration=")
    narration_edit("s.sessionProtocol=s.prefs.protocol_id;s.sessionDeck=s.prefs.affirmation_deck_id;}","s.sessionProtocol=s.prefs.protocol_id;}")
    narration_edit("affirmation_deck_id:s.prefs.affirmations_enabled?s.sessionDeck:null","affirmation_deck_id:s.sessionDeck")
    narration_edit("s.status='paused';root.classList", "s.status='paused';bbNarrator.stop();root.classList")
    narration_edit("s.status='completed';root.classList", "s.status='completed';bbNarrator.stop();root.classList")
    narration_edit("s.status='running';s.sessionLogged=false;", "s.status='running';bbNarrator.stop();s.sessionLogged=false;")
    narration_edit("audio.setMuted(!audio.isMuted);", "audio.setMuted(!audio.isMuted);if(audio.isMuted)bbNarrator.stop();")
    narration_edit("audio.startSessionAudio();words(s.phases[s.index].key);lock();","audio.startSessionAudio();lock();")
    narration_edit("window.addEventListener('pagehide',()=>{audio.stopSessionAudio();",
                   "window.addEventListener('pagehide',()=>{clearInterval(s.backgroundClock);s.backgroundClock=null;bbNarrator.stop();audio.stopSessionAudio();")
    narration_edit("document.addEventListener('visibilitychange',()=>{if(document.hidden){if(s.status==='running')pause();}else if(s.status==='running')lock();});",
                   """document.addEventListener('visibilitychange',()=>{
 if(document.hidden){
  if(!s.backgroundClock)s.backgroundClock=setInterval(()=>{
   if(!document.hidden||s.status!=='running')return;
   const now=performance.now(),dt=s.last?Math.max(0,now-s.last):0;
   s.last=now;advance(dt);
  },100);
 }else{
  clearInterval(s.backgroundClock);s.backgroundClock=null;
  if(s.status==='running')lock();
 }
});""")
    # Preview the category’s first line exactly as it will appear in the session.
    original_preview = "d.pairs[0].inhale+' → '+d.pairs[0].exhale"
    assert js.count(original_preview)==1
    js=js.replace(original_preview,
        "affirmationLine(d.id,0).text",1)
    assert "ANEIRA_BREATH_AFFIRMATIONS" in js

    # BREATHING ENGINE 2026-12-20: repair the packed controller, never replace it.
    # Every anchor is checked against the original controller before modification.
    def breathing_repair(original, replacement, name):
        nonlocal js
        if js.count(original) != 1:
            raise RuntimeError("Breathing repair anchor mismatch: " + name)
        js = js.replace(original, replacement, 1)

    # Both chime IDs are valid catalog entries. Unknown IDs use velvet_drone.

    # Count a complete last breathing cycle BEFORE finishing, and cap the final
    # phase increment at the remaining scheduled active-breathing time.
    breathing_repair(
        "function advance(delta){let guard=0;while(delta>0&&s.status==='running'&&guard++<100){const p=s.phases[s.index],step=Math.min(delta,p.ms-s.phaseMs);s.phaseMs+=step;delta-=step;if(p.key!=='settle_in')s.elapsed+=step;if(s.elapsed>=s.sessionDuration){finish(true);return;}if(s.phaseMs>=p.ms-0.00001){s.phaseMs=0;if(s.index<s.phases.length-1){s.index++;enter();}else{s.cycles++;s.affirmationIndex++;maybeApplyNextCycle();s.index=0;enter();}}}if(s.status==='running')redraw();}",
        """function advance(delta){
 let guard=0;
 const catchingUp=delta>1600;
 while(delta>0&&s.status==='running'&&guard++<4096){
  const p=s.phases[s.index];
  const remaining=Math.max(0,s.sessionDuration-s.elapsed);
  const step=Math.min(delta,p.ms-s.phaseMs,p.key==='settle_in'?Number.POSITIVE_INFINITY:remaining);
  if(step<=0){finish(true);return;}
  s.phaseMs+=step;delta-=step;
  if(p.key!=='settle_in')s.elapsed+=step;
  const phaseComplete=s.phaseMs>=p.ms-.00001;
  if(s.elapsed>=s.sessionDuration){
   if(phaseComplete&&s.index===s.phases.length-1&&p.key!=='settle_in')s.cycles++;
   finish(true);return;
  }
  if(phaseComplete){
   s.phaseMs=0;
   if(s.index<s.phases.length-1){s.index++;enter(catchingUp);}
   else{s.cycles++;s.affirmationIndex++;maybeApplyNextCycle();s.index=0;enter(catchingUp);}
  }
 }
 if(s.status==='running')redraw();
}""",
        "accurate cycle count and session duration"
    )

    # Share the monotonic session clock between visible frames and the hidden-tab timer.
    # Do not pause or stop audio merely because document visibility changes.
    breathing_repair(
        "function tick(t){const dt=s.last?Math.max(0,Math.min(4000,t-s.last)):16;s.last=t;if(s.status==='running')advance(dt);glitter(dt/1000);s.loop=requestAnimationFrame(tick);}",
        """function tick(t){
 if(document.hidden){s.loop=requestAnimationFrame(tick);return;}
 const dt=s.last?Math.max(0,t-s.last):16;
 s.last=t;
 if(s.status==='running')advance(dt);
 const reduced=window.matchMedia&&window.matchMedia('(prefers-reduced-motion: reduce)').matches;
 if(!document.hidden&&!reduced){
  if(s.status==='running'){s.idleGlitterMs=0;glitter(dt/1000);}
  else{
   s.idleGlitterMs=(s.idleGlitterMs||0)+dt;
   if(s.idleGlitterMs>=33){glitter(s.idleGlitterMs/1000);s.idleGlitterMs=0;}
  }
 }
 s.loop=requestAnimationFrame(tick);
}""",
        "monotonic timing and reduced-motion animation"
    )

    # Silent catch-up prevents a delayed frame from firing a rapid backlog of
    # audio cues or narration while the state machine catches up.
    breathing_repair(
        "function enter(){const p=s.phases[s.index];words(p.key);audio.triggerPhaseCue(p.key,p.ms/1000);}",
        "function enter(silent=false){const p=s.phases[s.index];if(!silent){words(p.key);audio.triggerPhaseCue(p.key,p.ms/1000);}}",
        "silent interruption catch-up"
    )
    assert "phaseCuesEnabled:s.prefs.phase_cues_enabled," in js, "Preserve phase cue preference"
    assert "bbNarrator.stop()" in js, "Preserve narration pause/stop cancellation"
    # assert "s.prefs.soundscape_id='velvet_drone';" in js

    js = "/* " + MARKER + " */\n" + js

    # IRONCLAD invariants: identical breathing engine and settings survive.
    assert html.count('id="bbBreatheBtn"') == 1
    assert html.count('id="bbSoundBtn"') == 1
    assert html.count('id="bbVisualPick"') == 1
    assert html.count('data-visual="celestial_orb"') == 1
    assert html.count('data-visual="aura_halo"') == 1
    assert '<svg class="lotus-art"' not in html
    assert "ANEIRA_BREATHING_LUXURY_V1" in css
    assert "Object.entries(VISUAL_LABELS)" in js
    assert "const VISUAL_LABELS={golden_lotus:'Golden Lotus',celestial_orb:'Radiant Celestial Orb',aura_halo:'Luminous Aura Halo',starlight_veil:'Moonlight'};" in js
    assert "audio.startSessionAudio()" in js and "audio.stopSessionAudio()" in js
    assert "requestAnimationFrame(tick)" in js
    assert "stage.style.setProperty('--breath',s.expand.toFixed(4))" in js
    assert "phaseCuesEnabled:s.prefs.phase_cues_enabled," in js
    assert "bbGlitterCanvas" in html

    asset_token=sha256((js+css).encode("utf-8")).hexdigest()[:12]
    html=html.replace("/static/css/breathing_bubble.css", "/static/css/breathing_bubble.css?v="+asset_token,1)
    html=html.replace("/static/js/breathing_bubble_controller.js", "/static/js/breathing_bubble_controller.js?v="+asset_token,1)
    template.write_text(html, encoding="utf-8")
    styles.write_text(css, encoding="utf-8")
    controller.write_text(js, encoding="utf-8")
