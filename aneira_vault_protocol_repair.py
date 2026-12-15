"""ANEIRA Cognitive Shuffle 60-second protocol and sound restoration. Runs after functional patch."""
from pathlib import Path

def replace_one(text, old, new, label):
    count=text.count(old)
    if count!=1: raise RuntimeError(f"{label}: expected one anchor, got {count}")
    return text.replace(old,new,1)

def install_protocol_repair(stage):
    root=Path(stage)/"aneira_golden_vault"
    p=root/"templates"/"hub.html"; s=p.read_text()
    s=replace_one(s,'<button data-minutes="3" class="selected">3 MIN</button><button data-minutes="5">5 MIN</button><button data-minutes="10">10 MIN</button>','<button data-minutes="1" class="selected">60 SEC</button><button data-minutes="2">2 MIN</button><button data-minutes="3">3 MIN</button>','durations')
    s=replace_one(s,'<small id="vaultClock">03:00</small>','<small id="vaultClock">01:00</small>','clock')
    s=replace_one(s,'<div class="vault-controls">','<p class="shuffle-command">PICTURE EACH OBJECT IN YOUR MIND AS IT IS SPOKEN. Replace that image immediately when the next object is named.</p><div class="vault-controls">','persistent instruction')
    s=replace_one(s,'<label class="skip-row"><input type="checkbox" id="skipBriefing" {% if skip_briefing %}checked{% endif %}> Skip briefing on future visits</label>','','skip option')
    s=replace_one(s,'<div class="briefing-backdrop" id="briefing" {% if skip_briefing %}hidden{% endif %}>','<div class="briefing-backdrop" id="briefing">','mandatory briefing')
    s=replace_one(s,'<h3>What This Tool Does</h3>','<h3 class="briefing-instruction-title">HOW TO USE THE COGNITIVE SHUFFLE</h3><p class="briefing-instruction">PICTURE EACH OBJECT IN YOUR MIND as the fast robotic voice names it. Quickly form a mental image, then immediately replace it with the next unrelated object. Do not link the objects into a story. Follow the sequence for 60 seconds, 2 minutes, or 3 minutes.</p><h3>What This Tool Does</h3>','larger instructions')
    s=replace_one(s,'Interrupts repetitive imagery with changing concrete objects, robotic spoken cues, and an engineered sound bed.','Interrupts repetitive thought loops by switching attention between unrelated concrete objects. Picture each object as the robotic voice names it, then replace it with the next.','explanation')
    s=replace_one(s,'You will hear a flat, unemotional robotic voice. This is deliberate—zero vocal warmth prevents your brain from latching onto emotional cues.','You will hear a FAST, HIGH-PITCHED SYNTHETIC VOICE naming the objects. Picture each object immediately.','voice notice')
    s=replace_one(s,'Continuous low-frequency chamber acoustics play underneath the cues to eliminate silence and disrupt obsessive thought loops.','A high-pitched synthesized interruption tone and continuous electronic sound bed accompany the spoken objects.','sound notice')
    s=replace_one(s,'Earphones are recommended at a moderate, comfortable volume. Mild sensory shifting or physical settling is normal—pause or exit at any time.','Start with a comfortable device volume. Audio starts on Initialize Vault; Pause and Reset remain available.','listening notice')
    p.write_text(s)
    p=root/"static"/"hub.js";s=p.read_text()
    s=replace_one(s,'let minutes=3,words=[]','let minutes=1,words=[]','default duration')
    s=replace_one(s,"try{await request('/api/rumination/preferences',{skip_briefing:$('skipBriefing').checked});$('briefing').hidden=true;note('');$('vaultStart').focus()}","try{$('briefing').hidden=true;note('');$('vaultStart').focus()}",'remove skip persistence')
    p.write_text(s)
    p=root/"static"/"audio.js";s=p.read_text()
    s=replace_one(s,'msg.rate=.90;msg.pitch=.82;msg.volume=this.voiceVolume;','msg.rate=1.08;msg.pitch=1.32;msg.volume=this.voiceVolume;','fast high-pitch speech')
    s=replace_one(s,"const low=ctx.createBiquadFilter();low.type='lowpass';low.frequency.value=850;low.Q.value=.6;","const low=ctx.createBiquadFilter();low.type='lowpass';low.frequency.value=2100;low.Q.value=.6;",'brighten spectrum')
    s=replace_one(s,'source.start();lfo.start();this.nodes.push(source,lfo);',"""// High-frequency electronic interruption cue at controlled oscillator amplitude.
    const tone=ctx.createOscillator();tone.type='triangle';tone.frequency.value=910;
    const toneGain=ctx.createGain();toneGain.gain.value=.038;
    const toneLfo=ctx.createOscillator();toneLfo.frequency.value=5.5;
    const toneDepth=ctx.createGain();toneDepth.gain.value=.022;
    toneLfo.connect(toneDepth);toneDepth.connect(toneGain.gain);
    tone.connect(toneGain);toneGain.connect(this.master);
    tone.start();toneLfo.start();
    source.start();lfo.start();this.nodes.push(source,lfo,tone,toneLfo);""",'high-frequency audio cue')
    # Increase loudness, not frequency: preserve 910 Hz treble and 110 Hz bass.
    # Gain stages are kept below unity and feed the existing master limiter/gain.
    s=replace_one(s,"toneGain.gain.value=.038;","toneGain.gain.value=.075;",'treble loudness')
    s=replace_one(s,"tone.start();toneLfo.start();","""const bass=ctx.createOscillator();bass.type='sine';bass.frequency.value=110;
    const bassGain=ctx.createGain();bassGain.gain.value=.075;
    bass.connect(bassGain);bassGain.connect(this.master);
    bass.start();this.nodes.push(bass);
    tone.start();toneLfo.start();""",'bass loudness')
    p.write_text(s)
    p=root/"router.py";s=p.read_text()
    s=replace_one(s,"Query(alias='duration', ge=3, le=10)","Query(alias='duration', ge=1, le=3)",'duration bounds')
    s=replace_one(s,'if minutes not in (3,5,10):','if minutes not in (1,2,3):','duration validation')
    s=replace_one(s,'Duration must be 3, 5, or 10 minutes','Duration must be 1, 2, or 3 minutes','duration error')
    p.write_text(s)
    p=root/"static"/"vault.css";s=p.read_text()+"""
.shuffle-command{font-size:clamp(17px,2.4vw,22px);font-weight:700;line-height:1.4;text-align:center;max-width:740px;margin:4px auto 19px;color:#ffe6ac;text-shadow:0 0 12px #f4bd6d40}
.briefing-instruction-title{font-size:clamp(18px,2.8vw,24px)!important;color:#ffdfa0!important}
.briefing-instruction{font-size:clamp(17px,2.6vw,22px);font-weight:600;line-height:1.5;color:#fff0d6;border:1px solid #f3c474aa;border-radius:18px;background:linear-gradient(125deg,#91427560,#41104f77);padding:18px 20px}
@media(max-width:640px){.briefing-instruction{font-size:17px;padding:14px}.shuffle-command{font-size:17px;padding:0 8px}}
"""
    p.write_text(s)
