#!/usr/bin/env python3
"""Generate ANEIRA's internal visual contract and scoped reference CSS.
No network, repository edits, or deployments. Integrate using existing DOM roles.
Usage: python aneira_visual_standard.py --out ./aneira-visual-contract
"""
import argparse
import json
from pathlib import Path

THEMES = {
    'amethyst': dict(reserved='#36163D', environment='#36163D #45174C #52155C #76368A'.split(), core='#200D21 #2D1133 #36163D #45174C #52155C #76368A #B463D0 #F3B4CF'.split(), ink='#36112F', muted='#5A364D', edge='#FAECDF', accent='#45174C #36163D #2D1133 #36163D #45174C'.split(), action='#76368A #52155C #45174C #36163D #2D1133 #200D21'.split()),
    'botanical': dict(reserved='#153D2E', environment='#153D2E #1C503C #21674F #328568'.split(), core='#081F18 #102D23 #153D2E #1C503C #21674F #328568 #65B79A #B8D7C7'.split(), ink='#153D2E', muted='#405A4C', edge='#FAECDF', accent='#1C503C #153D2E #102D23 #153D2E #1C503C'.split(), action='#328568 #21674F #1C503C #153D2E #102D23 #081F18'.split()),
    'burgundy': dict(reserved='#780B27', environment='#780B27 #880E30 #9B1537 #A71B3D'.split(), core='#380410 #490615 #710B27 #880E30 #9B1537 #780B27 #B82548 #EFB8B4'.split(), ink='#651024', muted='#793C45', edge='#FAECDF', accent='#A71B3D #720921 #470415'.split(), action='#A81B40 #790923 #4B0416'.split(), additional='#8B1030 #67071E #3B0312'.split()),
    'charcoal': dict(reserved='#343438', environment='#343438 #414145 #515157 #646369'.split(), core='#141416 #242427 #343438 #414145 #515157 #696970 #3D3D42 #D3CECA'.split(), ink='#29282A', muted='#565254', edge='#FAECDF', accent='#646369 #38383C #1C1C1F'.split(), action='#64646A #3B3B40 #202023'.split(), additional='#555459 #333337 #171719'.split()),
}
METAL = '#68401D #B68A48 #FFF4D2 #D8B16A #91612E #FFE6B0 #B68A48 #FFF4D2 #91612E'.split()
NEUTRAL = '#FCEBE4 #FAECDF #F5E2CF #F5F3EE'.split()
GOLD = '#FFF4D2 #FFE6B0 #D8B16A #B68A48 #EEC5A0'.split()
EXTRA_METAL = ['#B18A6F', '#EEC5A0']
SCOPE = 'html[data-owner-four-originals="20261223"]'
# Just the approved homepage ornaments. These tokens are never painted on
# another tool or hub. All four palettes share the exact native geometry.
HOME_ORNAMENTS = (
    'flower-left','flower-right','welcome-divider','footer-flower','footer-left','footer-right',
    'streak-ornament','affirmation-left','affirmation-right','affirmation-landscape',
    'daily-landscape','achievement-landscape','favorite-landscape','favorite-landscape-2',
    'favorite-landscape-3','favorite-landscape-4','footer-center','affirmation-gem','wordmark-flourish',
)
HOME_ORNAMENT_ROOT = '/static/member-home/owner-home/ornaments'
VIEWPORT_REGION_POLICY = {'alignment':'equal-reserves','functional':'intrinsic-content','minimum':'maximum-device-safe-inset-or-outer-margin'}
DIM = {'header':44,'margin':8,'gutter':6,'gap':8,'padding':10,'cartouche':24,'radius':10,'border':2,'action':44,'display':20,'page_title':20,'component_title':16,'body':14,'input':16}

def gradient(colors, angle=145):
    return f'linear-gradient({angle}deg,' + ','.join(f'{c} {100*i/(len(colors)-1):g}%' for i,c in enumerate(colors)) + ')'

