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

    # Source-verified original *unlabeled* artwork; the approved_* files are
    # small choice thumbnails with baked-in labels, never immersive scene art.
    cinematic_scenes = {
        '<div class="bb-visual bb-visual-orb" data-visual="celestial_orb" hidden aria-hidden="true"><div class="bb-orb-core"></div><div class="bb-orb-ring"></div></div>':
        '<div class="bb-visual bb-visual-orb" data-visual="celestial_orb" hidden aria-hidden="true"><div class="bb-cinematic-art bb-cinematic-phoenix"></div><div class="lotus-breath-sphere bb-shared-orb"></div></div>',
        '<div class="bb-visual bb-visual-halo" data-visual="aura_halo" hidden aria-hidden="true"><div class="bb-halo-layer"></div><div class="bb-halo-layer"></div><div class="bb-halo-layer"></div><div class="bb-halo-center"></div></div>':
        '<div class="bb-visual bb-visual-halo" data-visual="aura_halo" hidden aria-hidden="true"><div class="bb-cinematic-art bb-cinematic-butterfly"><span class="bb-butterfly-wing bb-butterfly-wing-left"></span><span class="bb-butterfly-wing bb-butterfly-wing-right"></span></div><div class="lotus-breath-sphere bb-shared-orb"></div></div>',
        '<div class="bb-visual bb-visual-veil" data-visual="starlight_veil" hidden aria-hidden="true"><div class="bb-veil-core"></div></div>':
        '<div class="bb-visual bb-visual-veil" data-visual="starlight_veil" hidden aria-hidden="true"><div class="bb-cinematic-moon"></div><div class="lotus-breath-sphere bb-shared-orb"></div></div>',
    }
    for old_markup, new_markup in cinematic_scenes.items():
        assert html.count(old_markup) == 1, "Breathing visual markup contract changed"
        html = html.replace(old_markup, new_markup, 1)

    # Keep moving glimmers INSIDE the scene, not over words or action controls.
    canvas_markup = '<canvas class="bb-glitter-canvas" id="bbGlitterCanvas" aria-hidden="true"></canvas>'
    stage_open = '<div class="bb-lotus-stage" id="bbLotusStage" data-visual="golden_lotus">'
    assert html.count(canvas_markup) == 1 and html.count(stage_open) == 1
    html = html.replace(canvas_markup, '', 1)
    html = html.replace(stage_open, stage_open + canvas_markup, 1)
    assert html.count('class="lotus-breath-sphere bb-shared-orb"') == 3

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
    restored_css = r"""
/* ANEIRA_RESTORED_BREATHING_V2: reuse canonical ANEIRA artwork, restore 1-screen presentation. */
html:has(body.breathing-hub){background:#160a20}
body.breathing-hub{background:radial-gradient(ellipse 70% 60% at 50% 22%,rgba(133,53,130,.46),transparent 76%),radial-gradient(ellipse 70% 50% at 18% 78%,rgba(128,55,110,.23),transparent 78%),linear-gradient(160deg,#200d32,#351440 48%,#190b26);color:#fff4df;min-height:100svh}
.breathing-hub .bb-topbar{min-height:53px;padding:10px clamp(10px,2vw,25px);background:linear-gradient(180deg,#291133,#1d0b29);border-bottom:1px solid rgba(235,195,120,.65)}
.breathing-hub .bb-title{color:#f5dda5;font-size:clamp(1.25rem,2.5vw,1.7rem)}
.breathing-hub .bb-nav-link{color:#f5e5c4;font-size:clamp(.82rem,1.4vw,.97rem)}
.breathing-hub .bb-shell{width:min(100%,980px);margin:auto;padding:9px clamp(7px,1.5vw,17px) calc(12px + env(safe-area-inset-bottom,0px))}
.breathing-hub .bb-card-frame{padding:3px;border:1px solid rgba(236,194,118,.7);border-radius:19px;box-shadow:0 0 34px rgba(194,90,164,.2),0 15px 50px rgba(9,3,16,.2)}
.breathing-hub .bb-sanctuary-card{min-height:0;padding:0 10px 12px;border:1px solid rgba(231,187,107,.3);background:radial-gradient(ellipse at 50% 43%,rgba(148,64,141,.37),transparent 70%),radial-gradient(ellipse at 38% 77%,rgba(116,48,106,.27),transparent 70%),linear-gradient(160deg,#391747,#32113d 50%,#1c0b30);box-shadow:inset 0 0 75px rgba(206,108,178,.13)}
.breathing-hub .bb-lotus-stage{height:clamp(275px,43svh,470px)!important;width:100%;flex:0 0 auto;overflow:hidden;transform:none!important;filter:none!important}
.breathing-hub .bb-visual{inset:0;overflow:hidden;opacity:0;transition:opacity .24s ease}
.breathing-hub .bb-visual.is-active{opacity:1}
.breathing-hub .bb-visual-lotus .lotus-stage{position:relative;overflow:hidden}
.breathing-hub .bb-visual-lotus .lotus-cinematic{left:50%;top:49%;width:100%;height:100%;background-size:contain;opacity:1;mix-blend-mode:normal;filter:saturate(1.18) brightness(1.1) drop-shadow(0 0 22px rgba(255,189,93,.35))}
.breathing-hub .bb-visual-lotus .lotus-art{opacity:0!important;visibility:hidden}
.breathing-hub .bb-visual-lotus .lotus-breath-sphere{left:50%;top:47%;z-index:10;width:clamp(142px,43%,270px)!important;max-width:270px!important;height:auto;aspect-ratio:1;opacity:1;visibility:visible;border:2px solid rgba(255,255,255,.96)!important;background:radial-gradient(circle at 35% 25%,rgba(255,255,255,.65),rgba(255,255,255,.4) 28%,rgba(247,239,255,.27) 63%,rgba(255,255,255,.45))!important;box-shadow:inset 0 0 28px rgba(255,255,255,.74),inset 0 0 55px rgba(255,250,239,.3),0 0 18px rgba(255,255,255,.91),0 0 calc(34px + var(--breath,.15)*47px) rgba(255,255,255,.79),0 0 85px rgba(255,211,168,.29)!important;filter:brightness(calc(1.1 + var(--breath,.15)*.75)) drop-shadow(0 0 12px rgba(255,255,255,.8))!important;transform:translate(-50%,-50%) scale(calc(.78 + var(--breath,.15)*.29))!important;transition:transform .1s linear,filter .1s linear!important}
.breathing-hub .bb-visual-lotus .lotus-breath-sphere::before{opacity:1;background:radial-gradient(circle at 25% 21%,#fff 0 2px,transparent 4px),radial-gradient(circle at 80% 28%,#fffdf2 0 1.8px,transparent 4px),radial-gradient(circle at 21% 68%,#fff 0 1.8px,transparent 4px),radial-gradient(circle at 70% 82%,#fffefa 0 1.8px,transparent 4px);filter:drop-shadow(0 0 6px #fff)}
.breathing-hub .bb-visual-lotus .lotus-breath-sphere::after{inset:4%;border:1px solid rgba(255,255,255,.78);opacity:1;box-shadow:inset 0 0 23px rgba(255,255,255,.41),0 0 20px rgba(255,255,255,.73)}
.breathing-hub .bb-glitter-canvas{z-index:20;opacity:1}
.breathing-hub .bb-bubble-ring,.breathing-hub .bb-lotus-halo{display:none}

/* Approved historical Phoenix, butterfly and stage images; no new AI substitutions. */
.breathing-hub .bb-visual-orb,.breathing-hub .bb-visual-halo,.breathing-hub .bb-visual-veil{isolation:isolate;background:radial-gradient(circle at 75% 23%,rgba(248,229,181,.24),transparent 22%),linear-gradient(165deg,rgba(25,8,42,.42),rgba(40,9,57,.45)),url('/recovery-studio/sleep-breathing-suite/approved_stage.webp') center/cover no-repeat}
.breathing-hub .bb-visual-orb::before,.breathing-hub .bb-visual-veil::before{content:"";position:absolute;inset:0;z-index:0;background:radial-gradient(circle at 73% 24%,rgba(255,251,223,.94) 0 7%,rgba(255,234,165,.26) 8%,transparent 23%),radial-gradient(ellipse at 48% 83%,rgba(188,72,121,.37),transparent 56%);filter:none;animation:none}
.breathing-hub .bb-visual-orb::after,.breathing-hub .bb-visual-halo::after{content:"";position:absolute;inset:6% 13% 4%;z-index:1;pointer-events:none;background:url('/recovery-studio/sleep-breathing-suite/approved_phoenix.webp') center/contain no-repeat;opacity:.96;filter:drop-shadow(0 0 22px rgba(245,146,67,.57))}
.breathing-hub .bb-visual-halo::after{background-image:url('/recovery-studio/sleep-breathing-suite/approved_butterfly.webp');filter:drop-shadow(0 0 17px rgba(250,206,153,.5))}
.breathing-hub .bb-orb-ring,.breathing-hub .bb-halo-layer{display:none!important}
.breathing-hub .bb-visual-orb .bb-orb-core,.breathing-hub .bb-visual-halo .bb-halo-center,.breathing-hub .bb-visual-veil .bb-veil-core{position:absolute!important;left:50%;top:51%;z-index:4;width:clamp(134px,36%,245px)!important;height:auto!important;aspect-ratio:1;border-radius:50%;border:2px solid rgba(255,255,255,.96);background:radial-gradient(circle at 35% 26%,rgba(255,255,255,.74),rgba(255,255,255,.44) 24%,rgba(247,238,255,.28) 64%,rgba(255,255,255,.45))!important;box-shadow:inset 0 0 24px rgba(255,255,255,.68),0 0 20px rgba(255,255,255,.86),0 0 75px rgba(255,255,255,.65)!important;filter:brightness(calc(1 + var(--breath-glow,.45)*.5))!important;transform:translate(-50%,-50%) scale(calc(.83 + var(--breath-glow,.5)*.2))!important;transition:transform .12s linear,filter .12s linear}
.breathing-hub .bb-visual-orb .bb-orb-core::after,.breathing-hub .bb-visual-halo .bb-halo-center::after,.breathing-hub .bb-visual-veil .bb-veil-core::after{content:"";position:absolute;inset:5%;border-radius:50%;border:1px solid rgba(255,255,255,.57);box-shadow:inset 0 0 18px rgba(255,255,255,.45),0 0 14px rgba(255,255,255,.64);transform:none}
.breathing-hub .bb-visual-veil::after{content:"";position:absolute;inset:0;z-index:1;background:radial-gradient(ellipse 50% 24% at 50% 82%,rgba(230,194,146,.24),transparent)}
.breathing-hub .bb-phase-pill{min-height:36px;margin:0;padding:6px 16px;font-size:clamp(1.12rem,2.35vw,1.45rem);background:rgba(35,10,47,.8);border:1px solid rgba(238,198,121,.66)}
.breathing-hub .bb-affirmation-line{width:min(95%,760px);max-width:100%;min-height:38px;margin:5px 0 7px;padding:0 7px;color:#fff8ed;font:italic 500 clamp(1.08rem,2.25vw,1.34rem)/1.34 Georgia,'Times New Roman',serif;text-align:center;text-shadow:0 1px 12px rgba(0,0,0,.48)}
.breathing-hub .bb-cta-row{margin:0 0 9px;gap:9px}
.breathing-hub .bb-btn-primary,.breathing-hub .bb-btn-secondary,.breathing-hub .bb-btn-stop{min-height:39px;min-width:102px;padding:7px 17px;font-size:clamp(.95rem,1.7vw,1.06rem)}
.breathing-hub .bb-progress-track{margin-bottom:4px;height:4px;width:min(92%,830px)}
.breathing-hub .bb-dock{margin-top:9px;position:relative}
.breathing-hub .bb-pill-bar{grid-template-columns:repeat(4,minmax(0,1fr));gap:8px}
.breathing-hub .bb-dock-pill{min-height:60px;padding:9px 7px;gap:3px;border-radius:12px;text-align:center;background:linear-gradient(160deg,rgba(78,31,91,.89),rgba(45,14,58,.95))}
.breathing-hub .bb-dock-pill__kicker{font-size:clamp(.78rem,1.5vw,.94rem);line-height:1.2;letter-spacing:0;text-transform:none;white-space:normal;color:#f7e0ad;font-weight:600}
.breathing-hub .bb-dock-pill__value{font-size:clamp(.87rem,1.6vw,1.05rem);line-height:1.25;white-space:normal;overflow:visible;text-overflow:clip;color:#fff8ed}
.breathing-hub .bb-visual-pick{margin-top:7px;min-height:44px;padding:8px 12px;font-size:clamp(.9rem,1.55vw,1rem);border-radius:12px}
.breathing-hub .bb-shell.is-focus-mode .bb-dock,.breathing-hub .bb-shell.is-focus-mode .bb-dock:not(.is-drawer-open){opacity:1;filter:none}
.breathing-hub .bb-drawer{position:fixed;z-index:150;left:50%;bottom:max(12px,env(safe-area-inset-bottom,0px));transform:translateX(-50%);width:min(calc(100vw - 24px),640px);max-height:min(72svh,680px);overflow-y:auto;overscroll-behavior:contain;padding:18px 20px 24px;border:1px solid rgba(241,211,153,.87);border-radius:20px;background:linear-gradient(150deg,#432252,#2d133e 66%,#200e2e);box-shadow:0 18px 70px rgba(7,2,13,.8)}
body.breathing-hub:has(#bbDrawer:not([hidden]))::after{content:"";pointer-events:none;position:fixed;inset:0;z-index:110;background:rgba(9,3,20,.65)}
.breathing-hub .bb-drawer-title{font-size:clamp(1.18rem,2.5vw,1.4rem)}
.breathing-hub .bb-drawer-close{min-height:40px;min-width:68px;font-size:1rem}
.breathing-hub .bb-option-card{min-height:58px;padding:11px 14px}
.breathing-hub .bb-option-name{font-size:clamp(1.05rem,2.1vw,1.16rem)}
.breathing-hub .bb-option-sub{font-size:clamp(.9rem,1.75vw,1rem);line-height:1.45;opacity:.96}
.breathing-hub .bb-control-label{font-size:1rem}
.breathing-hub .bb-chip{font-size:.95rem;padding:9px 14px;min-height:39px}
.breathing-hub .bb-summary-strip{font-size:.86rem;line-height:1.5}
.breathing-hub .bb-safety-whisper{font-size:.88rem;line-height:1.5}
.breathing-hub .bb-notice{color:#fff1d9;font-size:.9rem}
@media(min-width:680px) and (max-height:850px){.breathing-hub .bb-lotus-stage{height:clamp(285px,42svh,380px)!important}.breathing-hub .bb-dock-pill{min-height:54px}}
@media(max-width:600px){
.breathing-hub .bb-topbar{min-height:47px;padding:8px 10px}.breathing-hub .bb-title{font-size:1.23rem}.breathing-hub .bb-nav-link{font-size:.78rem;min-width:60px}
.breathing-hub .bb-shell{padding:5px 5px calc(10px + env(safe-area-inset-bottom,0px))}.breathing-hub .bb-card-frame{padding:2px;border-radius:14px}.breathing-hub .bb-sanctuary-card{padding:0 5px 9px;border-radius:12px}
.breathing-hub .bb-lotus-stage{height:clamp(235px,40svh,350px)!important}
.breathing-hub .bb-visual-lotus .lotus-cinematic{height:96%;width:106%}
.breathing-hub .bb-visual-lotus .lotus-breath-sphere{width:clamp(128px,44%,190px)!important}
.breathing-hub .bb-visual-orb .bb-orb-core,.breathing-hub .bb-visual-halo .bb-halo-center,.breathing-hub .bb-visual-veil .bb-veil-core{width:clamp(125px,40%,190px)!important}
.breathing-hub .bb-phase-pill{min-height:33px;font-size:1.08rem;padding:5px 12px}.breathing-hub .bb-affirmation-line{min-height:36px;margin:4px 0 5px;padding:0 3px;font-size:1.02rem;line-height:1.28}
.breathing-hub .bb-btn-primary,.breathing-hub .bb-btn-secondary,.breathing-hub .bb-btn-stop{min-height:36px;min-width:88px;padding:6px 11px;font-size:.9rem}.breathing-hub .bb-cta-row{margin-bottom:6px}
.breathing-hub .bb-dock{margin-top:6px}.breathing-hub .bb-pill-bar{grid-template-columns:repeat(2,minmax(0,1fr));gap:5px}.breathing-hub .bb-dock-pill{min-height:44px;padding:5px 7px;gap:1px}
.breathing-hub .bb-dock-pill__kicker{font-size:.78rem}.breathing-hub .bb-dock-pill__value{font-size:.9rem}
.breathing-hub .bb-visual-pick{min-height:39px;margin-top:5px;padding:6px 9px;font-size:.9rem}
.breathing-hub .bb-drawer{width:calc(100vw - 16px);max-height:75svh;padding:16px 14px 20px;border-radius:16px}
}
@media(max-width:600px) and (max-height:760px){.breathing-hub .bb-lotus-stage{height:clamp(210px,35svh,285px)!important}.breathing-hub .bb-dock-pill{min-height:42px}.breathing-hub .bb-affirmation-line{min-height:32px}}
@media(prefers-reduced-motion:reduce){.breathing-hub .bb-visual,.breathing-hub .bb-visual-lotus .lotus-breath-sphere{transition:none!important}}

/* ANEIRA_BREATHING_ELITE_LAYOUT_V3: presentation-only responsive layout for all visual environments.
   Keep the existing canvas, animation/audio state, and settings drawer untouched. */
.breathing-hub .bb-shell{width:min(100%,1180px);max-width:none;margin-inline:auto;padding:clamp(6px,1.2vw,15px) clamp(7px,1.4vw,18px) calc(25px + env(safe-area-inset-bottom,0px))}
.breathing-hub .bb-card-frame{width:100%;padding:3px}
.breathing-hub .bb-sanctuary-card{display:flex;flex-direction:column;align-items:stretch;min-height:0;padding:0 clamp(6px,1.5vw,18px) clamp(12px,1.5vw,20px);overflow:visible}
.breathing-hub .bb-lotus-stage{position:relative;width:100%;height:clamp(430px,64svh,850px)!important;min-height:60svh;max-height:none;flex:0 0 auto;margin:0 auto 7px;overflow:hidden;border-radius:clamp(13px,2vw,23px);background:radial-gradient(ellipse at 50% 44%,rgba(118,49,127,.28),transparent 68%),linear-gradient(145deg,#281038,#431b4b 51%,#200e30)}
.breathing-hub .bb-visual{position:absolute;inset:0;width:100%;height:100%;overflow:hidden;display:flex;align-items:center;justify-content:center}
.breathing-hub .bb-visual-lotus .lotus-stage{position:relative;width:100%;height:100%;min-height:0;display:grid;place-items:center;overflow:hidden}
.breathing-hub .bb-visual-lotus .lotus-cinematic{top:50%;width:100%;height:100%;background-size:cover;background-position:center 52%;filter:saturate(1.14) brightness(1.08) drop-shadow(0 0 25px rgba(253,190,104,.33))}
.breathing-hub .bb-visual-lotus .lotus-breath-sphere{top:50%;width:clamp(205px,64%,455px)!important;max-width:none!important;min-width:0;height:auto;aspect-ratio:1;box-shadow:inset 0 0 29px rgba(255,255,255,.74),inset 0 0 64px rgba(255,250,239,.35),0 0 25px rgba(255,255,255,.94),0 0 85px rgba(255,231,207,.5)!important}
.breathing-hub .bb-visual-orb .bb-orb-core,.breathing-hub .bb-visual-halo .bb-halo-center,.breathing-hub .bb-visual-veil .bb-veil-core{top:50%;width:clamp(205px,59%,420px)!important;max-width:none!important;min-width:0}
.breathing-hub .bb-phase-pill{flex:0 0 auto;align-self:center;max-width:95%;font-size:clamp(1.16rem,2.6vw,1.55rem);line-height:1.3;white-space:normal;text-align:center;padding:10px 18px;margin:6px auto 7px}
.breathing-hub .bb-affirmation-line{display:block;flex:0 0 auto;align-self:center;width:min(100%,850px);max-width:100%;min-height:clamp(100px,13svh,175px);margin:7px auto 12px;padding:clamp(17px,2.8vw,29px) clamp(16px,3.5vw,39px);border-radius:17px;border:1px solid rgba(235,199,139,.47);background:linear-gradient(145deg,rgba(70,25,83,.82),rgba(40,13,54,.83));box-shadow:inset 0 1px rgba(255,232,192,.14),0 8px 25px rgba(12,3,21,.23);color:#fff8ef;font:italic 500 clamp(1.12rem,2.25vw,1.53rem)/1.48 Georgia,'Times New Roman',serif;text-align:center;overflow-wrap:anywhere;text-shadow:0 1px 10px rgba(0,0,0,.27)}
.breathing-hub .bb-cta-row{display:flex;flex-wrap:wrap;justify-content:center;gap:10px;margin:2px auto 13px}
.breathing-hub .bb-btn-primary,.breathing-hub .bb-btn-secondary,.breathing-hub .bb-btn-stop{min-height:44px;padding:9px 18px;font-size:clamp(.96rem,1.6vw,1.09rem)}
.breathing-hub .bb-progress-track{width:min(96%,900px);height:5px;margin:2px auto 14px}
.breathing-hub .bb-dock{position:relative;inset:auto;order:10;align-self:stretch;width:100%;margin:15px 0 0;padding:10px 0 1px;opacity:1;filter:none;border-top:1px solid rgba(231,194,121,.35)}
.breathing-hub .bb-pill-bar{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px}
.breathing-hub .bb-dock-pill{min-height:59px;padding:9px 8px;gap:4px}
.breathing-hub .bb-dock-pill__kicker{font-size:clamp(.81rem,1.6vw,.95rem);line-height:1.24}
.breathing-hub .bb-dock-pill__value{font-size:clamp(.85rem,1.6vw,1.02rem);line-height:1.28}
.breathing-hub .bb-visual-pick{min-height:44px;font-size:clamp(.9rem,1.5vw,1.04rem)}
.breathing-hub .bb-shell.is-focus-mode .bb-dock,.breathing-hub .bb-shell.is-focus-mode .bb-dock:not(.is-drawer-open){opacity:1;filter:none}
@media (min-width:700px) and (max-height:850px){
 .breathing-hub .bb-lotus-stage{height:max(60svh,420px)!important;min-height:60svh}
}
@media (max-width:699px){
 .breathing-hub .bb-shell{padding:6px 6px calc(21px + env(safe-area-inset-bottom,0px))}
 .breathing-hub .bb-sanctuary-card{padding:0 7px 14px}
 .breathing-hub .bb-lotus-stage{height:max(62svh,400px)!important;min-height:60svh;margin-bottom:8px}
 .breathing-hub .bb-visual-lotus .lotus-cinematic{width:100%;height:100%;background-size:cover}
 .breathing-hub .bb-visual-lotus .lotus-breath-sphere{width:clamp(205px,71%,345px)!important}
 .breathing-hub .bb-visual-orb .bb-orb-core,.breathing-hub .bb-visual-halo .bb-halo-center,.breathing-hub .bb-visual-veil .bb-veil-core{width:clamp(205px,66%,320px)!important}
 .breathing-hub .bb-phase-pill{font-size:1.18rem;min-height:40px;margin:7px auto}
 .breathing-hub .bb-affirmation-line{width:100%;min-height:126px;margin:8px 0 12px;padding:21px 16px;font-size:clamp(1.12rem,4.3vw,1.33rem);line-height:1.48}
 .breathing-hub .bb-cta-row{gap:8px;margin-bottom:12px}
 .breathing-hub .bb-dock{margin-top:15px;padding-top:12px}
 .breathing-hub .bb-pill-bar{grid-template-columns:repeat(2,minmax(0,1fr));gap:8px}
 .breathing-hub .bb-dock-pill{min-height:58px;padding:9px 8px;gap:3px}
 .breathing-hub .bb-dock-pill__kicker{font-size:.86rem}
 .breathing-hub .bb-dock-pill__value{font-size:.95rem}
 .breathing-hub .bb-visual-pick{min-height:44px;margin-top:9px}
}
@media (max-width:699px) and (max-height:640px){
 .breathing-hub .bb-lotus-stage{height:max(60svh,350px)!important;min-height:60svh}
 .breathing-hub .bb-affirmation-line{min-height:116px}
}
@media (prefers-reduced-motion:reduce){
 .breathing-hub .bb-visual-lotus .lotus-breath-sphere{transition:none!important}
}

"""

    # Lift the original material *verbatim* from internal breathing's shared
    # /static/public.css. Only geometry is responsive; optical treatment is not
    # re-created, and the page never imports a second animation controller.
    original_sphere_material = next(
        rule for rule in re.findall(
            re.escape(".aneira-breathing .lotus-breath-sphere") + r"\{([^{}]+)\}",
            public_css
        ) if "background:" in rule and "box-shadow:" in rule
    )
    def optical(name: str) -> str:
        m = re.search(r"(?<![\w-])" + re.escape(name) + r":([^;]+)", original_sphere_material)
        assert m, "Missing internal-homepage orb material: " + name
        return name + ":" + m.group(1).replace("!important", "").strip() + "!important;"
    canonical_lighting = "".join(optical(k) for k in
                                  ("background", "border", "box-shadow", "filter", "opacity"))
    # The public source also contains ANEIRA's original ACTIVE white-glass
    # orb material. Use it during breathing; the dormant/base material alone
    # is a transparent ring and caused the rejected hollow-circle result.
    active_selector = ".features .aneira-breathing.aneira-breath-active .lotus-breath-sphere"
    active_matches = re.findall(re.escape(active_selector) + r"\{([^{}]+)\}", public_css)
    assert len(active_matches) == 1, "Canonical active white breathing orb not found"
    active_material = active_matches[0]
    def active_optical(name: str) -> str:
        m = re.search(r"(?<![\w-])" + re.escape(name) + r":([^;]+)", active_material)
        assert m, "Missing active internal orb property: " + name
        value = m.group(1).replace("!important", "").strip()
        # Keep ANEIRA's original active orb material; prevent the idle sphere
        # reverting to the hollow dark ring by setting a luminous floor.
        value = value.replace("var(--breath,0)", "var(--breath-light,.72)")
        return name + ":" + value + "!important;"
    active_white_lighting = "".join(active_optical(k) for k in ("background", "box-shadow"))
    orb_pseudo = []
    for suffix in ("::before", "::after"):
        source_selector = ".aneira-breathing .lotus-breath-sphere" + suffix
        found = re.findall(re.escape(source_selector) + r"\{([^{}]+)\}", public_css)
        assert found, "Missing original internal orb surface " + suffix
        orb_pseudo.append(
            ".breathing-hub .bb-lotus-stage .bb-visual .lotus-breath-sphere"
            + suffix + "{" + found[-1] + "}"
        )
    premium_css = r"""
/* ANEIRA_BREATHING_IMMERSIVE_V4: source-verified member orb + original clean scene artwork */
html:has(body.breathing-hub),body.breathing-hub{background:#1e0c29}
body.breathing-hub{overflow-x:clip;min-height:100svh}
.breathing-hub .bb-topbar{display:grid;grid-template-columns:minmax(0,1fr) auto minmax(0,1fr);align-items:center;gap:9px;padding:clamp(10px,1.6vw,17px) clamp(11px,2.7vw,29px)}
.breathing-hub .bb-title{font:400 clamp(1.08rem,3.4vw,1.85rem)/1.15 Georgia,'Times New Roman',serif;white-space:nowrap;letter-spacing:-.025em;margin:0}
.breathing-hub .bb-nav-link{min-width:0;font-size:clamp(.76rem,1.5vw,.94rem);white-space:nowrap}
.breathing-hub .bb-nav-link--right{justify-self:end}
.breathing-hub .bb-shell{width:100%;max-width:1280px;padding:0 0 calc(24px + env(safe-area-inset-bottom,0px));margin:0 auto}
.breathing-hub .bb-card-frame{padding:0;width:100%;border:none;border-radius:0;background:transparent;box-shadow:none}
.breathing-hub .bb-sanctuary-card{width:100%;padding:0 0 12px;overflow:visible;min-height:0;display:flex;flex-direction:column;align-items:center;border:0;border-radius:0;background:transparent;box-shadow:none}
.breathing-hub .bb-lotus-stage{position:relative;display:block;width:100%;height:clamp(370px,62svh,950px)!important;min-height:60svh;max-height:none;border:0;border-radius:0;overflow:hidden;margin:0 0 12px;background:radial-gradient(ellipse at 50% 45%,rgba(156,69,163,.35),transparent 62%),linear-gradient(160deg,#21102d,#3b1748 57%,#1b0a2d);isolation:isolate;transform:none!important}
.breathing-hub .bb-visual{position:absolute;inset:0;display:grid;place-items:center;width:100%;height:100%;overflow:hidden;isolation:isolate;background:transparent}
.breathing-hub .bb-visual:not(.is-active),.breathing-hub .bb-visual[hidden]{display:none!important}
.breathing-hub .bb-visual::before{content:"";position:absolute;inset:-8%;z-index:0;pointer-events:none;background:radial-gradient(ellipse at 46% 35%,rgba(170,73,160,.28),transparent 63%),linear-gradient(135deg,rgba(36,7,48,.72),rgba(58,16,67,.32));}
.breathing-hub .bb-visual-lotus .lotus-stage{position:relative;display:grid;place-items:center;inset:auto;width:100%;height:100%;overflow:hidden;isolation:isolate}
.breathing-hub .bb-visual-lotus .lotus-stage{--breath:inherit}
.breathing-hub .bb-visual-lotus .lotus-stage::before{content:"";position:absolute;inset:-7%;z-index:0;background:url('/static/aneira_lotus_cinematic_blended.png') center/cover no-repeat;filter:blur(26px) brightness(.5);opacity:.48;transform:scale(1.08)}
.breathing-hub .bb-visual-lotus .lotus-cinematic{position:absolute;inset:0!important;left:0!important;top:0!important;width:100%!important;height:100%!important;transform:none!important;background:url('/static/aneira_lotus_cinematic_blended.png') center/contain no-repeat!important;opacity:1!important;filter:saturate(1.1) drop-shadow(0 0 21px rgba(239,172,101,.36))!important}
.breathing-hub .bb-visual-lotus .lotus-art{opacity:0!important;visibility:hidden}
.breathing-hub .bb-visual-lotus .lotus-halo{opacity:.5}
.breathing-hub .bb-glitter-canvas{position:absolute;inset:0;width:100%;height:100%;z-index:30;pointer-events:none;opacity:.9}
.breathing-hub .bb-visual-orb,.breathing-hub .bb-visual-halo,.breathing-hub .bb-visual-veil{background:radial-gradient(ellipse at 50% 48%,rgba(134,66,145,.34),transparent 65%),linear-gradient(155deg,#28112f,#491a53 45%,#170923)}
.breathing-hub .bb-visual-orb::before,.breathing-hub .bb-visual-halo::before{inset:-12%;background:url('/recovery-studio/sleep-breathing-suite/approved_stage.webp') center/cover no-repeat;opacity:.21;filter:blur(18px) saturate(1.15)}
.breathing-hub .bb-visual-orb::after,.breathing-hub .bb-visual-halo::after{content:none!important;display:none!important}
.breathing-hub .bb-cinematic-art{position:absolute;z-index:2;left:50%;top:48%;width:min(100%,1000px);height:min(82%,560px);transform:translate(-50%,-50%);background-position:center;background-repeat:no-repeat;background-size:contain;pointer-events:none;mask-image:radial-gradient(ellipse 59% 53% at 50% 49%,#000 36%,rgba(0,0,0,.85) 55%,transparent 95%);-webkit-mask-image:radial-gradient(ellipse 59% 53% at 50% 49%,#000 36%,rgba(0,0,0,.85) 55%,transparent 95%)}
.breathing-hub .bb-cinematic-phoenix{background-image:url('/recovery-studio/sleep-breathing-suite/phoenix.webp');filter:drop-shadow(0 0 24px rgba(255,176,86,.5));animation:bb-phoenix-flight 8s ease-in-out infinite alternate}
.breathing-hub .bb-cinematic-butterfly{background:none;filter:drop-shadow(0 0 25px rgba(255,210,162,.53));animation:bb-butterfly-hover 8s ease-in-out infinite alternate}
.breathing-hub .bb-butterfly-wing{position:absolute;inset:0;background:url('/recovery-studio/sleep-breathing-suite/butterfly.webp') center/contain no-repeat;backface-visibility:hidden;transform-style:preserve-3d}
.breathing-hub .bb-butterfly-wing-left{clip-path:inset(0 50% 0 0);transform-origin:50% 50%;animation:bb-wing-left 5s ease-in-out infinite alternate}
.breathing-hub .bb-butterfly-wing-right{clip-path:inset(0 0 0 50%);transform-origin:50% 50%;animation:bb-wing-right 5s ease-in-out infinite alternate}
.breathing-hub .bb-visual-veil::before{content:"";position:absolute;inset:-6%;z-index:0;background:url('/static/images/sleep_scenes/space_obsidian_orbit__mid.webp') center/cover no-repeat;filter:saturate(.85) brightness(.59);opacity:.78}
.breathing-hub .bb-visual-veil::after{content:"";position:absolute;inset:0;z-index:1;background:radial-gradient(ellipse at 48% 62%,rgba(208,140,225,.23),transparent 52%),linear-gradient(180deg,rgba(37,9,48,.17),rgba(29,8,48,.5))}
.breathing-hub .bb-cinematic-moon{position:absolute;z-index:2;top:22%;left:70%;width:clamp(60px,11vmin,160px);aspect-ratio:1;border-radius:50%;background:radial-gradient(circle at 37% 32%,#fffdf2,#ead8d6 46%,#b99dc8 80%,#8d6fa5);box-shadow:0 0 45px rgba(246,225,248,.38),0 0 115px rgba(209,147,247,.35);opacity:.84;animation:bb-moon-glimmer 7s ease-in-out infinite alternate}
.breathing-hub .bb-bubble-ring,.breathing-hub .bb-lotus-halo,.breathing-hub .bb-orb-ring,.breathing-hub .bb-halo-layer,.breathing-hub .bb-orb-core,.breathing-hub .bb-halo-center,.breathing-hub .bb-veil-core{display:none!important}
.breathing-hub .bb-lotus-stage .bb-visual .lotus-breath-sphere{position:absolute!important;z-index:18!important;left:50%!important;top:52%!important;right:auto!important;bottom:auto!important;width:min(72vw,42svh,420px)!important;max-width:none!important;min-width:0!important;height:auto!important;aspect-ratio:1!important;border-radius:50%!important;pointer-events:none;transform:translate(-50%,-50%) scale(calc(.76 + var(--breath,.15)*.24))!important;transform-origin:50% 50%!important;transition:transform .12s linear,filter .12s linear!important}
.breathing-hub .bb-lotus-stage .bb-visual .lotus-breath-sphere::before,.breathing-hub .bb-lotus-stage .bb-visual .lotus-breath-sphere::after{display:block;visibility:visible;pointer-events:none}
.breathing-hub .bb-phase-pill{width:min(calc(100% - 32px),480px);min-height:44px;max-width:100%;padding:8px 16px;margin:8px auto 9px;font-size:clamp(1.11rem,2.5vw,1.38rem)}
.breathing-hub .bb-affirmation-line{display:flex;align-items:center;justify-content:center;width:min(calc(100% - 28px),810px);min-height:66px;max-width:100%;padding:15px clamp(12px,3vw,30px);margin:6px auto 11px;font:italic 500 clamp(1.05rem,2.4vw,1.35rem)/1.45 Georgia,'Times New Roman',serif;text-align:center;overflow-wrap:anywhere;box-shadow:inset 0 1px rgba(255,224,166,.14),0 8px 22px rgba(16,5,24,.16)}
.breathing-hub .bb-cta-row{display:flex;justify-content:center;gap:clamp(6px,1.7vw,14px);width:100%;margin:3px auto 10px;flex-wrap:nowrap}
.breathing-hub .bb-btn-primary,.breathing-hub .bb-btn-secondary,.breathing-hub .bb-btn-stop{flex:0 1 160px;min-width:0;min-height:44px;padding:10px 15px;white-space:nowrap;font-size:clamp(.91rem,2.1vw,1.07rem)}
.breathing-hub .bb-progress-track{width:min(calc(100% - 35px),900px);margin:6px auto 16px}
.breathing-hub .bb-dock{position:relative;width:min(calc(100% - 26px),1000px);margin:8px auto 0;padding:13px 0 0;border-top:1px solid rgba(236,198,119,.34)}
.breathing-hub .bb-pill-bar{grid-template-columns:repeat(4,minmax(0,1fr))}
.breathing-hub .bb-checkin-card{width:min(calc(100% - 26px),800px);margin:12px auto}
@keyframes bb-phoenix-flight{0%{transform:translate(-50%,-49%) scale(.97) rotate(-.5deg);filter:brightness(.95)}100%{transform:translate(-50%,-51%) scale(1.03) rotate(.6deg);filter:brightness(1.15)}}
@keyframes bb-butterfly-hover{0%{transform:translate(-50%,-49%) scale(.98)}100%{transform:translate(-50%,-51%) scale(1.02)}}
@keyframes bb-wing-left{0%{transform:perspective(950px) rotateY(0deg)}100%{transform:perspective(950px) rotateY(9deg)}}
@keyframes bb-wing-right{0%{transform:perspective(950px) rotateY(0deg)}100%{transform:perspective(950px) rotateY(-9deg)}}
@keyframes bb-moon-glimmer{0%{opacity:.8;filter:brightness(.95)}100%{opacity:1;filter:brightness(1.12)}}
@media(max-width:700px){
 .breathing-hub .bb-topbar{padding:12px 10px;gap:5px}
 .breathing-hub .bb-title{font-size:clamp(.98rem,4.5vw,1.45rem)}
 .breathing-hub .bb-nav-link{font-size:clamp(.66rem,2.85vw,.81rem)}
 .breathing-hub .bb-lotus-stage{height:max(60svh,350px)!important;min-height:60svh}
 .breathing-hub .bb-visual-lotus .lotus-cinematic{background-size:contain!important}
 .breathing-hub .bb-lotus-stage .bb-visual .lotus-breath-sphere{width:min(76vw,40svh,345px)!important}
 .breathing-hub .bb-cinematic-art{width:100%;height:70%;top:47%;mask-image:radial-gradient(ellipse 62% 49% at 50% 50%,#000 38%,transparent 94%);-webkit-mask-image:radial-gradient(ellipse 62% 49% at 50% 50%,#000 38%,transparent 94%)}
 .breathing-hub .bb-affirmation-line{min-height:66px;padding:13px 14px;margin:5px auto 10px;font-size:clamp(1.05rem,4.2vw,1.26rem)}
 .breathing-hub .bb-phase-pill{min-height:42px;margin:6px auto 8px}
 .breathing-hub .bb-dock{margin:8px auto 0}
 .breathing-hub .bb-pill-bar{grid-template-columns:repeat(2,minmax(0,1fr));gap:8px}
 .breathing-hub .bb-dock-pill{min-height:54px}
}
@media(min-width:701px) and (max-width:1100px){
 .breathing-hub .bb-lotus-stage{height:max(61svh,480px)!important}
 .breathing-hub .bb-lotus-stage .bb-visual .lotus-breath-sphere{width:min(45vw,41svh,440px)!important}
}
@media(min-width:701px) and (orientation:landscape){
 .breathing-hub .bb-lotus-stage{height:max(60svh,340px)!important}
 .breathing-hub .bb-affirmation-line{min-height:60px;padding:12px 20px}
}
/* Image-coordinate alpha matting: fade original banner borders out of the
   scene, retaining the actual source bird and butterfly pixels unchanged. */
.breathing-hub .bb-cinematic-art{width:min(138%,1060px);height:auto;aspect-ratio:454/160;max-height:85%;background-size:100% 100%;background-position:center;mix-blend-mode:screen;mask-image:radial-gradient(ellipse 44% 44% at 50% 50%,#000 40%,rgba(0,0,0,.86) 55%,transparent 99%);-webkit-mask-image:radial-gradient(ellipse 44% 44% at 50% 50%,#000 40%,rgba(0,0,0,.86) 55%,transparent 99%)}
.breathing-hub .bb-cinematic-butterfly{aspect-ratio:472/160}
.breathing-hub .bb-butterfly-wing{background-size:100% 100%}
.breathing-hub .bb-visual-orb::before,.breathing-hub .bb-visual-halo::before{background:radial-gradient(ellipse at 50% 55%,rgba(186,90,144,.34),transparent 70%),url('/static/images/sleep_scenes/space_obsidian_orbit__mid.webp') center/cover no-repeat;opacity:.61;filter:blur(15px) saturate(1.17)}
.breathing-hub .bb-visual-veil::before{filter:saturate(1.12) brightness(.78);opacity:.9}
.breathing-hub .bb-cinematic-moon{background:radial-gradient(circle at 35% 27%,rgba(255,255,255,.86),transparent 12%),radial-gradient(circle at 68% 55%,rgba(161,135,178,.27),transparent 25%),radial-gradient(circle at 41% 73%,rgba(194,172,200,.23),transparent 22%),radial-gradient(circle at 37% 32%,#fffdf2,#eadcdb 45%,#bda0c9 80%,#836a9c);box-shadow:inset -10px -9px 15px rgba(98,68,126,.25),0 0 45px rgba(246,225,248,.49),0 0 135px rgba(209,147,247,.37)}
/* Original layered celestial assets and slow-moving stars enrich the Moonlight
   visual without introducing external or newly generated artwork. */
.breathing-hub .bb-visual-veil::before{background:url('/static/images/sleep_scenes/space_obsidian_orbit__near.webp') center/cover no-repeat,url('/static/images/sleep_scenes/space_obsidian_orbit__mid.webp') center/cover no-repeat,url('/static/images/sleep_scenes/space_obsidian_orbit__depth.webp') center/cover no-repeat;opacity:.95;filter:saturate(1.17) brightness(.88);animation:bb-celestial-drift 28s ease-in-out infinite alternate}
.breathing-hub .bb-visual-veil::after{background:radial-gradient(circle at 13% 22%,rgba(255,236,171,.8) 0 1.5px,transparent 3px),radial-gradient(circle at 76% 43%,rgba(255,237,190,.79) 0 1.2px,transparent 3.5px),radial-gradient(circle at 58% 19%,rgba(255,251,236,.75) 0 1.4px,transparent 3px),radial-gradient(circle at 25% 78%,rgba(237,195,255,.68) 0 1.3px,transparent 3px),radial-gradient(circle at 85% 76%,rgba(255,232,191,.8) 0 1.6px,transparent 4px),radial-gradient(ellipse at 48% 62%,rgba(211,137,227,.22),transparent 65%),linear-gradient(180deg,rgba(37,9,48,.1),rgba(29,8,48,.3));animation:bb-celestial-glitter 14s ease-in-out infinite alternate}
@keyframes bb-celestial-drift{from{transform:translate3d(-1.5%,-1%,0) scale(1.05)}to{transform:translate3d(1.5%,1%,0) scale(1.12)}}
@keyframes bb-celestial-glitter{from{opacity:.58;transform:translateY(0)}to{opacity:1;transform:translateY(-7px)}}
@media(prefers-reduced-motion:reduce){
 .breathing-hub .bb-cinematic-phoenix,.breathing-hub .bb-cinematic-butterfly,.breathing-hub .bb-butterfly-wing,.breathing-hub .bb-cinematic-moon,.breathing-hub .bb-visual-veil::before,.breathing-hub .bb-visual-veil::after{animation:none}
}
"""
    css += "\n" + "\n".join(sphere_rules) + "\n" + luxury_css + "\n" + restored_css
    css += "\n" + "\n".join(orb_pseudo) + "\n" + premium_css + (
        "\n.breathing-hub .bb-lotus-stage .bb-visual .lotus-breath-sphere{" +
        canonical_lighting + "}\n" +
        ".breathing-hub .bb-lotus-stage .bb-visual .lotus-breath-sphere{" +
        active_white_lighting + "}\n"
    )

    # DEC 15 premium vault visual repair: retain original breathing mechanics.
    # Remove the unwanted scene moon: the luminous breathing orb IS the moon.
    # The two discontinued scene options are hidden, not deleted from persisted
    # preference schemas, so historical member preferences remain compatible.
    vault_css = r"""
/* ANEIRA_BREATHING_VAULT_V5: dimensional plum / antique-gold finish */
.breathing-hub .bb-cinematic-moon{display:none!important}
.breathing-hub .bb-visual-veil::before{
 background:radial-gradient(ellipse at 48% 46%,rgba(124,56,153,.36),transparent 63%),
 url('/static/images/sleep_scenes/space_obsidian_orbit__near.webp') center/cover no-repeat,
 url('/static/images/sleep_scenes/space_obsidian_orbit__mid.webp') center/cover no-repeat,
 url('/static/images/sleep_scenes/space_obsidian_orbit__depth.webp') center/cover no-repeat!important;
}
.breathing-hub .bb-visual-veil::after{
 background:radial-gradient(circle at 9% 17%,#fff3c9 0 1px,transparent 3px),
 radial-gradient(circle at 84% 23%,#ffda96 0 1.4px,transparent 3px),
 radial-gradient(circle at 64% 76%,#fff6e0 0 1.1px,transparent 3px),
 radial-gradient(circle at 18% 82%,#f9cfff 0 1.3px,transparent 3px),
 radial-gradient(circle at 73% 9%,#ffe4a4 0 1px,transparent 3px),
 radial-gradient(ellipse at 50% 52%,rgba(255,203,123,.12),transparent 66%)!important;
 animation:bb-celestial-glitter 6s ease-in-out infinite alternate!important;
}
.breathing-hub .bb-visual-veil .bb-shared-orb{
 width:min(76vw,44svh,430px)!important;
 box-shadow:inset -12px -18px 45px rgba(168,110,170,.17),inset 13px 18px 28px rgba(255,255,255,.55),0 0 25px 9px rgba(255,244,213,.7),0 0 90px 24px rgba(238,166,232,.42)!important;
}
.breathing-hub .bb-lotus-stage::after{content:none!important;display:none!important}
.breathing-hub .bb-lotus-stage{border:0!important;outline:0!important;box-shadow:none!important}
.breathing-hub .bb-visual-lotus::after,.breathing-hub .bb-visual-veil::selection{background:transparent}
.breathing-hub .bb-visual[data-visual="celestial_orb"],
.breathing-hub .bb-visual[data-visual="aura_halo"]{display:none!important}
.breathing-hub .bb-visual-pick[data-visual="celestial_orb"],
.breathing-hub .bb-visual-pick[data-visual="aura_halo"],
.breathing-hub [data-visual-choice="celestial_orb"],
.breathing-hub [data-visual-choice="aura_halo"]{display:none!important}
.breathing-hub .bb-phase-pill,
.breathing-hub .bb-affirmation-line,
.breathing-hub .bb-dock-pill,
.breathing-hub .bb-visual-pick,
.breathing-hub .bb-btn-primary,
.breathing-hub .bb-btn-secondary,
.breathing-hub .bb-btn-stop{
 border:1.5px solid #d7a74f!important;
 background:linear-gradient(154deg,rgba(125,64,130,.94) 0%,rgba(75,28,90,.98) 28%,#32123f 62%,#1d092c 100%)!important;
 color:#fff2d4!important;
 box-shadow:inset 0 2px 1px rgba(255,240,190,.42),inset 0 -5px 12px rgba(10,1,23,.56),0 2px 0 #8d592d,0 8px 18px rgba(10,0,22,.4),0 0 17px rgba(232,173,80,.15)!important;
 text-shadow:0 1px 1px rgba(0,0,0,.36),0 0 10px rgba(255,218,151,.2)!important;
}
.breathing-hub .bb-btn-primary{
 background:linear-gradient(180deg,#fff2bb 0%,#edc770 24%,#bd822e 78%,#f0ca70 100%)!important;
 color:#371435!important;
 text-shadow:0 1px rgba(255,250,220,.4)!important;
}
.breathing-hub .bb-phase-pill{font-weight:600;letter-spacing:.02em}
.breathing-hub .bb-affirmation-line{
 font-weight:500;min-height:68px;max-height:none;
 padding:15px clamp(16px,4vw,32px);
 background:linear-gradient(145deg,#5e286b,#371342 65%,#240e32)!important;
}
.breathing-hub .bb-dock-pill{font-weight:600;line-height:1.35}
.breathing-hub .bb-visual-pick{font-weight:600}
.breathing-hub .bb-cta-row{padding:0 10px;gap:10px}
.breathing-hub .bb-btn-primary,.breathing-hub .bb-btn-secondary,.breathing-hub .bb-btn-stop{border-radius:999px}
.breathing-hub .bb-lotus-stage .bb-visual-lotus .lotus-cinematic{
 filter:saturate(1.3) contrast(1.12) brightness(1.13) drop-shadow(0 0 28px rgba(255,190,85,.48))!important;
}
@media(max-width:600px){
 .breathing-hub .bb-cta-row{gap:7px;padding:0 5px}
 .breathing-hub .bb-btn-primary,.breathing-hub .bb-btn-secondary,.breathing-hub .bb-btn-stop{padding:10px 7px!important}
 .breathing-hub .bb-phase-pill,.breathing-hub .bb-affirmation-line{border-radius:24px}
}
@media(prefers-reduced-motion:reduce){.breathing-hub .bb-visual-veil::after{animation:none!important}}
"""
    css += "\n" + vault_css

    # Live screenshot correction: eliminate the horizontal particle seam and\n    # redundant sound tile, and restore a readable dimensional orb.\n    screenshot_css = r"""\n/* ANEIRA_BREATHING_SCREENSHOT_FIX_V6 */\n.breathing-hub #bbGlitterCanvas{display:none!important}\n.breathing-hub .bb-lotus-stage{overflow:hidden!important;background:#24102f!important}\n.breathing-hub .bb-lotus-stage .bb-visual{overflow:hidden!important}\n.breathing-hub .bb-lotus-stage .lotus-breath-sphere,\n.breathing-hub .bb-lotus-stage .bb-shared-orb{\n background:radial-gradient(circle at 32% 24%,rgba(255,255,255,.72),rgba(255,249,235,.38) 34%,rgba(235,207,239,.24) 64%,rgba(190,145,202,.19) 100%)!important;\n filter:none!important;opacity:.86!important;\n box-shadow:inset 0 0 24px rgba(255,255,255,.55),inset -18px -20px 40px rgba(94,42,104,.2),0 0 36px rgba(255,231,204,.35)!important;\n}\n.breathing-hub .bb-lotus-stage .lotus-breath-sphere::before,\n.breathing-hub .bb-lotus-stage .lotus-breath-sphere::after{opacity:.18!important;filter:none!important}\n.breathing-hub .bb-dock{border-top:0!important}\n.breathing-hub .bb-dock-pill[hidden],.breathing-hub .bb-visual-pick[hidden]{display:none!important}\n.breathing-hub .bb-visual-lotus .lotus-cinematic{filter:saturate(1.12) contrast(1.05) brightness(.88)!important}\n@media(max-width:700px){\n .breathing-hub .bb-lotus-stage{height:52svh!important;min-height:320px!important;max-height:480px!important}\n .breathing-hub .bb-lotus-stage .bb-visual .lotus-breath-sphere{width:min(69vw,34svh,300px)!important}\n .breathing-hub .bb-cta-row{margin-bottom:5px!important}\n .breathing-hub .bb-dock{padding-top:5px!important}\n}\n"""\n    css += "\\n" + screenshot_css\n\n    # Final visual selector correction: remove rejected options from the actual\n    # modal by their visible labels, not assumed data attributes.\n    html += "" if False else ""\n    css += r"""\n/* ANEIRA_LOTUS_SCENE_V7 */\n.breathing-hub .bb-visual-lotus .lotus-cinematic{\n width:100%!important;height:100%!important;max-width:none!important;\n background-size:cover!important;background-position:center!important;\n border-radius:0!important;filter:saturate(1.3) contrast(1.06)!important;\n}\n.breathing-hub .bb-visual-lotus .lotus-stage{width:100%!important;height:100%!important;overflow:hidden!important}\n.breathing-hub .bb-visual-lotus .lotus-breath-sphere{\n width:min(56vw,29svh,245px)!important;max-width:245px!important;\n height:auto!important;aspect-ratio:1!important;\n top:50%!important;left:50%!important;\n background:radial-gradient(circle at 30% 22%,rgba(255,255,255,.57),rgba(248,233,246,.26) 47%,rgba(222,182,225,.16) 100%)!important;\n opacity:.79!important;filter:none!important;\n box-shadow:inset 0 0 20px rgba(255,255,255,.42),0 0 34px rgba(255,233,211,.28)!important;\n}\n.breathing-hub .bb-visual-lotus .lotus-breath-sphere::before,\n.breathing-hub .bb-visual-lotus .lotus-breath-sphere::after{opacity:.12!important}\n"""\n\n    # Isolate the horizontal seam to the scene artwork layers, not the orb.\n    css += r"""\n/* ANEIRA_HORIZONTAL_SEAM_REMOVAL_V8 */\n.breathing-hub .bb-glitter-canvas,\n.breathing-hub #bbGlitterCanvas{visibility:hidden!important;display:none!important}\n.breathing-hub .bb-visual-lotus .lotus-cinematic{\n -webkit-mask-image:linear-gradient(to bottom,#000 0%,#000 54%,transparent 55.2%,transparent 56.2%,#000 57.4%,#000 100%)!important;\n mask-image:linear-gradient(to bottom,#000 0%,#000 54%,transparent 55.2%,transparent 56.2%,#000 57.4%,#000 100%)!important;\n}\n.breathing-hub .bb-visual-veil::before{\n -webkit-mask-image:linear-gradient(to bottom,#000 0%,#000 54%,transparent 55.2%,transparent 56.2%,#000 57.4%,#000 100%)!important;\n mask-image:linear-gradient(to bottom,#000 0%,#000 54%,transparent 55.2%,transparent 56.2%,#000 57.4%,#000 100%)!important;\n}\n"""\n\n    # Feed the EXISTING breathing state to the ORIGINAL copied lotus animation,
    # rather than installing the homepage's competing audio/timing controller.
    state_anchor = "s.expand=Math.min(1,Math.max(0,x));"
    assert js.count(state_anchor) == 1, "Upgraded breathing state controller anchor changed"
    extension = r"""
  // Exact homepage cinematic visual: synchronize its existing orb and petals.
  const homeLotus=$('bbLotusStage').querySelector('.bb-visual-lotus');
  if(homeLotus){
   homeLotus.style.setProperty('--breath',s.expand.toFixed(4));
   const innerLotusStage=homeLotus.querySelector('.lotus-stage');
   if(innerLotusStage)innerLotusStage.style.setProperty('--breath',s.expand.toFixed(4));
   for(const petal of homeLotus.querySelectorAll('.lotus-petal')){
    const a=parseFloat(petal.style.getPropertyValue('--angle'))||0;
    const o=parseFloat(petal.style.getPropertyValue('--open'))||0;
    petal.style.transform='rotate('+((a+o)*s.expand).toFixed(3)+'deg) scaleX('+(0.32+0.68*s.expand).toFixed(3)+') scaleY('+(0.88+0.12*s.expand).toFixed(3)+')';
   }
  }
"""
    js = js.replace(state_anchor, state_anchor + extension, 1)

    # Share the exact source orb expansion across all four visual environments.
    assert js.count("stage=$('bbSanctuaryCard')") == 1
    js = js.replace("stage=$('bbSanctuaryCard')", "stage=$('bbLotusStage')", 1)
    js = js.replace("stage.style.setProperty('--breath-scale',", "stage.style.setProperty('--breath-scale',", 1)
    sync_anchor = "s.expand=Math.min(1,Math.max(0,x));"
    assert js.count(sync_anchor) == 1
    js = js.replace(sync_anchor,
        sync_anchor + "\n  stage.style.setProperty('--breath',s.expand.toFixed(4));" +
        "\n  stage.style.setProperty('--breath-light',(.72+s.expand*.28).toFixed(4));", 1)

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
    assert js.count("function setVisual(visual){") == 1
    js = js.replace("function setVisual(visual){",
        "Object.assign(VISUAL_LABELS,{golden_lotus:'Golden Lotus',celestial_orb:'Moonlit Phoenix',aura_halo:'Butterfly Glow',starlight_veil:'Moonlight'});\nfunction setVisual(visual){", 1)
    for original, replacement in {
        "Original luminous gold-and-magenta lotus over reflective water.": "The original ANEIRA homepage lotus, white breathing orb and rising glimmers.",
        "Iridescent celestial light sphere and gold shimmer rings.": "Moonlit Phoenix, golden fire embers and the white shimmering breathing orb.",
        "Concentric liquid-gold and luminous violet rings.": "Original butterfly artwork, soft glimmers and the white breathing orb.",
        "Royal-violet aurora with floating golden stardust.": "Moonlight, floating stardust and the white breathing orb.",
    }.items():
        assert js.count(original) == 1, "Original visual description changed"
        js = js.replace(original, replacement, 1)
    # Improve the existing animated particles, rather than adding a competing loop.
    assert js.count("particles=Array.from({length:48}") == 1
    js = js.replace("particles=Array.from({length:48}", "particles=Array.from({length:88}", 1)
    drift = "const drift=phase==='exhale'||phase==='hold_empty'?1:phase==='hold_full'?0:-1;"
    assert js.count(drift) == 1
    js = js.replace(drift,
        "const drift=$('bbLotusStage').dataset.visual==='celestial_orb'?-1:(phase==='exhale'||phase==='hold_empty'?1:phase==='hold_full'?0:-1);",1)
    assert js.count("cx.beginPath();cx.arc(p.x,p.y,1.05,0,Math.PI*2);") == 1
    js = js.replace("cx.beginPath();cx.arc(p.x,p.y,1.05,0,Math.PI*2);",
        "cx.beginPath();cx.arc(p.x,p.y,p.g?1.2:1.05,0,Math.PI*2);",1)
    fill = re.compile(r"cx\.fillStyle=p\.g\?[^\n]+;")
    assert len(fill.findall(js)) == 1
    js = fill.sub(
        "const phoenix=$('bbLotusStage').dataset.visual==='celestial_orb';\n"
        "   cx.shadowBlur=p.g?10:7;cx.shadowColor=phoenix?'#ffac56':'#ffe3ad';\n"
        "   cx.fillStyle=phoenix?(p.g?'rgba(255,172,75,'+intensity+')':'rgba(255,230,172,'+(intensity*.9)+')')"
        ":(p.g?'rgba(255,233,170,'+intensity+')':'rgba(255,248,227,'+(intensity*.85)+')');",js,count=1)
    assert js.count("cx.fill();") == 1
    js = js.replace("cx.fill();", "cx.fill();cx.shadowBlur=0;",1)
    assert all(x in js for x in ("audio.startSessionAudio()", "audio.stopSessionAudio()", "requestAnimationFrame(tick)", "phaseCuesEnabled:false"))

    # Keep the old IDs compatible, but do not offer the rejected visuals.
    visual_fn = "function setVisual(visual){"
    assert js.count(visual_fn) == 1
    js = js.replace(visual_fn,
        "function setVisual(visual){if(visual==='celestial_orb'||visual==='aura_halo')visual='starlight_veil';",1)
    # Remove redundant summary by content, regardless of actual tile class.\n    js += r"""\n;(function(){\n function removeSoundSummary(){\n  document.querySelectorAll('.bb-dock button,.bb-dock .bb-dock-pill,.bb-dock [class*="pill"],.bb-pill-bar > *').forEach(function(el){\n   if(/^\\s*Soundscape\\s*(?:Chimes|\\n|$)/i.test((el.innerText||el.textContent||'').trim())){el.hidden=true;el.style.setProperty('display','none','important');}\n  });\n }\n if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',removeSoundSummary,{once:true});else removeSoundSummary();\n new MutationObserver(removeSoundSummary).observe(document.documentElement,{subtree:true,childList:true});\n})();\n"""\n    # Actual choice dialog is generated dynamically: remove rejected rows on each open.\n    js += r"""\n;(function(){\n function pruneVisualChoices(){\n  document.querySelectorAll('button,[role="option"],[role="button"]').forEach(function(el){\n   const t=(el.innerText||el.textContent||'').trim();\n   if(/^(?:Moonlit Phoenix|Butterfly Glow)(?:\\s|$)/i.test(t)){\n    el.hidden=true;el.style.setProperty('display','none','important');\n   }\n  });\n }\n if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',pruneVisualChoices,{once:true});else pruneVisualChoices();\n new MutationObserver(pruneVisualChoices).observe(document.body||document.documentElement,{childList:true,subtree:true});\n})();\n"""\n    # Remove the Chimes summary tile only. Audio selection and mixer are
    # intentionally left in the existing Sound control.
    js += r"""
;(function(){
 function cleanBreathingTiles(){
  document.querySelectorAll('.bb-dock-pill').forEach(function(tile){
   if(/^\s*Soundscape\b/i.test(tile.textContent||''))tile.hidden=true;
  });
  document.querySelectorAll('.bb-visual-pick,[data-visual-choice]').forEach(function(tile){
   const id=tile.dataset.visual||tile.dataset.visualChoice;
   if(id==='celestial_orb'||id==='aura_halo')tile.hidden=true;
  });
 }
 if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',cleanBreathingTiles,{once:true});
 else cleanBreathingTiles();
})();
"""

    js = "/* " + MARKER + " */\n" + js

    # Validate transformed sources before replacing any of the three files.
    assert html.count('id="bbBreatheBtn"') == 1
    assert html.count('id="bbVisualPick"') == 1
    assert html.count('class="lotus-breath-sphere"') == 1
    assert html.count("aneira_lotus_cinematic_blended.png") == 0  # now referenced by CSS
    assert js.count("homeLotus.style.setProperty('--breath'") == 1
    assert "space_obsidian_orbit__mid.webp" in css
    assert "lotus-breath-sphere::after" in css

    assert "ANEIRA_BREATHING_IMMERSIVE_V4" in css
    assert "ANEIRA_BREATHING_VAULT_V5" in css
    assert ".bb-cinematic-moon{display:none!important}" in css
    assert "cleanBreathingTiles" in js
    assert "active_white_lighting" not in css
    assert "rgba(255,255,255,calc(.45 + var(--breath-light,.72)*.48))" in css
    assert "/recovery-studio/sleep-breathing-suite/phoenix.webp" in css
    assert "/recovery-studio/sleep-breathing-suite/butterfly.webp" in css
    assert "bb-cinematic-butterfly" in html and "bb-cinematic-phoenix" in html
    assert "mix-blend-mode:screen" in css and "Image-coordinate alpha matting" in css
    assert html.count('class="lotus-breath-sphere bb-shared-orb"') == 3
    assert html.index('id="bbGlitterCanvas"') > html.index('id="bbLotusStage"')
    assert "stage=$('bbLotusStage')" in js and "audio.startSessionAudio()" in js
    assert "stage.style.setProperty('--breath',s.expand.toFixed(4))" in js
    assert "stage.style.setProperty('--breath-light',(.72+s.expand*.28).toFixed(4))" in js
    assert "innerLotusStage.style.setProperty('--breath',s.expand.toFixed(4))" in js

    # ANEIRA_SCENE_RASTER_SOURCE_REMOVAL_V9:
    # The horizontal golden horizon is rendered *inside scenic raster layers*.
    # Hiding the glitter canvas or masking a horizontal strip cannot remove
    # those pixels. Delete all scene-raster background declarations at source,
    # restoring the ORIGINAL homepage vector lotus already copied into HTML.
    scene_rasters = re.compile(
        r"background(?:-image)?\s*:\s*[^;{}]*(?:"
        r"aneira_lotus_cinematic_blended\.png|"
        r"space_obsidian_orbit__|sleep-breathing-suite/"
        r")[^;{}]*(?:;|(?=\}))",
        re.IGNORECASE,
    )
    css, scrubbed_scene_backgrounds = scene_rasters.subn(
        "background:none!important;", css
    )
    assert scrubbed_scene_backgrounds >= 5, (
        "Unexpected breathing artwork CSS structure: raster removal incomplete",
        scrubbed_scene_backgrounds,
    )
    # Complete the source-raster scrub when malformed legacy declarations lack
    # a semicolon or closing brace. This removes pixels, not visual layers.
    remaining_scene_rasters = re.compile(
        r"background(?:-image)?\\s*:[^;{}]*(?:"
        r"aneira_lotus_cinematic_blended\\.png|space_obsidian_orbit__"
        r")[^;{}]*", re.IGNORECASE,
    )
    css, additional_scene_backgrounds = remaining_scene_rasters.subn(
        "background:none!important;", css
    )
    assert not re.search(
        r"background(?:-image)?\s*:[^;{}]*(?:"
        r"aneira_lotus_cinematic_blended\.png|space_obsidian_orbit__"
        r")",
        css, re.IGNORECASE,
    ), "A source raster with the horizontal seam is still active"

    # One clean scene implementation, no horizontal masking. The lotus is the
    # vector artwork copied from the existing homepage, NOT a new illustration.
    css += r"""
/* ANEIRA_SCENE_RASTER_SOURCE_REMOVAL_V9 */
.breathing-hub .bb-lotus-stage{
    background:
      radial-gradient(ellipse 66% 61% at 50% 45%,rgba(119,49,119,.4),transparent 80%),
      radial-gradient(ellipse 65% 55% at 17% 24%,rgba(117,56,153,.29),transparent 84%),
      linear-gradient(165deg,#190a28 0%,#32123e 46%,#1b092d 100%)!important;
    overflow:hidden!important;border:0!important;box-shadow:none!important;
}
.breathing-hub .bb-visual-lotus,
.breathing-hub .bb-visual-veil{
    background:transparent!important;
}
.breathing-hub .bb-visual-lotus .lotus-cinematic,
.breathing-hub .bb-cinematic-art{
    background-image:none!important;
    display:none!important;
}
.breathing-hub .bb-visual-lotus .lotus-stage{
    position:relative!important;width:100%!important;height:100%!important;
    display:grid!important;place-items:center!important;
    overflow:hidden!important;isolation:isolate;
}
.breathing-hub .bb-visual-lotus .lotus-stage::before{
    background:
      radial-gradient(circle at 12% 20%,rgba(255,228,176,.78) 0 1px,transparent 2.5px),
      radial-gradient(circle at 84% 26%,rgba(250,222,170,.65) 0 1px,transparent 3px),
      radial-gradient(circle at 72% 76%,rgba(255,220,155,.72) 0 1.2px,transparent 3px),
      radial-gradient(circle at 24% 71%,rgba(241,203,255,.68) 0 1px,transparent 3px),
      radial-gradient(ellipse 53% 41% at 50% 54%,rgba(202,116,162,.27),transparent 90%)!important;
    opacity:1!important;filter:none!important;
    inset:0!important;transform:none!important;
    animation:bb-clean-glimmer 7s ease-in-out infinite alternate;
}
.breathing-hub .bb-visual-lotus .lotus-art{
    display:block!important;visibility:visible!important;opacity:.94!important;
    position:relative!important;z-index:5!important;
    width:min(100%,660px)!important;height:90%!important;
    max-width:none!important;max-height:610px!important;
    overflow:visible!important;
    mix-blend-mode:screen!important;
    filter:drop-shadow(0 0 18px rgba(251,184,99,.38))!important;
    transform:none!important;
}
.breathing-hub .bb-visual-lotus .lotus-halo{
    display:block!important;opacity:.66!important;
}
.breathing-hub .bb-visual-veil::before{
    content:"";position:absolute;inset:0;z-index:0;opacity:1!important;
    background:
      radial-gradient(circle at 8% 17%,rgba(255,225,175,.7) 0 1px,transparent 3px),
      radial-gradient(circle at 89% 28%,rgba(255,239,198,.76) 0 1px,transparent 3px),
      radial-gradient(circle at 68% 80%,rgba(250,206,255,.63) 0 1.5px,transparent 4px),
      radial-gradient(circle at 27% 66%,rgba(255,223,164,.67) 0 1px,transparent 3px),
      radial-gradient(ellipse at 23% 22%,rgba(108,94,175,.36),transparent 54%),
      radial-gradient(ellipse at 78% 62%,rgba(135,56,145,.32),transparent 65%),
      linear-gradient(168deg,#110d29,#2b123f 53%,#180b2b)!important;
    filter:none!important;transform:none!important;
    mask-image:none!important;-webkit-mask-image:none!important;
    animation:none!important;
}
.breathing-hub .bb-visual-veil::after{
    background:
      radial-gradient(circle at 17% 33%,rgba(255,227,175,.94) 0 1px,transparent 3px),
      radial-gradient(circle at 76% 14%,rgba(255,236,204,.74) 0 1px,transparent 3px),
      radial-gradient(circle at 65% 66%,rgba(245,203,255,.8) 0 1.2px,transparent 3px),
      radial-gradient(circle at 29% 86%,rgba(255,214,158,.7) 0 1px,transparent 3px)!important;
    filter:none!important;transform:none!important;
    animation:bb-clean-glimmer 9s ease-in-out infinite alternate!important;
}
.breathing-hub .bb-lotus-stage .bb-visual .lotus-breath-sphere{
    top:52%!important;left:50%!important;
    width:min(58vw,32svh,290px)!important;max-width:290px!important;
    opacity:.84!important;filter:none!important;
    transform:translate(-50%,-50%) scale(calc(.89 + var(--breath,.15)*.13))!important;
    background:radial-gradient(circle at 33% 24%,rgba(255,255,255,.5),
          rgba(246,227,244,.27) 44%,rgba(196,148,213,.19) 100%)!important;
    box-shadow:inset 0 0 28px rgba(255,255,255,.48),
      inset -10px -15px 32px rgba(105,52,134,.18),
      0 0 26px rgba(249,231,225,.32)!important;
}
.breathing-hub .bb-lotus-stage .lotus-breath-sphere::before,
.breathing-hub .bb-lotus-stage .lotus-breath-sphere::after{
    opacity:.17!important;
}
.breathing-hub #bbGlitterCanvas{display:none!important}
@keyframes bb-clean-glimmer{from{opacity:.43}to{opacity:.9}}
@media(max-width:700px){
  .breathing-hub .bb-lotus-stage{min-height:340px!important;height:52svh!important}
  .breathing-hub .bb-visual-lotus .lotus-art{
      width:96%!important;height:93%!important;
  }
}
@media(prefers-reduced-motion:reduce){
  .breathing-hub .bb-visual-lotus .lotus-stage::before,
  .breathing-hub .bb-visual-veil::after{animation:none!important}
}
"""
    assert "ANEIRA_SCENE_RASTER_SOURCE_REMOVAL_V9" in css
    assert html.count('class="lotus-art"') == 1 or '<svg class="lotus-art"' in html
    assert ".bb-visual-lotus .lotus-art{" in css
    assert "bb-clean-glimmer" in css

    template.write_text(html, encoding="utf-8")
    styles.write_text(css, encoding="utf-8")
    controller.write_text(js, encoding="utf-8")
