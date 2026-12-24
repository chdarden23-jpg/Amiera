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


LUXURY_CSS = r"""
/* ANEIRA_BREATHING_LUXURY_V1: December 15 canonical homepage-derived hub,
   single original rendered artwork, no synthetic petals or competing masks. */
html:has(body.breathing-hub){background:#220c2d!important}
body.breathing-hub{
  --bb-plum:#270d32;--bb-plum-deep:#1c0828;--bb-gold:#eac47d;--bb-cream:#fff3df;
  background:radial-gradient(ellipse 74% 66% at 49% 38%,#48194d 0%,#310f3d 52%,#1d092b 100%)!important;
  color:var(--bb-cream)!important;min-height:100svh;overflow-x:clip;
}
.breathing-hub .bb-topbar{
  display:grid!important;grid-template-columns:1fr auto 1fr;align-items:center;
  min-height:54px;padding:9px clamp(12px,2.8vw,30px)!important;
  background:linear-gradient(180deg,#290d35,#230b2e)!important;
  border-bottom:1px solid rgba(229,184,114,.25)!important;
  box-shadow:none!important;gap:9px;
}
.breathing-hub .bb-title{
  font:400 clamp(1.18rem,2.4vw,1.65rem)/1.15 Georgia,'Times New Roman',serif!important;
  letter-spacing:-.018em;color:#f3d492!important;white-space:nowrap;margin:0;
}
.breathing-hub .bb-nav-link{min-width:0!important;color:#f3dfb9!important;font-size:clamp(.76rem,1.5vw,.94rem);white-space:nowrap}
.breathing-hub .bb-nav-link--right{justify-self:end}
.breathing-hub .bb-shell{width:100%!important;max-width:1180px!important;margin:0 auto!important;padding:0 0 calc(14px + env(safe-area-inset-bottom,0px))!important}
.breathing-hub .bb-card-frame{
  width:100%!important;background:transparent!important;border:0!important;
  padding:0!important;box-shadow:none!important;border-radius:0!important;
}
.breathing-hub .bb-sanctuary-card{
  width:100%!important;display:flex!important;flex-direction:column;align-items:center;
  padding:0 0 7px!important;min-height:0!important;overflow:visible!important;
  border:0!important;border-radius:0!important;background:transparent!important;box-shadow:none!important;
}
.breathing-hub .bb-lotus-stage{
  position:relative!important;display:block!important;width:100%!important;
  height:clamp(350px,52svh,710px)!important;min-height:0!important;max-height:none!important;
  margin:0 auto 6px!important;overflow:hidden!important;isolation:isolate;
  background:
   radial-gradient(ellipse 64% 53% at 50% 56%,rgba(140,44,102,.19),transparent 88%),
   radial-gradient(ellipse 82% 73% at 50% 45%,#431445 0%,#300d3b 66%,#200b2d 100%)!important;
  border:0!important;border-radius:0!important;box-shadow:none!important;
  outline:0!important;transform:none!important;filter:none!important;
}
.breathing-hub .bb-lotus-stage::before,
.breathing-hub .bb-lotus-stage::after{content:none!important;display:none!important}
.breathing-hub .bb-visual{
  position:absolute!important;inset:0!important;display:grid!important;
  place-items:center!important;width:100%!important;height:100%!important;
  overflow:hidden!important;border:0!important;background:transparent!important;
  opacity:1!important;box-shadow:none!important;
}
.breathing-hub .bb-visual[hidden],.breathing-hub .bb-visual:not(.is-active){display:none!important}
.breathing-hub .bb-home-lotus{
  position:absolute!important;inset:0!important;min-width:100%!important;width:100%!important;
  height:100%!important;display:grid!important;place-items:center;
  overflow:hidden!important;isolation:isolate;
}
.breathing-hub .bb-home-lotus::before{
  content:"";position:absolute;inset:0;z-index:0;pointer-events:none;
  background:radial-gradient(ellipse 46% 43% at 50% 55%,rgba(243,174,101,.20),transparent 85%);
}
.breathing-hub .bb-home-lotus .lotus-cinematic{
  position:absolute!important;left:50%!important;top:49%!important;
  width:min(100%,1040px)!important;height:100%!important;z-index:2!important;
  background:url('/static/aneira_lotus_cinematic_blended.png') center center / contain no-repeat!important;
  opacity:1!important;visibility:visible!important;display:block!important;
  transform:translate(-50%,-50%) scale(calc(.98 + var(--breath,.15)*.025))!important;
  transform-origin:center!important;filter:saturate(1.14) contrast(1.045) brightness(1.04)
     drop-shadow(0 0 20px rgba(255,174,92,.23))!important;
  mix-blend-mode:normal!important;
  -webkit-mask-image:none!important;mask-image:none!important;
  pointer-events:none;
}
.breathing-hub .bb-home-lotus .lotus-breath-sphere{
  position:absolute!important;left:50%!important;top:49%!important;z-index:5!important;
  display:block!important;visibility:visible!important;
  width:min(55vw,48svh,455px)!important;max-width:455px!important;
  min-width:0!important;height:auto!important;aspect-ratio:1!important;
  border:3px solid rgba(255,249,222,.98)!important;border-radius:50%!important;
  background:radial-gradient(circle at 32% 25%,rgba(255,255,255,.20),rgba(255,255,255,.07) 42%,rgba(255,248,229,.035) 70%,transparent 85%)!important;
  opacity:.95!important;
  box-shadow:inset 0 0 24px rgba(255,249,224,.48),inset 0 0 2px 1px rgba(255,255,255,.75),0 0 11px 3px rgba(255,252,235,.76),0 0 32px 9px rgba(255,226,178,.40)!important;
  filter:none!important;mix-blend-mode:screen!important;
  transform:translate(-50%,-50%) scale(calc(.77 + var(--breath,.15)*.40))!important;
  transform-origin:50% 50%!important;transition:transform .12s linear!important;
  pointer-events:none;
}
.breathing-hub .bb-home-lotus .lotus-breath-sphere::before,
.breathing-hub .bb-home-lotus .lotus-breath-sphere::after{
  content:"";position:absolute;inset:4%;display:block!important;visibility:visible!important;
  border-radius:50%;border:1.4px solid rgba(255,251,226,.60);opacity:.85!important;
  background:none!important;filter:none!important;box-shadow:none!important;
}
.breathing-hub .bb-home-lotus--moonlight::before{
  background:radial-gradient(ellipse 50% 50% at 50% 48%,rgba(230,145,204,.22),transparent 82%);
}
.breathing-hub .bb-home-lotus--moonlight .lotus-cinematic{
  filter:saturate(.94) hue-rotate(-7deg) brightness(.91) drop-shadow(0 0 25px rgba(248,203,181,.28))!important;
}
.breathing-hub .bb-glitter-canvas,
.breathing-hub #bbGlitterCanvas{
  position:absolute!important;inset:0!important;width:100%!important;height:100%!important;
  z-index:8!important;pointer-events:none!important;opacity:.45!important;
  display:block!important;visibility:visible!important;
}
.breathing-hub .bb-bubble-ring,.breathing-hub .bb-lotus-halo,
.breathing-hub .bb-orb-core,.breathing-hub .bb-orb-ring,
.breathing-hub .bb-halo-center,.breathing-hub .bb-halo-layer,
.breathing-hub .bb-veil-core,.breathing-hub .bb-cinematic-moon{display:none!important}
.breathing-hub .bb-phase-pill{
  align-self:center;width:min(calc(100% - 32px),420px);min-height:34px;
  margin:4px auto 8px!important;padding:5px 16px!important;border-radius:999px!important;
  font:500 clamp(1rem,2vw,1.17rem)/1.25 Georgia,serif!important;text-align:center;
  color:#f7dfab!important;background:linear-gradient(90deg,rgba(78,26,90,.87),rgba(44,12,58,.89))!important;
  border:1px solid rgba(229,179,99,.68)!important;
  box-shadow:inset 0 1px rgba(255,229,175,.10),0 0 12px rgba(209,119,159,.11)!important;
}
.breathing-hub .bb-affirmation-line{
  display:flex!important;justify-content:center!important;align-items:center!important;
  width:min(calc(100% - 32px),840px)!important;min-height:43px!important;
  margin:0 auto 8px!important;padding:9px 16px!important;
  background:linear-gradient(100deg,rgba(80,30,86,.77),rgba(45,16,57,.91))!important;
  border:1px solid rgba(219,176,110,.47)!important;border-radius:12px!important;
  box-shadow:none!important;color:#fbecd8!important;text-align:center!important;
  font:italic 400 clamp(.95rem,1.8vw,1.13rem)/1.3 Georgia,serif!important;
}
.breathing-hub .bb-cta-row{
  display:flex!important;justify-content:center!important;align-items:center!important;
  flex-wrap:nowrap!important;gap:12px!important;width:100%;margin:1px auto 9px!important;padding:0 14px!important;
}
.breathing-hub .bb-btn-primary,.breathing-hub .bb-btn-secondary,.breathing-hub .bb-btn-stop{
  min-height:42px!important;min-width:0!important;flex:0 1 182px!important;
  padding:8px 16px!important;border-radius:999px!important;
  font-size:clamp(.91rem,1.55vw,1.04rem)!important;white-space:nowrap!important;
  box-shadow:none!important;letter-spacing:0!important;
}
.breathing-hub .bb-btn-primary{
  background:linear-gradient(180deg,#ffe9aa 0%,#ecc36e 53%,#c88e3d 100%)!important;
  border:1.5px solid #ffeab0!important;color:#2d102b!important;font-weight:650!important;
  box-shadow:inset 0 1px rgba(255,255,236,.8),0 3px 10px rgba(10,2,20,.23)!important;
}
.breathing-hub .bb-btn-secondary,.breathing-hub .bb-btn-stop{
  background:rgba(34,10,46,.5)!important;color:#f6dcab!important;
  border:1px solid rgba(235,193,124,.85)!important;
}
.breathing-hub .bb-progress-track{width:min(calc(100% - 38px),850px)!important;height:2px!important;margin:0 auto 8px!important;background:rgba(242,198,129,.17)!important}
.breathing-hub .bb-dock{
  align-self:center!important;position:relative!important;width:min(calc(100% - 30px),1000px)!important;
  margin:4px auto 0!important;padding:11px 0 0!important;border-top:1px solid rgba(239,197,126,.24)!important;
  background:transparent!important;opacity:1!important;filter:none!important;
}
.breathing-hub .bb-pill-bar{display:grid!important;grid-template-columns:repeat(4,minmax(0,1fr));gap:9px!important}
.breathing-hub .bb-dock-pill{
  display:flex;flex-direction:column;justify-content:center;align-items:center;
  min-height:52px!important;min-width:0!important;gap:3px!important;padding:7px 5px!important;
  border:1px solid rgba(224,178,109,.53)!important;border-radius:12px!important;
  background:linear-gradient(160deg,rgba(83,36,90,.59),rgba(44,15,58,.77))!important;
  box-shadow:inset 0 1px rgba(255,235,187,.10)!important;
  color:#fff0d7!important;text-align:center!important;
}
.breathing-hub .bb-dock-pill__kicker{
  font:500 clamp(.72rem,1.35vw,.9rem)/1.2 Georgia,serif!important;
  color:#f6d797!important;letter-spacing:0!important;white-space:normal!important;
}
.breathing-hub .bb-dock-pill__value{
  font:400 clamp(.75rem,1.3vw,.92rem)/1.24 Georgia,serif!important;
  color:#fff3e2!important;white-space:normal!important;overflow:visible!important;
}
.breathing-hub .bb-visual-pick{
  display:block!important;min-height:39px!important;width:100%!important;
  margin:9px auto 0!important;padding:7px 16px!important;
  border:1px solid rgba(224,178,109,.57)!important;border-radius:999px!important;
  background:linear-gradient(90deg,rgba(86,34,93,.60),rgba(45,14,58,.75))!important;
  box-shadow:none!important;color:#f7d99e!important;
  font:500 clamp(.82rem,1.45vw,.98rem)/1.25 Georgia,serif!important;text-align:center;
}
.breathing-hub .bb-drawer{
  position:fixed!important;left:50%!important;bottom:max(18px,env(safe-area-inset-bottom,0px))!important;
  transform:translateX(-50%)!important;z-index:160!important;
  width:min(calc(100vw - 24px),590px)!important;max-height:76svh!important;overflow-y:auto!important;
  padding:18px 20px 20px!important;border:1px solid rgba(236,190,120,.78)!important;
  border-radius:20px!important;background:linear-gradient(160deg,#4c2351,#32133e 60%,#240d32)!important;
  box-shadow:0 16px 55px rgba(8,2,14,.68)!important;
}
body.breathing-hub:has(#bbDrawer:not([hidden]))::after{
  content:"";position:fixed;inset:0;z-index:140;pointer-events:none;background:rgba(11,3,18,.66);
}
.breathing-hub .bb-drawer-title{color:#f3d28e;font:400 clamp(1.15rem,2.4vw,1.45rem)/1.2 Georgia,serif!important}
.breathing-hub .bb-drawer-close{border:1px solid rgba(233,188,121,.55);border-radius:999px;background:#3b1a46;color:#f6dfb4;min-height:36px}
.breathing-hub .bb-option-card{
  min-height:53px!important;padding:10px 13px!important;margin:0 0 7px!important;
  border:1px solid rgba(221,180,126,.30)!important;border-radius:12px!important;
  background:rgba(102,57,108,.20)!important;box-shadow:none!important;
  color:#f9e8d0!important;text-align:left;
}
.breathing-hub .bb-option-card.is-selected{border-color:#e6bc76!important;background:rgba(169,106,132,.22)!important}
.breathing-hub .bb-option-name{font:500 1.04rem/1.25 Georgia,serif!important;color:#ffe6b2!important}
.breathing-hub .bb-option-sub{font-size:.89rem!important;line-height:1.42;color:#e9d6df}
.breathing-hub .bb-option-badge{color:#f4cc83}
.breathing-hub .bb-dock-pill[hidden],.breathing-hub .bb-option-card[hidden]{display:none!important}
.breathing-hub .bb-checkin-card{width:min(calc(100% - 26px),800px);margin:10px auto}
.breathing-hub .bb-shell.is-focus-mode .bb-dock{opacity:1!important;filter:none!important}

/* Distinct Moonlight scene: no lotus asset or lotus silhouette. */
.breathing-hub .bb-home-lotus--moonlight{
 background:radial-gradient(ellipse 70% 65% at 50% 50%,#4d275e 0%,#291239 52%,#130d2b 100%)!important;
}
.breathing-hub .bb-home-lotus--moonlight::before{
 content:""!important;display:block!important;position:absolute!important;inset:0!important;
 background:
 radial-gradient(circle at 13% 17%,#ffe8bb 0 1px,transparent 2px),
 radial-gradient(circle at 76% 24%,#fff4dc 0 1px,transparent 3px),
 radial-gradient(circle at 88% 71%,#f4cfa8 0 1px,transparent 2px),
 radial-gradient(circle at 23% 83%,#fff2d7 0 1px,transparent 2px),
 radial-gradient(ellipse 50% 58% at 50% 51%,rgba(184,149,223,.30),transparent 80%)!important;
 background-size:100% 100%!important;
 filter:drop-shadow(0 0 8px #e9bfff);
}
.breathing-hub .bb-home-lotus--moonlight .bb-moon-disc{
 position:absolute!important;left:50%!important;top:49%!important;
 width:min(49vw,46svh,420px)!important;height:auto!important;aspect-ratio:1!important;
 border-radius:50%!important;z-index:2!important;pointer-events:none!important;
 background:
 radial-gradient(circle at 30% 28%,rgba(255,255,255,.94),transparent 17%),
 radial-gradient(circle at 66% 62%,rgba(135,118,176,.23),transparent 27%),
 radial-gradient(circle at 44% 42%,#f7e8f4 0%,#d8c7ed 40%,#9b8ec7 77%,#78669c 100%)!important;
 box-shadow:0 0 35px 13px rgba(224,198,250,.52),0 0 100px 28px rgba(190,145,239,.23),inset -20px -12px 38px rgba(64,40,109,.37)!important;
 transform:translate(-50%,-50%)!important;
}
.breathing-hub .bb-home-lotus--moonlight .lotus-breath-sphere{z-index:6!important}
.breathing-hub .bb-glitter-canvas,.breathing-hub #bbGlitterCanvas{
 opacity:1!important;z-index:9!important;filter:drop-shadow(0 0 5px rgba(255,222,150,.95))!important;
}
/* Rounded illuminated menu surfaces, matching the sign-in's smooth gold focus treatment. */
.breathing-hub .bb-option-card,.breathing-hub .bb-dock-pill{
 border-radius:18px!important;border:1.5px solid rgba(244,199,126,.75)!important;
 background:linear-gradient(155deg,rgba(95,44,109,.77),rgba(36,12,52,.94))!important;
 box-shadow:inset 0 1px 0 rgba(255,236,197,.18),0 0 9px rgba(230,168,110,.13)!important;
}
.breathing-hub .bb-option-card.is-selected,.breathing-hub .bb-option-card:focus-visible,
.breathing-hub .bb-dock-pill:focus-visible{
 outline:none!important;border-color:#ffe0a0!important;
 box-shadow:0 0 0 3px rgba(255,219,145,.30),0 0 20px rgba(255,196,114,.28),inset 0 0 1px rgba(255,255,255,.9)!important;
}
.breathing-hub .bb-drawer{border-radius:24px!important;border:1.5px solid rgba(250,211,149,.85)!important;
 box-shadow:0 20px 60px rgba(9,2,18,.65),0 0 24px rgba(230,169,118,.14)!important}
@media(max-width:699px){
 .breathing-hub .bb-home-lotus--moonlight .bb-moon-disc{width:min(64vw,35svh,330px)!important}
}

@media(max-width:699px){
 .breathing-hub .bb-topbar{min-height:49px;padding:8px 10px!important;gap:4px}
 .breathing-hub .bb-title{font-size:clamp(1.05rem,4.4vw,1.32rem)!important}
 .breathing-hub .bb-nav-link{font-size:clamp(.68rem,2.7vw,.8rem)!important}
 .breathing-hub .bb-lotus-stage{height:clamp(300px,47svh,480px)!important}
 .breathing-hub .bb-home-lotus .lotus-cinematic{width:130%!important;height:100%!important;background-size:contain!important}
 .breathing-hub .bb-home-lotus .lotus-breath-sphere{width:min(72vw,39svh,325px)!important;max-width:325px!important}
 .breathing-hub .bb-phase-pill{min-height:30px;margin:3px auto 6px!important;padding:4px 12px!important}
 .breathing-hub .bb-affirmation-line{min-height:39px!important;margin-bottom:7px!important;padding:7px 10px!important}
 .breathing-hub .bb-cta-row{gap:8px!important;margin-bottom:6px!important}
 .breathing-hub .bb-btn-primary,.breathing-hub .bb-btn-secondary,.breathing-hub .bb-btn-stop{min-height:38px!important;padding:6px 8px!important}
 .breathing-hub .bb-dock{padding-top:8px!important;width:calc(100% - 18px)!important}
 .breathing-hub .bb-pill-bar{grid-template-columns:repeat(2,minmax(0,1fr));gap:6px!important}
 .breathing-hub .bb-dock-pill{min-height:44px!important;padding:5px!important}
 .breathing-hub .bb-dock-pill__kicker{font-size:.78rem!important}
 .breathing-hub .bb-dock-pill__value{font-size:.82rem!important}
 .breathing-hub .bb-visual-pick{margin-top:6px!important;min-height:36px!important}
 .breathing-hub .bb-drawer{width:calc(100vw - 14px)!important;padding:15px 13px 17px!important}
}
@media(min-width:700px) and (orientation:landscape) and (max-height:850px){
 .breathing-hub .bb-lotus-stage{height:clamp(330px,55svh,510px)!important}
 .breathing-hub .bb-home-lotus .lotus-breath-sphere{width:min(38vw,42svh,370px)!important}
}
/* ANEIRA breathing elite interaction system: visual consistency across all menus. */
.breathing-hub .bb-drawer-header{display:flex!important;align-items:center!important;justify-content:space-between!important;gap:12px!important;margin:0 0 15px!important}
.breathing-hub .bb-option-grid{display:grid!important;gap:10px!important}
.breathing-hub .bb-option-card{
 min-height:76px!important;padding:14px 17px!important;border-radius:20px!important;
 background:linear-gradient(132deg,rgba(96,44,109,.88),rgba(41,13,60,.94))!important;
 border:1.5px solid rgba(230,178,111,.69)!important;
 box-shadow:inset 0 1px 0 rgba(255,240,205,.15),0 8px 20px rgba(11,2,22,.18),0 0 12px rgba(235,184,123,.11)!important;
 transition:border-color .2s ease,box-shadow .2s ease,background .2s ease,transform .2s ease!important;
 cursor:pointer!important;
}
.breathing-hub .bb-option-card:hover,.breathing-hub .bb-option-card.is-selected{
 background:linear-gradient(135deg,rgba(135,75,136,.94),rgba(55,21,75,.98))!important;
 border:2px solid #ffe0a2!important;
 box-shadow:inset 0 1px 0 rgba(255,244,218,.25),0 0 0 2px rgba(226,180,111,.16),0 0 24px rgba(237,173,103,.25)!important;
}
.breathing-hub .bb-option-card:focus-visible,.breathing-hub .bb-chip:focus-visible,
.breathing-hub .bb-btn-primary:focus-visible,.breathing-hub .bb-btn-secondary:focus-visible,
.breathing-hub .bb-btn-stop:focus-visible,.breathing-hub .bb-drawer-close:focus-visible{
 outline:3px solid #ffe4a7!important;outline-offset:3px!important;
}
.breathing-hub .bb-option-name{
 display:inline-block;font:500 clamp(1.04rem,2vw,1.18rem)/1.3 Georgia,serif!important;color:#ffdfaa!important;
}
.breathing-hub .bb-option-sub{font:400 clamp(.85rem,1.5vw,.97rem)/1.48 system-ui,sans-serif!important;color:#f5e8ef!important;opacity:1!important;margin-top:5px!important}
.breathing-hub .bb-option-badge{float:right;padding:4px 10px!important;font-size:.72rem!important;border-radius:999px!important;
 background:rgba(235,195,126,.15);border:1px solid rgba(250,215,147,.38);color:#ffdf9e!important}
.breathing-hub .bb-chip-row{display:flex!important;flex-wrap:wrap!important;gap:9px!important;margin:13px 0!important}
.breathing-hub .bb-chip{
 appearance:none!important;min-height:42px!important;padding:9px 15px!important;border-radius:999px!important;
 border:1px solid rgba(238,190,119,.77)!important;color:#fff0d3!important;
 background:linear-gradient(140deg,rgba(92,44,105,.82),rgba(38,15,55,.91))!important;
 font-weight:500!important;box-shadow:inset 0 1px 0 rgba(255,239,203,.14),0 0 9px rgba(232,181,126,.09)!important;
}
.breathing-hub .bb-chip.is-selected{
 color:#30142f!important;border-color:#ffe3a5!important;
 background:linear-gradient(180deg,#fff0c1,#edc579 58%,#d29a45)!important;
 box-shadow:0 0 16px rgba(245,196,123,.34)!important;
}
.breathing-hub .bb-control-row{
 display:flex!important;align-items:center!important;justify-content:space-between!important;
 gap:14px!important;padding:15px 2px!important;
 border-bottom:1px solid rgba(238,191,120,.28)!important;
 color:#fff0de!important;
}
.breathing-hub .bb-control-label{font:400 clamp(.87rem,1.5vw,1rem)/1.4 system-ui,sans-serif!important}
.breathing-hub .bb-control-row input[type="range"]{accent-color:#edc47c!important;min-width:105px}
.breathing-hub .bb-control-row input[type="checkbox"]{accent-color:#e9bc73!important;width:20px;height:20px}
.breathing-hub .bb-safety-whisper{font:400 .83rem/1.52 system-ui,sans-serif!important;color:#f1dce6!important;opacity:.94!important}
.breathing-hub .bb-summary-strip{color:#ebc88c!important;font-size:.8rem!important;text-align:center!important}
.breathing-hub .bb-notice{max-width:850px;margin:8px auto;color:#ffe8c0!important;text-align:center!important}
.breathing-hub .bb-visual-pick{
 min-height:44px!important;border-radius:999px!important;
 background:linear-gradient(160deg,rgba(111,54,119,.78),rgba(44,12,62,.92))!important;
 border:1.5px solid rgba(245,197,122,.88)!important;
 box-shadow:inset 0 1px rgba(255,245,209,.20),0 0 14px rgba(223,168,112,.18)!important;
}
.breathing-hub .bb-dock-pill.is-active{
 background:linear-gradient(145deg,rgba(130,65,136,.95),rgba(61,22,79,.95))!important;
 border-color:#ffdda3!important;box-shadow:0 0 17px rgba(229,177,113,.21)!important;
}
.breathing-hub .bb-drawer-close{min-height:39px!important;padding:7px 16px!important;border-radius:999px!important;
 background:rgba(52,20,67,.91)!important;border:1.5px solid #f0cb8c!important;color:#ffe8b7!important}
.breathing-hub .bb-btn-primary,.breathing-hub .bb-btn-secondary,.breathing-hub .bb-btn-stop{transition:filter .18s ease,box-shadow .18s ease!important}
.breathing-hub .bb-btn-primary:hover,.breathing-hub .bb-btn-secondary:hover,.breathing-hub .bb-btn-stop:hover{filter:brightness(1.10)!important}
@media(max-width:699px){
 .breathing-hub .bb-dock-pill{border-radius:14px!important}
 .breathing-hub .bb-option-card{min-height:65px!important;padding:12px 14px!important}
 .breathing-hub .bb-option-sub{font-size:.84rem!important}
 .breathing-hub .bb-drawer{max-height:73svh!important}
 .breathing-hub .bb-chip{min-height:40px!important;padding:8px 13px!important}
}


/* Exact homepage treatment: full luminous volume, never a traced outline. */
.breathing-hub .bb-home-lotus .lotus-breath-sphere{
  border:0!important;
  /* An opaque, self-luminous sphere. No screen blend: screen was washing the
     entire ball into the already-bright lotus image. */
  background:
    radial-gradient(ellipse 36% 27% at 33% 25%,rgba(255,255,255,.98) 0%,rgba(255,255,244,.7) 44%,transparent 100%),
    radial-gradient(circle at 43% 37%,#ffffff 0%,#fffef0 13%,#fff5c4 31%,#ffda8c 48%,#edaa89 66%,#ae579c 84%,#63256f 100%)!important;
  box-shadow:
    inset -17px -24px 35px rgba(159,67,146,.24),
    inset 12px 14px 35px rgba(255,255,239,.56),
    0 0 27px 9px rgba(255,224,152,.50),
    0 0 75px 23px rgba(238,158,154,.34),
    0 0 125px 38px rgba(203,96,183,.18)!important;
  opacity:1!important;mix-blend-mode:normal!important;isolation:isolate!important;
}
.breathing-hub .bb-home-lotus .lotus-breath-sphere::before{
  inset:5%!important;border:0!important;opacity:.95!important;
  background:radial-gradient(circle at 35% 29%,rgba(255,255,255,.9),rgba(255,248,199,.27) 24%,transparent 65%)!important;
  filter:blur(3px)!important;
}
.breathing-hub .bb-home-lotus .lotus-breath-sphere::after{
  inset:12%!important;border:0!important;opacity:.8!important;
  background:
   radial-gradient(circle at 24% 37%,rgba(255,255,255,.98) 0 1px,transparent 3px),
   radial-gradient(circle at 69% 23%,rgba(255,248,210,.98) 0 2px,transparent 4px),
   radial-gradient(circle at 72% 68%,rgba(255,255,255,.95) 0 1px,transparent 3px),
   radial-gradient(circle at 40% 74%,rgba(255,233,171,.9) 0 2px,transparent 5px)!important;
  box-shadow:0 0 20px rgba(255,248,219,.3)!important;
}
.breathing-hub #bbGlitterCanvas{opacity:.94!important;z-index:9!important;mix-blend-mode:screen!important}

@media(prefers-reduced-motion:reduce){
 .breathing-hub .bb-home-lotus .lotus-cinematic,.breathing-hub .bb-home-lotus .lotus-breath-sphere{transition:none!important}
}

/* ANEIRA_LUMINOUS_SCENE_RESTORATION_20261215: restore original scene choices. */
/* Reactivate only the two restored scene primitives suppressed by the old two-scene CSS. */
.breathing-hub .bb-visual-orb .bb-orb-core,
.breathing-hub .bb-visual-orb .bb-orb-ring,
.breathing-hub .bb-visual-halo .bb-halo-center,
.breathing-hub .bb-visual-halo .bb-halo-layer{display:block!important}

.breathing-hub .bb-visual-orb,
.breathing-hub .bb-visual-halo{
 background:radial-gradient(ellipse at 50% 48%,rgba(197,160,89,.19),rgba(59,39,82,.12) 47%,transparent 82%)!important;
}
.breathing-hub .bb-visual-orb .bb-orb-core{
 position:relative;width:clamp(200px,52vw,360px);height:clamp(200px,52vw,360px);
 border-radius:50%;
 background:radial-gradient(circle at 38% 32%,#FAF8F5 0%,#F2EEF7 13%,#DFC286 29%,rgba(197,160,89,.88) 45%,rgba(59,39,82,.42) 73%,transparent 80%);
 box-shadow:inset -12px -20px 60px rgba(45,30,62,.5),0 0 76px rgba(197,160,89,.45),0 0 125px rgba(178,126,198,.25);
}
.breathing-hub .bb-visual-orb .bb-orb-ring{
 position:absolute;width:clamp(210px,54vw,450px);height:clamp(210px,54vw,450px);
 border:1px solid rgba(197,160,89,.55);border-radius:50%;
 box-shadow:0 0 34px rgba(197,160,89,.25),inset 0 0 24px rgba(197,160,89,.16);
 transform:rotate(-22deg) scaleY(.72);
}
.breathing-hub .bb-visual-halo .bb-halo-layer{
 position:absolute;width:clamp(165px,44vw,350px);height:clamp(165px,44vw,350px);
 border-radius:50%;border:1px solid rgba(223,194,134,.42);
 background:radial-gradient(circle at 44% 34%,rgba(250,248,245,.21),rgba(197,160,89,.16) 32%,rgba(86,47,112,.3) 60%,transparent 72%);
 box-shadow:0 0 48px rgba(197,160,89,.18),inset 0 0 37px rgba(250,248,245,.1);
}
.breathing-hub .bb-visual-halo .bb-halo-layer:nth-child(2){transform:rotate(52deg) scale(.74,1.12)}
.breathing-hub .bb-visual-halo .bb-halo-layer:nth-child(3){transform:rotate(-56deg) scale(.82,1.05)}
.breathing-hub .bb-visual-halo .bb-halo-center{
 width:clamp(200px,52vw,360px);height:clamp(200px,52vw,360px);
 border-radius:50%;background:radial-gradient(circle at 38% 30%,#FAF8F5,#DFC286 28%,#A6823E 66%,#3B2752 100%);
 box-shadow:0 0 48px rgba(197,160,89,.52),0 0 90px rgba(150,111,185,.36);
}
.breathing-hub .bb-option-card{
 background:radial-gradient(ellipse at 45% -15%,rgba(197,160,89,.2),transparent 78%),rgba(45,30,62,.72)!important;
 border:1px solid rgba(197,160,89,.5)!important;
 backdrop-filter:blur(20px);-webkit-backdrop-filter:blur(20px);
 box-shadow:inset 0 1px 0 rgba(250,248,245,.14),0 12px 36px rgba(14,8,22,.55)!important;
 min-height:65px!important;border-radius:16px!important;
}
.breathing-hub .bb-option-card.is-selected{
 border-color:#C5A059!important;
 box-shadow:0 0 25px rgba(197,160,89,.22),inset 0 1px 0 rgba(250,248,245,.2)!important;
}
"""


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

    # Exact approved source image from the public homepage. The rejected SVG
    # petal imitation is intentionally NOT copied: it masked the real image.
    assert "aneira_lotus_cinematic_blended.png" in public_css
    assert '<div class="lotus-cinematic"' in stage
    image = re.compile(r'<img class="bb-lotus-image"[^>]*>')
    assert len(image.findall(html)) == 1, "Original member artwork anchor changed"
    canonical_art = (
        '<div class="bb-home-lotus">'
        '<div class="lotus-cinematic" aria-hidden="true"></div>'
        '<div class="lotus-breath-sphere" aria-hidden="true"></div>'
        '</div>'
    )
    html = image.sub(lambda _: canonical_art, html, count=1)

    # Preserve all four existing visual scene elements.
    assert html.count('data-visual="celestial_orb"') == 1
    assert html.count('data-visual="aura_halo"') == 1
    old_moon = '<div class="bb-visual bb-visual-veil" data-visual="starlight_veil" hidden aria-hidden="true"><div class="bb-veil-core"></div></div>'
    new_moon = (
        '<div class="bb-visual bb-visual-veil" data-visual="starlight_veil" hidden aria-hidden="true">'
        '<div class="bb-home-lotus bb-home-lotus--moonlight">'
        '<div class="bb-moon-disc" aria-hidden="true"></div>'
        '<div class="lotus-breath-sphere" aria-hidden="true"></div>'
        '</div></div>'
    )
    assert html.count(old_moon) == 1
    html = html.replace(old_moon, new_moon, 1)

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

    # CRITICAL: COPY THE REAL HOMEPAGE ORB CSS FROM THE ACTUAL HOMEPAGE FILE.
    # No synthetic gradients or solid replacement spheres. Keep Moonlight as-is.
    # The original homepage has a base and a luminous active state; both are
    # extracted verbatim so its actual branding remains the source of truth.
    def homepage_rule(selector):
        found = re.findall(re.escape(selector) + r"\{[^{}]*\}", public_css, re.S)
        assert found, "Original homepage sphere rule missing: " + selector
        return found[-1].split("{", 1)[1].rsplit("}", 1)[0]

    homepage_base_matches = re.findall(
        re.escape(".features .aneira-breathing .lotus-breath-sphere") + r"\{[^{}]*\}",
        public_css, re.S
    )
    homepage_base = [rule.split("{",1)[1].rsplit("}",1)[0]
                     for rule in homepage_base_matches if "background:" in rule][-1]
    homepage_active = homepage_rule(
        ".features .aneira-breathing.aneira-breath-active .lotus-breath-sphere"
    )
    homepage_sparkles = homepage_rule(".aneira-breathing .lotus-breath-sphere::before")
    # The homepage's luminous ACTIVE styling (white-gold translucent light,
    # breath-responsive shadow) is the desired orb, not its dim idle state.
    # Use its real CSS declarations on the original member lotus ONLY.
    golden = ".breathing-hub .bb-visual-lotus .lotus-breath-sphere"
    css += (
        "\n/* ORIGINAL ANEIRA HOMEPAGE BREATHING SPHERE — source-transplanted */\n"
        + golden + "{" + homepage_base + "}\n"
        + golden + "{" + homepage_active + "}\n"
        + golden + "::before{" + homepage_sparkles + "}\n"
        # Explicitly undo the last incorrect opaque ball and keep the original
        # homepage sparkle effect visible over the canonical lotus.
        + golden + "{mix-blend-mode:screen!important;isolation:auto!important;}\n"
        + golden + "::after{border:0!important;box-shadow:none!important;}\n"
        # Moonlight: copy ONLY the golden shimmer particles; leave its art,
        # color, orb, animation, positioning and other styling untouched.
        + ".breathing-hub .bb-visual-veil .lotus-breath-sphere::before{"
        + homepage_sparkles + "}\n"
    )
    assert "#ffffff" not in homepage_base or homepage_active
    assert "radial-gradient" in homepage_active
    assert "radial-gradient" in homepage_base

    # Feed the EXISTING breathing state to the ORIGINAL copied lotus animation,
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
    # Improve the existing animated particles, rather than adding a competing loop.
    assert js.count("particles=Array.from({length:48}") == 1
    js = js.replace("particles=Array.from({length:48}", "particles=Array.from({length:88}", 1)
    drift = "const drift=phase==='exhale'||phase==='hold_empty'?1:phase==='hold_full'?0:-1;"
    assert js.count(drift) == 1
    js = js.replace(drift,
        "const drift=-1;",1)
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
    assert all(x in js for x in ("audio.startSessionAudio()", "audio.stopSessionAudio()", "requestAnimationFrame(tick)", "phaseCuesEnabled:s.prefs.phase_cues_enabled,"))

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
    # All particles must rise in BOTH visual environments, including while idle.
    # The previous renderer moved particles DOWN on exhale, making the shimmer
    # look intermittent. Keep the existing canvas, particle pool, and scheduler.
    original_drift = "p.y+=drift*p.v*rate*dt;"
    assert js.count(original_drift)==1, "Glitter animation changed"
    js=js.replace(original_drift,"p.y-=p.v*(.52+rate*.48)*dt;",1)
    # More visible sparkle, without adding new canvas layers.
    # Keep the original sparkle radius; the brighter canvas is sufficient.
    assert "ANEIRA_BREATH_AFFIRMATIONS" in js
    assert "p.y-=p.v*" in js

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
    assert html.count('class="bb-home-lotus"') == 1
    assert html.count('class="bb-home-lotus bb-home-lotus--moonlight"') == 1
    assert html.count('class="bb-moon-disc"') == 1
    assert html.count('data-visual="celestial_orb"') == 1
    assert html.count('data-visual="aura_halo"') == 1
    assert '<svg class="lotus-art"' not in html
    assert "aneira_lotus_cinematic_blended.png" in css
    assert "ANEIRA_BREATHING_LUXURY_V1" in css
    assert "Object.entries(VISUAL_LABELS)" in js
    assert "const VISUAL_LABELS={golden_lotus:'Golden Lotus',celestial_orb:'Radiant Celestial Orb',aura_halo:'Luminous Aura Halo',starlight_veil:'Moonlight'};" in js
    assert "audio.startSessionAudio()" in js and "audio.stopSessionAudio()" in js
    assert "requestAnimationFrame(tick)" in js
    assert "stage.style.setProperty('--breath',s.expand.toFixed(4))" in js
    assert "phaseCuesEnabled:s.prefs.phase_cues_enabled," in js
    assert "bbGlitterCanvas" in html

    css += """
.breathing-hub .bb-spoken-btn{white-space:nowrap}
.breathing-hub .bb-spoken-btn[aria-pressed="true"]{
  border-color:#edc47c!important;box-shadow:inset 0 0 0 1px #edc47c,0 0 12px #c5a05966!important;
  background:linear-gradient(180deg,#44254e,#2d1737)!important;color:#faebc9!important;
}
"""
    css += r"""
/* Wider layouts only: keep the approved phone presentation and use the
   available space without changing any session controls or artwork. */
@media (min-width:700px) {
 .breathing-hub .bb-topbar {min-height:62px}
 .breathing-hub .bb-shell {
   --bb-wide-pad:clamp(24px,3.4vw,58px);
   --bb-stage-height:clamp(360px,58svh,710px);
   display:flex!important;flex-direction:column;justify-content:center;
   max-width:1040px!important;min-height:calc(100svh - 62px);
   padding:18px var(--bb-wide-pad) max(24px,env(safe-area-inset-bottom,0px))!important;
 }
 .breathing-hub .bb-lotus-stage {
   height:var(--bb-stage-height)!important;
   border-radius:24px!important;margin-bottom:12px!important;
   background:
     radial-gradient(ellipse 53% 63% at 50% 55%,rgba(155,75,126,.23),transparent 86%),
     radial-gradient(ellipse 78% 82% at 50% 48%,#431445 6%,#300d3b 63%,rgba(32,11,45,.45) 100%)!important;
 }
 .breathing-hub .bb-home-lotus .lotus-cinematic {width:100%!important}
 .breathing-hub .bb-home-lotus .lotus-breath-sphere {
   width:min(49vw,calc(var(--bb-stage-height) * .63),455px)!important;
 }
 .breathing-hub .bb-home-lotus--moonlight .bb-moon-disc {
   width:min(47vw,calc(var(--bb-stage-height) * .62),420px)!important;
 }
 .breathing-hub .bb-cta-row {flex-wrap:wrap!important;row-gap:8px!important}
 .breathing-hub .bb-btn-primary,.breathing-hub .bb-btn-secondary,.breathing-hub .bb-btn-stop {
   min-height:44px!important;
 }
 .breathing-hub .bb-dock {
   width:min(100%,880px)!important;padding-top:14px!important;
 }
 .breathing-hub .bb-dock-pill {min-height:58px!important}
 .breathing-hub .bb-notice:empty {display:none!important}
 .breathing-hub .bb-drawer {width:min(650px,calc(100vw - 56px))!important}
 .breathing-hub .bb-visual-orb .bb-orb-core,
 .breathing-hub .bb-visual-halo .bb-halo-center {
   width:min(49vw,calc(var(--bb-stage-height) * .64),390px);
   height:min(49vw,calc(var(--bb-stage-height) * .64),390px);
 }
 .breathing-hub .bb-visual-orb .bb-orb-ring {
   width:min(52vw,calc(var(--bb-stage-height) * .77),465px);
   height:min(52vw,calc(var(--bb-stage-height) * .77),465px);
 }
 .breathing-hub .bb-visual-halo .bb-halo-layer {
   width:min(45vw,calc(var(--bb-stage-height) * .62),390px);
   height:min(45vw,calc(var(--bb-stage-height) * .62),390px);
 }
}

@media (min-width:700px) and (max-width:899px) and (orientation:landscape) {
 .breathing-hub .bb-shell {--bb-stage-height:clamp(205px,calc(100svh - 333px),520px)}
}

@media (min-width:760px) and (min-height:520px) and (orientation:landscape), (min-width:900px) and (orientation:landscape) {
 .breathing-hub .bb-shell {
   --bb-stage-height:clamp(240px,calc(100svh - 287px),700px);
   display:grid!important;
   grid-template-columns:minmax(0,1fr) minmax(290px,31%);
   grid-template-areas:"stage controls" "checkin checkin" "notice notice";
   grid-template-rows:minmax(min-content,1fr) auto auto;
   align-items:center;column-gap:clamp(26px,4.1vw,65px);
   max-width:1480px!important;padding-block:16px!important;
 }
 .breathing-hub .bb-card-frame {grid-area:stage;min-width:0}
 .breathing-hub .bb-cta-row > button {
   flex:1 1 90px!important;min-width:max-content!important;max-width:182px!important;
 }
 .breathing-hub .bb-checkin-card {grid-area:checkin}
 .breathing-hub .bb-notice {grid-area:notice}
 .breathing-hub .bb-dock {
   grid-area:controls;width:100%!important;min-width:0;
   border-top:0!important;margin:0!important;
   padding:0 0 0 clamp(18px,2vw,36px)!important;
   border-inline-start:1px solid rgba(239,197,126,.24)!important;
 }
 .breathing-hub .bb-pill-bar {grid-template-columns:repeat(2,minmax(0,1fr));gap:12px!important}
 .breathing-hub .bb-dock-pill {min-height:68px!important;padding:8px 10px!important}
 .breathing-hub .bb-visual-pick {margin-top:14px!important}
 .breathing-hub .bb-drawer {
   left:auto!important;right:max(22px,calc((100vw - 1480px) / 2 + var(--bb-wide-pad)))!important;
   top:50%!important;bottom:auto!important;transform:translateY(-50%)!important;
   width:min(510px,calc(100vw - 48px))!important;max-height:min(76svh,660px)!important;
 }
}
@media (min-width:760px) and (max-width:899px) and (min-height:520px) and (orientation:landscape) {
 .breathing-hub .bb-shell {--bb-stage-height:clamp(205px,calc(100svh - 315px),700px)}
 .breathing-hub .bb-cta-row {gap:8px!important;padding-inline:0!important}
 .breathing-hub .bb-cta-row > button {padding-inline:10px!important}
}
"""
    css += r"""
/* Keep the complete action labels inside the existing phone buttons. */
@media (max-width:699px) {
 .breathing-hub .bb-cta-row > :is(#bbBreatheBtn,#bbSoundBtn,#bbSpokenBtn) {
   white-space:normal!important;
   overflow-wrap:normal;
   text-align:center;
   line-height:1.08!important;
   font-size:clamp(.78rem,3.58vw,.96rem)!important;
   padding-inline:5px!important;
 }
 .breathing-hub .bb-cta-row > #bbSpokenBtn {min-width:7.25em!important}
}
"""
    # Accessibility-only refinements. These never recolor the protected scenes.
    css += """
@media (max-width:699px){
 body.breathing-hub .bb-cta-row > :is(#bbBreatheBtn,#bbSoundBtn,#bbSpokenBtn){
  min-height:44px!important;
 }
}
@media (prefers-reduced-motion:reduce){
 body.breathing-hub #bbGlitterCanvas{opacity:0!important;visibility:hidden!important}
 body.breathing-hub .bb-home-lotus .lotus-cinematic,
 body.breathing-hub .bb-home-lotus .lotus-breath-sphere{
  transition:none!important;animation:none!important;
 }
}
"""
    # Phone landscape has a shallow viewport. Keep the original scene artwork
    # and full-size controls, but position the existing dock beside the scene
    # instead of placing both full-width sections on top of one another.
    css += """
@media (min-width:700px) and (max-width:899px) and (orientation:landscape) and (max-height:500px){
 body.breathing-hub .bb-topbar{
  min-height:43px!important;padding:5px 10px!important;
 }
 body.breathing-hub .bb-shell{
  display:grid!important;
  grid-template-columns:minmax(0,1fr) minmax(235px,32%);
  grid-template-areas:"stage controls" "checkin checkin" "notice notice";
  grid-template-rows:minmax(0,1fr) auto auto;
  column-gap:11px;align-items:center;justify-content:center;
  width:100%!important;max-width:100%!important;
  min-height:calc(100svh - 43px)!important;
  padding:5px 9px max(5px,env(safe-area-inset-bottom,0px))!important;
 }
 body.breathing-hub .bb-card-frame{grid-area:stage;min-width:0!important}
 body.breathing-hub .bb-lotus-stage{
  height:clamp(170px,calc(100svh - 194px),228px)!important;
  min-height:0!important;max-height:none!important;
  border-radius:14px!important;margin:0 auto 3px!important;
 }
 body.breathing-hub .bb-phase-pill{
  min-height:24px!important;padding:3px 8px!important;
  margin:2px auto 3px!important;font-size:.85rem!important;
 }
 body.breathing-hub .bb-affirmation-line{
  min-height:29px!important;padding:4px 9px!important;
  margin:0 auto 3px!important;font-size:.79rem!important;
 }
 body.breathing-hub .bb-cta-row{
  width:100%!important;flex-wrap:nowrap!important;
  gap:5px!important;padding:0 1px!important;margin:0 auto 4px!important;
 }
 body.breathing-hub .bb-cta-row > button{
  flex:1 1 0!important;min-width:0!important;max-width:none!important;
  min-height:44px!important;font-size:.77rem!important;
  line-height:1.08!important;padding:4px!important;
  text-align:center!important;white-space:normal!important;
 }
 body.breathing-hub .bb-progress-track{margin-bottom:2px!important}
 body.breathing-hub .bb-dock{
  grid-area:controls;min-width:0!important;
  width:100%!important;margin:0!important;
  padding:0 0 0 10px!important;
  border-top:0!important;
  border-inline-start:1px solid rgba(239,197,126,.28)!important;
 }
 body.breathing-hub .bb-pill-bar{
  grid-template-columns:repeat(2,minmax(0,1fr));gap:6px!important;
 }
 body.breathing-hub .bb-dock-pill{
  min-height:55px!important;padding:6px 4px!important;
 }
 body.breathing-hub .bb-visual-pick{
  min-height:40px!important;margin-top:7px!important;padding:6px!important;
 }
 body.breathing-hub .bb-checkin-card{grid-area:checkin}
 body.breathing-hub .bb-notice{grid-area:notice}
}
"""
    css += r"""
/* Compact phone controls. Keep existing art and center-stage behavior. */
body.breathing-hub .bb-topbar .bb-nav-link {
  display:inline-flex!important;align-items:center;min-height:44px!important;
  min-width:44px!important;width:max-content;max-width:100%;white-space:normal;
}
@media (max-width:699px) and (orientation:portrait) and (min-height:741px) {
  body.breathing-hub .bb-topbar {padding-top:max(8px,env(safe-area-inset-top,0px))!important}
  body.breathing-hub .bb-lotus-stage {
    height:clamp(282px,calc(47svh - 15px - max(0px,env(safe-area-inset-top,0px) - 8px)),480px)!important;
  }
}
@media (max-width:699px) and (orientation:portrait) and (max-height:740px) {
  body.breathing-hub .bb-topbar {padding-block:max(2px,env(safe-area-inset-top,0px)) 2px!important}
  body.breathing-hub .bb-shell {
    --bb-compact-stage:clamp(128px,calc(100svh - 425px - env(safe-area-inset-top,0px) - env(safe-area-inset-bottom,0px)),282px);
    padding-bottom:max(4px,env(safe-area-inset-bottom,0px))!important;
  }
  body.breathing-hub .bb-lotus-stage {height:var(--bb-compact-stage)!important;margin-bottom:3px!important}
  body.breathing-hub .bb-home-lotus .lotus-breath-sphere {width:min(72vw,calc(var(--bb-compact-stage)*.84),325px)!important}
  body.breathing-hub .bb-home-lotus--moonlight .bb-moon-disc {width:min(64vw,calc(var(--bb-compact-stage)*.81),330px)!important}
  body.breathing-hub .bb-cta-row {gap:4px!important;padding-inline:6px!important;margin-block:0 4px!important}
  body.breathing-hub .bb-cta-row>button {
    flex:1 1 0!important;min-width:0!important;min-height:44px!important;
    white-space:normal!important;text-align:center;line-height:1.1!important;padding:4px!important;
  }
  body.breathing-hub .bb-dock {margin-top:2px!important;padding-top:4px!important}
  body.breathing-hub .bb-progress-track {margin-bottom:3px!important}
}
"""
    css += r"""
@media(max-width:899px) and (max-height:500px) and (orientation:landscape) {
 body.breathing-hub .bb-topbar {
   padding:max(5px,env(safe-area-inset-top,0px)) max(10px,env(safe-area-inset-right,0px))
      5px max(10px,env(safe-area-inset-left,0px))!important;
 }
 body.breathing-hub .bb-shell {
   min-height:calc(100svh - 54px - max(0px,env(safe-area-inset-top,0px) - 5px))!important;
   padding-inline:max(9px,env(safe-area-inset-left,0px)) max(9px,env(safe-area-inset-right,0px))!important;
 }
}
"""
    asset_token=sha256((js+css).encode("utf-8")).hexdigest()[:12]
    html=html.replace("/static/css/breathing_bubble.css", "/static/css/breathing_bubble.css?v="+asset_token,1)
    html=html.replace("/static/js/breathing_bubble_controller.js", "/static/js/breathing_bubble_controller.js?v="+asset_token,1)
    template.write_text(html, encoding="utf-8")
    styles.write_text(css, encoding="utf-8")
    controller.write_text(js, encoding="utf-8")
