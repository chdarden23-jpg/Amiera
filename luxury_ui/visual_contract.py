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
          const rgb=theme==='burgundy'?['56, 4, 16','73, 6, 21','113, 11, 39','139, 16, 48','103, 7, 30','59, 3, 18','168, 27, 64','121, 9, 35','75, 4, 22']:['20, 20, 22','36, 36, 39','52, 52, 56','85, 84, 89','51, 51, 55','23, 23, 25','100, 100, 106','59, 59, 64','32, 32, 35'];
          const pass=kind==='font'?value.includes('Playfair Display'):kind==='ui'?value.includes('Inter'):kind==='native-label'?value!=='none'&&value!=='normal'&&value!=='""':kind==='paper'?value.includes('gradient')&&(!value.includes('url(')):value.includes('gradient')&&rgb.some(x=>value.includes(x))&&!value.includes('data:image');
          checks.push({selector:sel,kind,pseudo,value:value.slice(0,500),pass});
        }
      };
      if(mode==='specialized'){
        checks.push({kind:'specialized-palette',value:root.dataset.aneiraTheme,pass:root.dataset.aneiraTheme===theme});
        return {status:'checked',checks,pass:checks.every(x=>x.pass)};
      }
      check('.ar-header-art','theme');check('.ar-footer-art','theme');
      check('.ar-header-art','font','::before');check('.ar-page-title','font');
      check('.mh-exact-home .mh-extract-header','theme');check('.mh-exact-home .mh-extract-lotus','theme');
      if(document.querySelector('.an-native-home')){
        const brand=document.querySelector('.an-home-brand');
        checks.push({kind:'native-brand',pass:!!brand&&visible(brand)&&brand.textContent.trim()==='ANEIRA'});
        check('.an-home-brand','font');check('.mh-extract-affirmation','paper');check('.mh-extract-daily .an-home-card','paper');
        const streak=document.querySelector('.an-home-streak');
        checks.push({kind:'streak-contrast',pass:!!streak&&visible(streak)&&getComputedStyle(streak).color===getComputedStyle(document.querySelector('.mh-extract-affirmation')).color});
      }else check('.mh-exact-home .mh-extract-header>a:first-of-type','native-label','::after');
      check('#dc-locked .panel','paper');check('#dc-locked h1','font');check('#dc-locked #submit','theme');
      check('#am-v2 .am-v2-board','theme');check('#am-v2 .am-v2-question h2','font');check('#am-v2 .am-v2-question','paper');
      check('.rc-master .rc-writing-panel','paper');check('.rc-master .rc-title-sr','font');check('#analyzeEmotion','theme');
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
