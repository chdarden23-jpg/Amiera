"""Restore exact December 10, 2026 ANEIRA Disengagement Chamber AudioEngine.

The unchanged Chamber interface, six modes, permissions, and session history
remain in the original extracted app. Only the old AudioEngine class body is
restored from historical Git source. No application database operations.
"""
from pathlib import Path
from hashlib import sha256

EXPECTED_EMBEDDED_JS_SHA256_PREFIX = "9a98ff9153a57196fe12"
RESTORED_FROM_GIT_COMMIT = "2e44bd00c139"
CURRENT_AUDIO_ENGINE = "class AudioEngine{constructor(){this.ctx=null;this.gain=null;this.sources=[];this.pan=null;this.active=false;this.generation=0}start(){if(this.active)return;const C=window.AudioContext||window.webkitAudioContext;if(!C)return;this.ctx=this.ctx||new C();this.ctx.resume();const c=this.ctx,n=c.currentTime;this.gain=c.createGain();this.gain.gain.setValueAtTime(0,n);this.gain.connect(c.destination);const b=c.createBuffer(1,c.sampleRate*3,c.sampleRate),d=b.getChannelData(0);let prev=0;for(let i=0;i<d.length;i++){prev=(prev+.02*(Math.random()*2-1))/1.02;d[i]=Math.max(-0.8,Math.min(0.8,prev*1.5))}const noise=c.createBufferSource();noise.buffer=b;noise.loop=true;const filter=c.createBiquadFilter();filter.type='lowpass';filter.frequency.value=340;const ng=c.createGain();ng.gain.value=.13;noise.connect(filter).connect(ng);const hp=c.createBiquadFilter();hp.type='highpass';hp.frequency.value=125;hp.Q.value=.7;ng.connect(hp).connect(this.gain);noise.start();this.sources.push(noise);const drone=c.createGain();drone.gain.value=.10;const df=c.createBiquadFilter();df.type='lowpass';df.frequency.value=280;df.connect(drone).connect(hp);for(const [hz,type] of [[110,'sine'],[164.81,'triangle']]){const o=c.createOscillator();o.type=type;o.frequency.value=hz;o.connect(df);o.start();this.sources.push(o)}const lfo=c.createOscillator(),depth=c.createGain();lfo.frequency.value=.12;depth.gain.value=.03;lfo.connect(depth).connect(drone.gain);lfo.start();this.sources.push(lfo);const p=c.createOscillator(),pg=c.createGain();p.frequency.value=220;pg.gain.value=.035;this.pan=null;p.connect(pg).connect(this.gain);p.start();this.sources.push(p);this.active=true;this.volume(true)}volume(startup=false){if(!this.ctx||!this.gain)return;const value=els.sound.checked?Math.min(.35,Number(els.volume.value)/100*.35):0;const now=this.ctx.currentTime;const param=this.gain.gain;param.cancelScheduledValues(now);if(startup){param.setValueAtTime(0,now);param.linearRampToValueAtTime(value,now+4.5)}else{param.setTargetAtTime(value,now,.15)}}setPan(v){}stop(){if(!this.active)return;this.active=false;const old=this.sources.splice(0),gain=this.gain,ctx=this.ctx;gain.gain.setTargetAtTime(0,ctx.currentTime,.07);for(const source of old){try{source.stop(ctx.currentTime+.35)}catch(e){}}setTimeout(()=>{old.forEach(s=>{try{s.disconnect()}catch(e){}});try{gain.disconnect()}catch(e){}},450);this.gain=null;this.pan=null}}"
ORIGINAL_AUDIO_ENGINE = "class AudioEngine{constructor(){this.ctx=null;this.gain=null;this.sources=[];this.pan=null;this.active=false;this.generation=0}start(){if(this.active)return;const C=window.AudioContext||window.webkitAudioContext;if(!C)return;this.ctx=this.ctx||new C();this.ctx.resume();const c=this.ctx,n=c.currentTime;this.gain=c.createGain();this.gain.gain.setValueAtTime(0,n);this.gain.connect(c.destination);const b=c.createBuffer(1,c.sampleRate*3,c.sampleRate),d=b.getChannelData(0);let prev=0;for(let i=0;i<d.length;i++){prev=(prev+.02*(Math.random()*2-1))/1.02;d[i]=prev*2.8}const noise=c.createBufferSource();noise.buffer=b;noise.loop=true;const filter=c.createBiquadFilter();filter.type='lowpass';filter.frequency.value=340;const ng=c.createGain();ng.gain.value=.18;noise.connect(filter).connect(ng).connect(this.gain);noise.start();this.sources.push(noise);const drone=c.createGain();drone.gain.value=.14;const df=c.createBiquadFilter();df.type='lowpass';df.frequency.value=280;df.connect(drone).connect(this.gain);for(const [hz,type] of [[110,'sine'],[164.81,'triangle']]){const o=c.createOscillator();o.type=type;o.frequency.value=hz;o.connect(df);o.start();this.sources.push(o)}const lfo=c.createOscillator(),depth=c.createGain();lfo.frequency.value=.12;depth.gain.value=.05;lfo.connect(depth).connect(drone.gain);lfo.start();this.sources.push(lfo);const p=c.createOscillator(),pg=c.createGain();p.frequency.value=220;pg.gain.value=.035;this.pan=c.createStereoPanner?.()||null;if(this.pan){p.connect(pg).connect(this.pan).connect(this.gain)}else p.connect(pg).connect(this.gain);p.start();this.sources.push(p);this.active=true;this.volume()}volume(){if(!this.ctx||!this.gain)return;const value=els.sound.checked?Math.min(.35,Number(els.volume.value)/100*.35):0;this.gain.gain.setTargetAtTime(value,this.ctx.currentTime,.15)}setPan(v){if(this.pan&&this.ctx&&this.active)this.pan.pan.setTargetAtTime(Math.max(-.55,Math.min(.55,v)),this.ctx.currentTime,.08)}stop(){if(!this.active)return;this.active=false;const old=this.sources.splice(0),gain=this.gain,ctx=this.ctx;gain.gain.setTargetAtTime(0,ctx.currentTime,.07);for(const source of old){try{source.stop(ctx.currentTime+.35)}catch(e){}}setTimeout(()=>{old.forEach(s=>{try{s.disconnect()}catch(e){}});try{gain.disconnect()}catch(e){}},450);this.gain=null;this.pan=null}}"

