"""Computed-style contract for specifically mapped native branded surfaces.
A route with no mapped visible selectors is UNASSESSED, never visually passed.
The browser's rendered fonts, effective gradient and native text are checked,
not just presence of a CSS link. Artistic quality still requires screenshot review.
"""
def check_visual_contract(page, theme):
    return page.evaluate("""theme=>{
      const root=document.documentElement, mode=root.dataset.aneiraMode;
      const checks=[];
      const visible=e=>{let r=e.getBoundingClientRect(),s=getComputedStyle(e);return r.width>0&&r.height>0&&s.display!=='none'&&s.visibility!=='hidden'&&s.opacity!=='0'};
      const check=(sel,kind,pseudo=null)=>{
        const matches=[...document.querySelectorAll(sel)].filter(visible);
        for(const e of matches){
          const s=getComputedStyle(e,pseudo), value=kind==='font'?s.fontFamily:kind==='ui'?s.fontFamily:kind==='native-label'?s.content:s.backgroundImage;
          const rgb=theme==='botanical'?['23, 61, 50','52, 89, 74','0, 102, 94','16, 45, 39','9, 37, 29','22, 83, 62','49, 128, 93','11, 43, 34','57, 131, 99','21, 87, 63','14, 49, 40']:theme==='charcoal'?['23, 25, 29','38, 38, 42','13, 14, 18','53, 57, 68','90, 96, 106','20, 21, 26','61, 66, 77','96, 96, 103','98, 103, 115','62, 66, 76','25, 27, 35']:['53, 19, 78','99, 39, 138','96, 35, 136','33, 11, 53','27, 9, 44','70, 21, 93','116, 49, 149','32, 9, 44','128, 65, 160','77, 27, 104','40, 14, 64'];
          const pass=kind==='font'?value.includes('Playfair Display'):kind==='ui'?value.includes('Inter'):kind==='native-label'?value!=='none'&&value!=='normal'&&value!=='""':kind==='paper'?value.includes('gradient')&&(!value.includes('url(')):value.includes('gradient')&&rgb.some(x=>value.includes(x))&&!value.includes('data:image');
          checks.push({selector:sel,kind,pseudo,value:value.slice(0,500),pass});
        }
      };
      if(mode==='specialized'){
        const tonal=getComputedStyle(root).getPropertyValue('--an-forest').trim().toLowerCase();
        const expected={amethyst:'#35134e',botanical:'#17412e',charcoal:'#31303b'};
        checks.push({kind:'selected-specialized-theme',value:root.dataset.aneiraTheme,pass:root.dataset.aneiraTheme===theme});
        checks.push({kind:'specialized-theme-foreground',value:tonal,pass:tonal===expected[theme]});
        const artwork=document.querySelector('#gh-approved-home .gh-art img,#dv-approved-mobile .dv-x-art img');
        if(artwork&&visible(artwork)){
          const styled=getComputedStyle(artwork);
          checks.push({kind:'specialized-art-preserved',value:styled.content,pass:styled.content.includes('/static/luxury/art/'+theme+'/')});
        }
        return {status:'checked',checks,pass:checks.every(x=>x.pass)};
      }
      check('.ar-header-art','theme');check('.ar-footer-art','theme');
      check('.ar-header-art','font','::before');check('.ar-page-title','font');
      check('.mh-exact-home .mh-extract-header','theme');check('.mh-exact-home .mh-extract-lotus','theme');
      check('.mh-exact-home .mh-extract-header>a:first-of-type','native-label','::after');
      check('.mh-exact-home .mh-mobile-copy strong','font');
      check('.ac-home-nav a','theme');check('.ac-engine-header','theme');check('.ac-engine-brand','theme');
      check('.ac-engine-brand .ac-brand-hit','font','::after');
      check('#home.ac-v2 .ac-card','theme');check('#home.ac-v2 .ac-submit','theme');check('#home.ac-v2 .ac-intro','paper');
      check('.lg-live-tab.selected','theme');check('.lg-live-card','paper');
      check('.lg-wide-create','theme');check('.lg-empty-message','ui');
      check('body[data-sessions-master=hub] > main > header','theme');
      check('.sm-hub-name','font');check('.sm-hub-intro','font');
      check('body:has(#panel-shuffle)>.topbar','theme');
      check('body:has(#panel-shuffle) .rumination-tool-nav a,body:has(#panel-shuffle) .rumination-tool-nav button','theme');
      check('body:has(#emotionText):has(.rc-master)>.topbar','theme');
      check('body:has(#emotionText):has(.rc-master) .rumination-tool-nav a','theme');
      check('.bb-topbar','theme');check('.bb-title','font');
      check('.ss-chrome > header,.ss-chrome > .topbar','theme');
      check('.account>header','theme');check('.account h1','font');
      check('.pattern-luxe .report-section,.pattern-luxe .metric-box,.pattern-luxe .activity-row','paper');
      check('.pattern-luxe .am-export-actions button','theme');
      check('.pattern-luxe h1','font');
      if(mode==='public'){check('h1','font');check('a[href*="/login"]','theme');
        if(['login','contact'].includes(root.dataset.aneiraSurface)){check('form','theme');check('form button[type=submit]','theme');}
      }
      const nav=[...document.querySelectorAll('.ac-engine-brand a,.mh-extract-header>a')].filter(visible);
      for(let i=0;i<nav.length;i++)for(let j=i+1;j<nav.length;j++){
        const a=nav[i].getBoundingClientRect(),b=nav[j].getBoundingClientRect();
        const overlap=Math.max(0,Math.min(a.right,b.right)-Math.max(a.left,b.left))*Math.max(0,Math.min(a.bottom,b.bottom)-Math.max(a.top,b.top));
        checks.push({kind:'navigation-overlap',selector:[nav[i].className,nav[j].className],value:overlap,pass:overlap<=2});
      }
      if(checks.length)checks.push({kind:'selected-theme',value:root.dataset.aneiraTheme,pass:root.dataset.aneiraTheme===theme});
      return {status:checks.length?'checked':'unassessed',checks,pass:checks.length?checks.every(x=>x.pass):null};
    }""",theme)
