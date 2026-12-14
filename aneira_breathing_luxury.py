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


def install_breathing_luxury(root: Path) -> None:
    root = Path(root)
    home = (root / "static/public_landing.html").read_text(encoding="utf-8")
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

    assert home.count(LOTUS_START) == 1, "Original public lotus stage not found uniquely"
    start = home.index(LOTUS_START)
    end = home.index(LOTUS_END, start)
    stage = home[start:end].strip()
    assert '<div class="lotus-cinematic"' in stage
    assert '<div class="lotus-breath-sphere"' in stage
    assert '<svg class="lotus-art"' in stage
    assert "aneiraGoldPetal" in stage
    assert 'id="lotusBloom"' in stage

    # Replace ONLY the legacy lotus <img>, leaving its visual wrapper and every
    # other breathing choice intact. Copy, do not recreate, the public SVG/orb.
    image = re.compile(r'<img class="bb-lotus-image"[^>]*>')
    assert len(image.findall(html)) == 1, "Member lotus image changed"
    html = image.sub(lambda _match: stage, html, count=1)
    html = html.replace('</body></html>', f'<!-- {MARKER} --></body></html>', 1)

    # Reuse the precise homepage sphere's gradient/reflections and its two
    # pseudo-elements. No stock graphics and no reinterpreted illustration.
    sphere_rules = []
    for pseudo in ("", "::before", "::after"):
        selector = ".aneira-breathing .lotus-breath-sphere" + pseudo
        pattern = re.compile(re.escape(selector) + r"\{([^{}]+)\}")
        found = pattern.findall(public_css)
        assert found, f"Exact homepage orb style missing: {selector}"
        # Some later homepage overrides adjust only width. Preserve the
        # actual glass/glow material rule, not a dimension-only override.
        material = (next((rule for rule in reversed(found)
                          if "background:" in rule and "border:" in rule), None)
                    if not pseudo else found[-1])
        assert material, f"Homepage translucent-orb material missing: {selector}"
        sphere_rules.append(
            ".breathing-hub .bb-visual-lotus .lotus-breath-sphere"
            + pseudo + "{" + material + "}"
        )

    luxury_css = r"""
/* ANEIRA_BREATHING_LUXURY_V1: exact public lotus art, original orb material. */
html:has(body.breathing-hub){background:#17091f}
body.breathing-hub{background:radial-gradient(ellipse at 50% 28%,#52245e 0%,#2c123b 48%,#190a27 100%);color:#fff3e4;min-height:100svh}
.breathing-hub .bb-topbar{background:rgba(31,10,44,.96);border-bottom:1px solid rgba(227,188,106,.55);box-shadow:0 4px 22px rgba(4,0,13,.24)}
.breathing-hub .bb-title{color:#f3d38d;font-weight:500}
.breathing-hub .bb-nav-link{color:#f5e5c3}
.breathing-hub .bb-shell{width:min(100%,1060px);padding:8px clamp(7px,2vw,20px) calc(22px + env(safe-area-inset-bottom,0px))}
.breathing-hub .bb-card-frame{background:transparent;padding:4px;border:1px solid rgba(237,196,117,.65);border-radius:22px;box-shadow:0 0 28px rgba(223,131,237,.12),inset 0 0 12px rgba(255,208,135,.06)}
.breathing-hub .bb-sanctuary-card{padding:0 8px 12px;min-height:0;overflow:hidden;isolation:isolate;border:1px solid rgba(227,180,103,.28);border-radius:17px;background:radial-gradient(ellipse at 50% 37%,rgba(125,48,142,.64),transparent 66%),radial-gradient(ellipse at 35% 54%,rgba(94,33,121,.54),transparent 74%),linear-gradient(150deg,#270f38,#401749 54%,#180924);box-shadow:inset 0 0 50px rgba(235,140,218,.09)}
.breathing-hub .bb-lotus-stage{position:relative;width:100%;max-width:none;height:clamp(345px,56svh,665px);margin:0;flex:0 0 auto;transform:none!important;filter:none;will-change:auto;overflow:visible}
.breathing-hub .bb-visual{position:absolute;inset:0;width:100%;height:100%;overflow:hidden;display:flex;align-items:center;justify-content:center}
.breathing-hub .bb-visual-lotus .lotus-stage{width:100%;height:100%;min-height:0;position:relative;display:grid;place-items:center;overflow:visible;isolation:isolate;--breath:.15}
.breathing-hub .bb-visual-lotus .lotus-cinematic{position:absolute;left:50%;top:50%;z-index:1;width:100%;height:96%;background:url('/static/aneira_lotus_cinematic_blended.png') center / contain no-repeat;opacity:1;transform:translate(-50%,-50%);filter:saturate(1.15) contrast(1.07) drop-shadow(0 0 24px rgba(255,188,97,.37));pointer-events:none}
.breathing-hub .bb-visual-lotus .lotus-halo{position:absolute;left:50%;top:50%;z-index:0;width:min(94%,600px);aspect-ratio:1;border-radius:50%;background:radial-gradient(circle,rgba(255,217,123,.32),rgba(212,144,61,.15) 31%,rgba(177,81,187,.1) 58%,transparent 74%);filter:blur(14px);opacity:calc(.48 + var(--breath,.15)*.5);transform:translate(-50%,-50%) scale(calc(.82 + var(--breath,.15)*.38))}
.breathing-hub .bb-visual-lotus .lotus-art{position:relative;z-index:2;width:min(94%,690px);height:90%;max-height:none;overflow:visible;opacity:.38;mix-blend-mode:screen;transform:translateY(-2%);filter:drop-shadow(0 0 20px rgba(255,199,107,.45))}
.breathing-hub .bb-visual-lotus .lotus-petal{transform-origin:210px 300px}
.breathing-hub .bb-visual-lotus .lotus-petal path{fill:url(#aneiraGoldPetal);stroke:#fff0b4;stroke-width:1.5;filter:url(#aneiraPetalGlow)}
.breathing-hub .bb-visual-lotus .lotus-bloom{filter:brightness(calc(.88 + var(--breath,.15)*.34))}
.breathing-hub .bb-visual-lotus .lotus-particles,.breathing-hub .bb-visual-lotus .lotus-cue{display:none}
.breathing-hub .bb-visual-lotus .lotus-breath-sphere{width:min(83%,480px)!important;max-width:480px!important;top:48%;left:50%}
.breathing-hub .bb-lotus-stage[data-visual="golden_lotus"] > .bb-bubble-ring,
.breathing-hub .bb-lotus-stage[data-visual="golden_lotus"] > .bb-lotus-halo{display:none}
.breathing-hub .bb-glitter-canvas{z-index:4;opacity:.9}
.breathing-hub .bb-phase-pill{margin-top:-2px;z-index:6;width:min(88%,360px);padding:7px 12px;background:linear-gradient(145deg,rgba(50,13,65,.83),rgba(27,9,37,.87));border:1px solid rgba(239,204,139,.72);color:#fff7eb;box-shadow:0 0 21px rgba(243,187,92,.19);font-size:clamp(1rem,3.5vw,1.27rem)}
.breathing-hub .bb-affirmation-line{z-index:6;color:#f5e7d6;margin:7px 0 9px}
.breathing-hub .bb-cta-row{z-index:6;margin-bottom:10px}
.breathing-hub .bb-progress-track{z-index:6;width:min(92%,720px);margin-bottom:4px}
.breathing-hub .bb-dock{margin-top:9px}
.breathing-hub .bb-dock-pill,.breathing-hub .bb-visual-pick{background:linear-gradient(145deg,rgba(78,32,91,.89),rgba(34,11,49,.97));border-color:rgba(232,195,118,.67);box-shadow:inset 0 1px rgba(255,235,187,.11)}
.breathing-hub .bb-lotus-stage[data-visual="celestial_orb"] .bb-visual-orb,
.breathing-hub .bb-lotus-stage[data-visual="aura_halo"] .bb-visual-halo,
.breathing-hub .bb-lotus-stage[data-visual="starlight_veil"] .bb-visual-veil{isolation:isolate;background:radial-gradient(ellipse at 50% 44%,rgba(166,85,189,.22),transparent 63%),url('/static/images/sleep_scenes/space_obsidian_orbit__mid.webp') center/cover no-repeat}
.breathing-hub .bb-visual-orb::before,.breathing-hub .bb-visual-halo::before,.breathing-hub .bb-visual-veil::after{content:"";pointer-events:none;position:absolute;inset:0;z-index:-1;background:radial-gradient(circle at 28% 23%,rgba(251,196,119,.19),transparent 28%),radial-gradient(circle at 79% 72%,rgba(190,66,230,.24),transparent 40%),linear-gradient(170deg,rgba(30,9,41,.4),rgba(42,12,56,.45))}
.breathing-hub .bb-visual-orb .bb-orb-core{width:min(78vw,430px);height:min(78vw,430px);box-shadow:inset -24px -28px 55px rgba(39,8,73,.68),inset 18px 14px 36px rgba(255,244,198,.36),0 0 28px rgba(255,214,107,.83),0 0 90px rgba(198,74,207,.58)}
.breathing-hub .bb-visual-halo .bb-halo-layer{width:min(76vw,440px);box-shadow:0 0 28px rgba(255,215,132,.78),inset 0 0 36px rgba(219,143,243,.45),0 0 65px rgba(192,74,233,.42)}
.breathing-hub .bb-visual-veil .bb-veil-core{width:min(72vw,440px);filter:blur(3px);box-shadow:0 0 110px 34px rgba(246,205,119,.39)}
@media(max-width:600px){
 .breathing-hub .bb-topbar{padding:11px 12px}
 .breathing-hub .bb-shell{padding:6px 6px calc(16px + env(safe-area-inset-bottom,0px))}
 .breathing-hub .bb-card-frame{padding:2px;border-radius:15px}
 .breathing-hub .bb-sanctuary-card{padding:0 4px 9px;border-radius:12px}
 .breathing-hub .bb-lotus-stage{height:clamp(308px,49svh,480px)!important}
 .breathing-hub .bb-visual-lotus .lotus-cinematic{width:108%;height:100%}
 .breathing-hub .bb-visual-lotus .lotus-art{width:100%;height:94%}
 .breathing-hub .bb-visual-lotus .lotus-breath-sphere{width:min(84%,385px)!important}
 .breathing-hub .bb-affirmation-line{font-size:.84rem;min-height:18px}
 .breathing-hub .bb-phase-pill{padding:6px 10px}
 .breathing-hub .bb-btn-primary,.breathing-hub .bb-btn-secondary,.breathing-hub .bb-btn-stop{padding:9px 15px}
}
@media(max-height:720px) and (max-width:600px){
 .breathing-hub .bb-lotus-stage{height:clamp(270px,43svh,390px)!important}
 .breathing-hub .bb-affirmation-line{margin:4px 0 6px}
}
@media(prefers-reduced-motion:reduce){
 .breathing-hub .bb-visual-orb .bb-orb-ring,.breathing-hub .bb-visual-halo .bb-halo-layer{animation:none}
}
"""
    css += "\n" + "\n".join(sphere_rules) + "\n" + luxury_css

    # Feed the EXISTING breathing state to the ORIGINAL copied lotus animation,
    # rather than installing the homepage's competing audio/timing controller.
    state_anchor = "s.expand=Math.min(1,Math.max(0,x));"
    assert js.count(state_anchor) == 1, "Upgraded breathing state controller anchor changed"
    extension = r"""
  // Exact homepage cinematic visual: synchronize its existing orb and petals.
  const homeLotus=$('bbLotusStage').querySelector('.bb-visual-lotus');
  if(homeLotus){
   homeLotus.style.setProperty('--breath',s.expand.toFixed(4));
   for(const petal of homeLotus.querySelectorAll('.lotus-petal')){
    const a=parseFloat(petal.style.getPropertyValue('--angle'))||0;
    const o=parseFloat(petal.style.getPropertyValue('--open'))||0;
    petal.style.transform='rotate('+((a+o)*s.expand).toFixed(3)+'deg) scaleX('+(0.32+0.68*s.expand).toFixed(3)+') scaleY('+(0.88+0.12*s.expand).toFixed(3)+')';
   }
  }
"""
    js = js.replace(state_anchor, state_anchor + extension, 1)
    # ANEIRA PHASE CHIME REMOVAL: retain ambient soundscapes and voice assets,
    # but disable the musical inhale/exhale boundary chimes permanently.
    # This exact-match patch refuses changes if the original controls move.
    chime_constructor = "phaseCuesEnabled:s.prefs.phase_cues_enabled,"
    assert js.count(chime_constructor) == 1, "Breathing phase-chime constructor changed"
    js = js.replace(chime_constructor, "phaseCuesEnabled:false,", 1)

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
    js = js.replace(chime_controls, "", 1)
    js = js.replace(chime_volume, "", 1)
    # Remove the Chimes Only soundscape from the selectable list.
    # Preserve every other soundscape and the breathing engine.
    chimes_option = "for(const x of b.soundscapes)option(grid,x.name,x.subtitle,x.id===s.prefs.soundscape_id,'',async()=>{"
    assert js.count(chimes_option) == 1, "Breathing soundscape menu changed"
    js = js.replace(chimes_option, "for(const x of b.soundscapes.filter(x=>x.id!=='chimes_only'))option(grid,x.name,x.subtitle,x.id===s.prefs.soundscape_id,'',async()=>{", 1)
    # Previously saved Chimes Only preferences must fall back to an existing ambient soundscape.
    # This changes the local selection without overwriting any other preference.
    selected_sound_anchor = "const audio=new window.BreathingAudioEngine({"
    assert js.count(selected_sound_anchor) == 1, "Breathing audio setup changed"
    js = js.replace(selected_sound_anchor,
        "if(s.prefs.soundscape_id==='chimes_only')s.prefs.soundscape_id='velvet_sanctuary';"
        + selected_sound_anchor, 1)
    assert "phaseCuesEnabled:false," in js
    assert "audio.triggerPhaseCue(p.key,p.ms/1000)" in js  # voice pathway preserved
    assert "slider(root,'Ambient Volume'" in js
    assert "audio.startSessionAudio()" in js
    js = "/* " + MARKER + " */\n" + js

    # Validate transformed sources before replacing any of the three files.
    assert html.count('id="bbBreatheBtn"') == 1
    assert html.count('id="bbVisualPick"') == 1
    assert html.count('class="lotus-breath-sphere"') == 1
    assert html.count("aneira_lotus_cinematic_blended.png") == 0  # now referenced by CSS
    assert js.count("homeLotus.style.setProperty('--breath'") == 1
    assert "space_obsidian_orbit__mid.webp" in css
    assert "lotus-breath-sphere::after" in css
    template.write_text(html, encoding="utf-8")
    styles.write_text(css, encoding="utf-8")
    controller.write_text(js, encoding="utf-8")