# The embedded boot archive can change without changing the intended
# historical AudioEngine. Restore precisely the AudioEngine class once,
# and leave every other JavaScript byte untouched. This also works when the
# historical boot archive already contains the original engine.
import re

def _audio_class_span(source):
    matches = list(re.finditer(r"\\bclass\\s+AudioEngine\\s*\\{", source))
    if len(matches) != 1:
        raise RuntimeError(f"Disengagement Chamber AudioEngine class count: {len(matches)}")
    start = matches[0].start()
    opening = matches[0].end() - 1
    depth = 0
    quote = None
    escaped = False
    comment = None
    index = opening
    while index < len(source):
        ch = source[index]
        nxt = source[index + 1] if index + 1 < len(source) else ""
        if comment == "line":
            if ch == "\\n":
                comment = None
        elif comment == "block":
            if ch == "*" and nxt == "/":
                comment = None
                index += 1
        elif quote is not None:
            if escaped:
                escaped = False
            elif ch == "\\\\":
                escaped = True
            elif ch == quote:
                quote = None
        elif ch == "/" and nxt == "/":
            comment = "line"
            index += 1
        elif ch == "/" and nxt == "*":
            comment = "block"
            index += 1
        elif ch in ("'", '"', "`"):
            quote = ch
        elif ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return start, index + 1
        index += 1
    raise RuntimeError("Disengagement Chamber AudioEngine class is unterminated")

def restore_original_chamber_audio(root):
    target = Path(root) / "static/js/disengagement_engine.js"
    existing = target.read_text(encoding="utf-8")
    old_digest = sha256(existing.encode("utf-8")).hexdigest()
    start, end = _audio_class_span(existing)
    previous = existing[start:end]
    if previous == ORIGINAL_AUDIO_ENGINE:
        return {"path": str(target), "old_sha256": old_digest,
                "new_sha256": old_digest, "changed": False}
    # Reject unexpected content instead of silently deleting an unrelated class.
    required = ("createOscillator", "createGain", "createBufferSource",
                "setPan", "stop")
    if not all(token in previous for token in required):
        raise RuntimeError("Disengagement Chamber AudioEngine signature mismatch")
    updated = existing[:start] + ORIGINAL_AUDIO_ENGINE + existing[end:]
    if updated.count(ORIGINAL_AUDIO_ENGINE) != 1:
        raise RuntimeError("Disengagement Chamber original engine uniqueness failed")
    new_start, new_end = _audio_class_span(updated)
    if (updated[:new_start], updated[new_end:]) != (existing[:start], existing[end:]):
        raise RuntimeError("Disengagement Chamber unrelated-source preservation failed")
    target.write_text(updated, encoding="utf-8")
    return {"path": str(target), "old_sha256": old_digest,
            "new_sha256": sha256(updated.encode("utf-8")).hexdigest(), "changed": True}