def build_css():
    parts = [f'''{SCOPE} {{
  --an-metal: linear-gradient(135deg,#68401D 0%,#B68A48 12%,#FFF4D2 25%,#D8B16A 38%,#91612E 51%,#FFE6B0 65%,#B68A48 77%,#FFF4D2 90%,#91612E 100%);
  --an-rail: linear-gradient(90deg,transparent 0%,#B68A48 20%,#FFE6B0 50%,#D8B16A 75%,#91612E 100%);
  --an-gold-action: radial-gradient(ellipse at 50% 20%,#FFF4D2 0%,#FFE6B0 48%,#D8B16A 78%,#B68A48 100%);
  --an-frame-shadow: inset 0 0 0 .7px #FFF4D2,inset 0 2px 5px rgb(255 244 210 / .72),inset 0 -1px 2px rgb(145 97 46 / .24),0 1px 2px rgb(104 64 29 / .26),0 3px 5px rgb(104 64 29 / .12);
  --an-enamel-shadow: inset 0 0 0 .7px #FFF4D2,inset 0 3px 5px rgb(255 244 210 / .30),0 1px 2px rgb(104 64 29 / .30),0 3px 5px rgb(104 64 29 / .14);
  --an-enamel: radial-gradient(ellipse at 46% -20%,var(--an-core-5) 0%,transparent 54%),radial-gradient(ellipse at 54% 113%,var(--an-core-5) 0%,transparent 46%),linear-gradient(178deg,var(--an-core-4) 0%,var(--an-core-1) 32%,var(--an-core-2) 64%,var(--an-core-3) 90%,var(--an-core-5) 100%);
  --an-ivory: radial-gradient(ellipse at 50% 42%,#F5F3EE 0%,#FAECDF 40%,#FCEBE4 65%,#F5E2CF 92%,#EEC5A0 110%);
  --an-canvas: radial-gradient(ellipse at 50% 28%,#F5F3EE 0%,#FAECDF 45%,#FCEBE4 72%,#F5E2CF 100%);
  --an-paper: var(--an-ivory);
  --an-affirm-paper: radial-gradient(ellipse at 50% 45%,#FFF4D2 0%,#FAECDF 39%,#FFE6B0 70%,#D8B16A 96%);
  /* Master material recipes, shared by all four palettes. The homepage is
     the only consumer of this approval candidate; other pages retain their
     current visual contract until the owner approves the final material. */
  --an-master-metal: radial-gradient(ellipse at 30% 0%,#FFF4D2 0%,transparent 28%) border-box,radial-gradient(ellipse at 72% 100%,#FFE6B0 0%,transparent 28%) border-box,linear-gradient(135deg,#68401D 0%,#B68A48 12.5%,#FFF4D2 25%,#D8B16A 37.5%,#91612E 50%,#FFE6B0 62.5%,#B68A48 75%,#FFF4D2 87.5%,#91612E 100%);
  --an-master-rail: linear-gradient(180deg,#68401D 0%,#FFF4D2 24%,#B68A48 48%,#FFE6B0 68%,#91612E 100%);
  --an-master-surface: radial-gradient(ellipse at 50% 41%,#F5F3EE 0%,#FAECDF 46%,#FCEBE4 71%,#F5E2CF 94%,#EEC5A0 111%);
  --an-master-canvas: radial-gradient(ellipse at 50% 46%,#F5F3EE 3%,#FAECDF 46%,#FCEBE4 75%,#F5E2CF 100%);
  --an-master-affirm: radial-gradient(ellipse at 50% 46%,#FFF4D2 0%,#F5F3EE 25%,#FAECDF 50%,#F5E2CF 76%,#EEC5A0 100%);
  --an-master-gold-control: radial-gradient(ellipse at 46% 14%,#FFF4D2 0%,#FAECDF 24%,#FFE6B0 54%,#D8B16A 80%,#B68A48 100%);
  --an-master-frame-shadow: inset 0 0 0 .65px #FFF4D2,inset 0 1.5px 2px #EEC5A0,inset 0 -1.5px 2.5px rgb(177 138 111 / .52),0 1px 1.5px rgb(104 64 29 / .40),0 3px 5px rgb(104 64 29 / .19);
  --an-master-enamel-shadow: inset 0 0 0 .65px #FFF4D2,inset 0 1.5px 2px rgb(255 244 210 / .56),inset 0 -2px 3px rgb(104 64 29 / .30),0 1px 2px rgb(104 64 29 / .42),0 3px 5px rgb(104 64 29 / .18);
  --an-master-enamel: radial-gradient(ellipse at 28% -35%,var(--an-env-highlight) 0%,transparent 64%) padding-box,radial-gradient(ellipse at 74% 122%,var(--an-env-primary) 0%,transparent 65%) padding-box,linear-gradient(180deg,var(--an-env-support) 0%,var(--an-core-3) 24%,var(--an-core-1) 54%,var(--an-core-2) 78%,var(--an-env-outer) 100%);
  --an-master-environment: radial-gradient(ellipse at 50% 50%,var(--an-env-highlight) 0%,var(--an-env-primary) 38%,var(--an-env-support) 72%,var(--an-env-outer) 100%);
  --an-master-contact: 0 -3px 12px rgb(104 64 29 / .22),0 4px 12px rgb(104 64 29 / .28);
  --an-highlight: {GOLD[0]};
  --an-gold: #B68A48;
  --an-display: "Playfair Display", Georgia, serif;
  --an-ui: "Inter", sans-serif;
  --an-header-h: 44px; --an-margin: 8px; --an-gutter: 6px;
  /* Equal top and bottom reserved bands; no fixed illustrative pixel counts. */
  --an-reserve-min: max(var(--an-margin),env(safe-area-inset-top,0px),env(safe-area-inset-bottom,0px));
  --an-gap: 8px; --an-pad: 10px; --an-cartouche-h: 24px;
  --an-radius: 10px; --an-rim: 2px; --an-action-h: 44px;
  --an-welcome-size: 20px; --an-page-size: 20px;
  --an-component-size: 16px; --an-body-size: 14px; --an-input-size: 16px;
  background: var(--an-canvas); color: var(--an-ink);
  color-scheme: light;
}}''']
    for name, t in THEMES.items():
        props = {**{f'core-{i+1}': c for i,c in enumerate(t['core'])}, **{f'env-{k}': v for k,v in zip(('outer','support','primary','highlight'),t['environment'])}, 'ink':t['ink'], 'muted':t['muted'],'edge':t['edge'],'reserved-color':t['reserved'],'soft':t['core'][-1],'brand':'var(--an-enamel)','cta':'var(--an-enamel)'}
        for ornament in HOME_ORNAMENTS:
            folder = 'burgundy' if ornament in ('affirmation-left','affirmation-right') else name
            props[f'home-{ornament}'] = f'url("{HOME_ORNAMENT_ROOT}/{folder}/{ornament}.webp")'
        parts.append(f'{SCOPE}[data-aneira-theme="{name}"] {{\n' + '\n'.join(f'  --an-{k}: {v};' for k,v in props.items())+'\n}')
    # Map these explicit presentation roles onto existing native elements. No global selectors.
    rules = {
      'body': 'margin:0; min-height:100vh; min-height:100dvh; background:var(--an-canvas); color:var(--an-ink); font:400 var(--an-body-size)/1.4 var(--an-ui);',
      '[data-an-role="shell"]': 'box-sizing:border-box; min-height:100vh; min-height:100dvh; display:flex; flex-direction:column; padding:max(var(--an-margin),env(safe-area-inset-top,0px)) max(var(--an-margin),env(safe-area-inset-right,0px)) max(var(--an-margin),env(safe-area-inset-bottom,0px)) max(var(--an-margin),env(safe-area-inset-left,0px)); background:var(--an-canvas);',
      '[data-an-role="header"]': 'flex:0 0 auto; min-height:var(--an-header-h); display:flex; align-items:center; justify-content:space-between; gap:var(--an-gutter); padding-inline:var(--an-pad);',
      '[data-an-role="main"]': 'flex:1 0 auto; min-width:0; display:flex; flex-direction:column; gap:var(--an-gap); padding-block:var(--an-gap);',
      '[data-an-role="footer"]': 'flex:0 0 auto; margin-top:var(--an-gap); position:static; padding:6px var(--an-pad);',
      ':is([data-an-role="header"],[data-an-role="footer"],[data-an-role="primary"],[data-an-role="cartouche"])': 'border:var(--an-rim) solid transparent; background:var(--an-cta) padding-box,var(--an-metal) border-box; color:var(--an-highlight); border-radius:var(--an-radius);',
      ':is([data-an-role="card"],[data-an-role="nested"],[data-an-role="secondary"],[data-an-role="affirmation"])': 'box-sizing:border-box; min-width:0; border:var(--an-rim) solid transparent; background:var(--an-paper) padding-box,var(--an-metal) border-box; color:var(--an-ink); border-radius:var(--an-radius); padding:var(--an-pad); box-shadow:var(--an-frame-shadow);',
      '[data-an-role="nested"]': 'border-width:var(--an-rim); box-shadow:none;',
      '[data-an-role="affirmation"]': 'background:var(--an-affirm-paper) padding-box,var(--an-metal) border-box; color:var(--an-ink); font-family:var(--an-display); font-style:italic;',
      '[data-an-role="cartouche"]': 'min-height:var(--an-cartouche-h); box-sizing:border-box; display:flex; align-items:center; justify-content:center; padding:0 var(--an-pad); font:600 var(--an-body-size)/1.2 var(--an-display); border-radius:var(--an-radius);',
      '[data-an-role="divider"]': 'height:2px; border:0; background:var(--an-metal); flex:none;',
      '[data-an-role="grid"]': 'display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:var(--an-gutter);',
      '[data-an-role="favorites"]': 'display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:var(--an-gutter);',
      ':is([data-an-role="primary"],[data-an-role="secondary"])': 'min-height:var(--an-action-h); border-radius:var(--an-radius); box-sizing:border-box; padding:6px var(--an-pad); font:600 var(--an-body-size)/1.2 var(--an-ui); overflow-wrap:anywhere;',
      '[data-an-role="welcome"]': 'font:italic 600 var(--an-welcome-size)/1.15 var(--an-display); margin:0; color:var(--an-ink);',
      '[data-an-role="page-title"]': 'font:600 var(--an-page-size)/1.2 var(--an-display); margin:0; color:var(--an-ink);',
      '[data-an-role="component-title"]': 'font:600 var(--an-component-size)/1.25 var(--an-display); margin:0; color:var(--an-ink); overflow-wrap:anywhere;',
      '[data-an-role="input"]': 'box-sizing:border-box; min-height:44px; min-width:0; max-width:100%; font:400 var(--an-input-size)/1.4 var(--an-ui); background:var(--an-paper) padding-box,var(--an-metal) border-box; color:var(--an-ink); border:var(--an-rim) solid transparent; border-radius:var(--an-radius); padding:var(--an-pad);',
      ':is(button,a,input,textarea,select):focus-visible': 'outline:2px solid var(--an-ink); outline-offset:2px;',
    }
    parts += [f'{SCOPE} {selector} {{ {decl} }}' for selector,decl in rules.items()]
    parts.append(f'@media (max-width:359px) {{ {SCOPE} [data-an-role="favorites"] {{ grid-template-columns:repeat(2,minmax(0,1fr)); }} }}')
    return ('@layer aneira-reset, aneira-legacy, aneira-tokens, aneira-owner-native, aneira-utilities;\n'
            '@layer aneira-tokens {\n' + '\n\n'.join(parts) + '\n}\n')

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--out',type=Path,default=Path('aneira-visual-contract')); args=p.parse_args()
    css=build_css()
    assert len(THEMES)==4 and len(METAL)==9
    assert '--an-affirm-paper: radial-gradient' in css
    assert 'color:var(--an-ink); font-family:var(--an-display)' in css
    assert 'min-height:100dvh' in css and 'margin-top:var(--an-gap); position:static' in css
    args.out.mkdir(parents=True,exist_ok=True)
    (args.out/'owner-visual-standard.css').write_text(css,encoding='utf-8')
    (args.out/'owner-visual-standard.json').write_text(json.dumps(dict(themes=THEMES,metal=METAL,extra_metal=EXTRA_METAL,neutral=NEUTRAL,gold_action=GOLD,mobile_px=DIM,viewport_regions=VIEWPORT_REGION_POLICY,scope=SCOPE,notes=['Map data-an-role to existing controls, never replace functionality.','The scope marker must be restricted to approved internal pages.','Preserve public pages; remove obsolete internal styling at source.','Approved Burgundy geometry is common across all four palettes. Homepage ornaments are scoped separately from universal materials.']),indent=2)+'\n',encoding='utf-8')
    print('Generated scoped CSS and numerical contract. Integration and browser verification remain required.')
if __name__=='__main__': main()
