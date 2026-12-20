/**
 * ANEIRA Sleep Suite — Cinematic Image + Motion Renderer v5: all 66 atmosphere profiles.
 * 66 independent, scene-specific image plates. Built-in real animations:
 * rain, storm flashes, wave shimmer, cascading falls, fog, foliage, snow,
 * embers, train-window rain, star parallax, meteors and aurora drift.
 * Only controls keep brand colors; all scenic plates have natural palettes.
 * Completely separate from the standalone Interactive Breathing Bubble.
 */
(function(global){'use strict';
 const TAU=Math.PI*2;
 const clamp=(v,a,b)=>Math.max(a,Math.min(b,v));
 const seed=(s)=>{let n=2166136261;for(let i=0;i<s.length;i++){n^=s.charCodeAt(i);n=Math.imul(n,16777619);}return n>>>0;};
 const seeded=(s)=>{let n=seed(s);return()=>{n^=n<<13;n^=n>>>17;n^=n<<5;return(n>>>0)/4294967296;};};
 const pos=(n,size)=>n*size;
 class SleepVisualEngine{
  constructor(canvas){
   this.canvas=canvas;this.ctx=canvas.getContext('2d',{alpha:false,desynchronized:true});
   this.env=null;this.image=null;this.cache=new Map();this.depthCache=new Map();this.depthLayers=null;this.w=390;this.h=780;this.dpr=1;
   this.rafId=null;this.last=0;this.time=0;this.active=true;this.blackout=false;
   this.dimmerLevel=1;this.amber=true;this.pulseFlash=0;this.emberBoost=0;
   this.particles=[];this.fog=[];this.rng=Math.random;this.phase=0;
   this.motionQuery=global.matchMedia?.('(prefers-reduced-motion: reduce)');this.lowMotion=!!this.motionQuery?.matches;this.motionQuery?.addEventListener?.('change',e=>{this.lowMotion=e.matches;this.pulseFlash=0;this.emberBoost=0;this.stop();this.render(0);if(!this.lowMotion)this.start();});
   this._onResize=()=>this.resize();this._visibility=()=>{if(document.hidden){this.stop();}else if(!this.blackout){this.start();}};
   global.addEventListener('resize',this._onResize,{passive:true});
   document.addEventListener('visibilitychange',this._visibility);
   if('ResizeObserver' in global)new ResizeObserver(()=>this.resize()).observe(canvas);
   this.resize();
  }
  resize(){const rect=this.canvas.getBoundingClientRect();this.w=Math.max(1,rect.width||innerWidth);this.h=Math.max(1,rect.height||innerHeight);
   this.dpr=Math.min(devicePixelRatio||1,1.45);this.canvas.width=Math.round(this.w*this.dpr);this.canvas.height=Math.round(this.h*this.dpr);
   this.ctx.setTransform(this.dpr,0,0,this.dpr,0,0);this._seed();if(this.blackout)this.paintBlack();else this.render(0);
  }
  _seed(){let rand=seeded(this.env?.id||'aneira');this.rng=rand;this.phase=rand()*TAU;
   this.particles=Array.from({length:170},(_,i)=>({x:rand(),y:rand(),s:.24+rand()*.95,
    a:.14+rand()*.7,r:.5+rand()*1.9,p:rand()*TAU,l:.02+rand()*.065,v:rand()*2.6+.5,index:i}));
   this.fog=Array.from({length:12},()=>({x:rand(),y:.45+rand()*.5,r:.12+rand()*.24,a:.045+rand()*.075,v:.003+rand()*.005}));
  }
  _artUrl(env){return env?.visual?.image_url||('/static/images/sleep_scenes/'+encodeURIComponent(env?.id||'')+'.webp');}
  _preload(env){
   const url=this._artUrl(env);if(this.cache.has(url))return this.cache.get(url);
   const img=new Image();img.decoding='async';
   const entry={img,loaded:false,failed:false};this.cache.set(url,entry);
   img.onload=()=>{entry.loaded=true;if(this.env&&url===this._artUrl(this.env))this.render(0);};
   img.onerror=()=>{entry.failed=true;};
   img.src=url;
   if(this.cache.size>10){const oldest=this.cache.keys().next().value;if(oldest!==url)this.cache.delete(oldest);}
   return entry;
  }
  setEnvironment(env){this.env=env;this.time=0;this.last=0;this._seed();this.image=this._preload(env);this._preloadDepth(env);this.render(0);}
  _preloadDepth(env){
   // Each of ANEIRA's 66 scenes has two scene-derived alpha mattes. These are
   // independently moving perspective planes above the original full scenic plate.
   // Offline generated, self-hosted WebP assets. No remote render service.
   const id=env?.id;if(!id){this.depthLayers=null;return;}
   if(this.depthCache.has(id)){this.depthLayers=this.depthCache.get(id);return;}
   const item={id,ready:false,mid:null,near:null,failed:false,loaded:0};
   this.depthLayers=item;this.depthCache.set(id,item);
   ['mid','near'].forEach((kind)=>{
      const img=new Image(); img.decoding='async';
      img.onload=()=>{item[kind]=img;item.loaded++;item.ready=item.loaded===2;
        if(this.env?.id===id)this.render(0);};
      img.onerror=()=>{item.failed=true;};
      img.src='/static/images/sleep_scenes/'+encodeURIComponent(id)+'__'+kind+'.webp';
   });
   // Limit decoded RGBA overlay memory on older iPhones.
   if(this.depthCache.size>4){for(const k of this.depthCache.keys()){
      if(k!==id){this.depthCache.delete(k);break;}
   }}
  }
  _parallax(c){
    const item=this.depthLayers;
    if(!item||item.id!==this.env?.id||!item.ready||this.lowMotion)return;
    const t=this.time;
    const realm=this.env.realm;
    // Natural camera drift is not a breathing pulse. Different directions and speeds
    // across depth layers generate actual foreground/background occlusion and motion.
    const amp=(realm==='psychoacoustic_beds')?.55:(realm==='celestial_space'?.9:1);
    const dx=Math.sin(t*.15+this.phase)*amp;
    const dy=Math.sin(t*.095+this.phase*.61)*amp;
    const draw=(img,depth)=>{
      const scale=Math.max(this.w/img.naturalWidth,this.h/img.naturalHeight);
      const overscan=1.045+depth*.013;
      const dw=img.naturalWidth*scale*overscan,dh=img.naturalHeight*scale*overscan;
      const x=(this.w-dw)/2+dx*depth*3.4;
      const y=(this.h-dh)/2+dy*depth*2.8;
      c.drawImage(img,x,y,dw,dh);
    };
    // Two extra planes, both physically offset from scenic background.
    draw(item.mid,1);
    draw(item.near,2.3);
  }
  setDisplayOptions({dimmerLevel,circadianAmber}={}){
   if(typeof circadianAmber==='boolean')this.amber=circadianAmber;
   if(typeof dimmerLevel==='number')this.dimmerLevel=clamp(dimmerLevel,0,1);
   const was=this.blackout;this.blackout=this.dimmerLevel<=.005;
   if(this.blackout){this.stop();this.paintBlack();}
   else{if(was)this.start();this.render(0);}
  }
  triggerPulse(kind,power=.45){if(this.lowMotion)return;if(kind==='lightning')this.pulseFlash=Math.min(.8,power);if(kind==='ember')this.emberBoost=Math.min(1,power);}
  paintBlack(){this.ctx.fillStyle='#000000';this.ctx.fillRect(0,0,this.w,this.h);}
  start(){if(this.rafId||this.blackout||document.hidden||this.lowMotion)return;
   const run=now=>{
    if(this.blackout||document.hidden||this.lowMotion){this.rafId=null;return;}
    // Stable 24 FPS is sufficient for sleep visuals and conserves phone battery.
    if(this.last&&now-this.last<41){this.rafId=requestAnimationFrame(run);return;}
    const dt=this.last?Math.min(.085,(now-this.last)/1000):.042;this.last=now;
    if(!this.lowMotion)this.time+=dt;
    this.render(dt);this.rafId=requestAnimationFrame(run);
   };
   this.rafId=requestAnimationFrame(run);
  }
  stop(){if(this.rafId)cancelAnimationFrame(this.rafId);this.rafId=null;this.last=0;}
  _plate(c){const entry=this.image;
   if(entry?.loaded&&entry.img.naturalWidth){
    const img=entry.img,scale=Math.max(this.w/img.naturalWidth,this.h/img.naturalHeight);
    // Slow camera drift helps the scene feel alive, but no breathing-like zoom pulses.
    const zoom=this.lowMotion?1:1.026;
    const dw=img.naturalWidth*scale*zoom,dh=img.naturalHeight*scale*zoom;
    const px=(this.w-dw)/2+(!this.lowMotion?Math.sin(this.time*.018+this.phase)*5:0);
    const py=(this.h-dh)/2+(!this.lowMotion?Math.sin(this.time*.011)*3:0);
    c.drawImage(img,px,py,dw,dh);
   }else{
    const g=c.createLinearGradient(0,0,0,this.h);g.addColorStop(0,'#142233');g.addColorStop(1,'#293342');c.fillStyle=g;c.fillRect(0,0,this.w,this.h);
   }
  }
  _line(c,x,y,xx,yy,color,width=1){c.strokeStyle=color;c.lineWidth=width;c.beginPath();c.moveTo(x,y);c.lineTo(xx,yy);c.stroke();}
  _rain(c,dt,id){const heavy=/heavy|monsoon|storm|squall|thunder/.test(id),gentle=/mist|drizzle|eaves|courtyard/.test(id);
   const count=heavy?165:gentle?65:105;
   for(let i=0;i<count;i++){
    const p=this.particles[i];let y=(p.y+this.time*(heavy?.69:.41)*p.s)%1;let x=(p.x-this.time*.032*p.s+3)%1;
    const len=pos(p.l*(heavy?1.2:.72),this.h);
    this._line(c,x*this.w,y*this.h,x*this.w-len*.17,y*this.h+len,`rgba(215,231,239,${p.a*(heavy?.52:.31)})`,p.r*.63);
   }
   // Large foreground glass droplets: refraction highlights and slow surface trail.
   for(let i=0;i<21;i++){
    const p=this.particles[i*5];const x=p.x*this.w,y=((p.y+this.time*.003*p.s)%1)*this.h;
    c.fillStyle=`rgba(222,238,240,${p.a*.16})`;c.beginPath();c.ellipse(x,y,1.1+p.r,3+p.r*2.2,0,0,TAU);c.fill();
    this._line(c,x,y+2,x-.7,y+7+p.r*2,`rgba(208,221,227,${p.a*.12})`,.8);
   }
   if(/lightning|thunder|storm|squall/.test(id)&&this.pulseFlash>.01){c.fillStyle=`rgba(215,226,250,${this.pulseFlash*.22})`;c.fillRect(0,0,this.w,this.h);}
  }
  _waterfall(c,dt){
   // Photographic waterfall plate: delicate moving highlights, no artificial
   // opaque ribbons. Clip animation to actual waterfall face and splash zone.
   const w=this.w,h=this.h,t=this.time;
   c.save();
   c.beginPath();
   c.moveTo(w*.32,h*.36);c.bezierCurveTo(w*.40,h*.31,w*.67,h*.32,w*.80,h*.37);
   c.lineTo(w*.78,h*.69);c.bezierCurveTo(w*.63,h*.77,w*.38,h*.76,w*.26,h*.68);
   c.closePath();c.clip();
   for(let i=0;i<82;i++){
    const p=this.particles[i];
    const x=w*(.30+p.x*.48), y=h*(.35+((p.y+t*(.105+p.s*.085))%1)*.39);
    const len=h*(.014+p.s*.025);
    const alpha=(.012+p.a*.055)*(0.75+0.25*Math.sin(t*1.8+p.p));
    this._line(c,x,y,x+Math.sin(p.p+t*.45)*1.5,y+len,
       `rgba(228,244,246,${alpha})`,Math.max(.5,p.r*.54));
   }
   c.restore();
   // Fine spray and soft refractive highlights near the basin.
   for(let i=0;i<42;i++){
    const p=this.particles[i+96];
    const phase=(p.y+t*(.022+p.s*.012))%1;
    const x=w*(.28+p.x*.45)+Math.sin(t*.5+p.p)*2;
    const y=h*(.72-phase*.09);
    const alpha=p.a*.095*(1-phase);
    c.fillStyle=`rgba(225,241,240,${alpha})`;
    c.beginPath();c.arc(x,y,.35+p.r*.48,0,TAU);c.fill();
   }
   // Slowly varying reflection ripples across the bottom pool.
   for(let i=0;i<38;i++){
    const p=this.particles[i+30];
    const y=h*(.75+p.y*.23);
    const x=w*((p.x+t*.008*p.s)%1);
    this._line(c,x,y,x+(6+p.s*24),y,`rgba(200,225,226,${.018+p.a*.045})`,.45+p.r*.22);
   }
  }
  _water(c,dt,id){if(/falls/.test(id)){this._waterfall(c,dt);return;}
   if(/river|creek/.test(id)){
    for(let i=0;i<70;i++){const p=this.particles[i];const yy=this.h*(.61+.39*((p.y+this.time*.07*p.s)%1));
     const xx=this.w*(.28+p.x*.44)+Math.sin(yy*.012)*28;
     this._line(c,xx,yy,xx+3+p.l*this.w*.65,yy+1,`rgba(211,239,240,${.07+p.a*.17})`,p.r*.56);}
   }else{
    const base=this.h*.59;
    for(let i=0;i<90;i++){
     const p=this.particles[i],yy=base+(this.h-base)*p.y;
     const xx=this.w*((p.x+.1*Math.sin(this.time*.13+p.p))%1);
     const sw=(9+96*p.y)*(.5+p.s*.4);
     this._line(c,xx,yy,xx+sw,yy+Math.sin(this.time*.7+i)*1.4,`rgba(201,225,229,${.025+.17*p.a})`,.7+p.r*.55);
    }
    // slow horizontal rolling foam at shoreline
    if(/tide|reef|cove|swell/.test(id))for(let layer=0;layer<4;layer++){
      const y=this.h*(.76+layer*.055)+Math.sin(this.time*.5+layer)*5;
      c.beginPath();for(let x=0;x<=this.w+8;x+=8){const yy=y+Math.sin(x*.019+this.time*.75+layer*1.6)*4;if(!x)c.moveTo(x,yy);else c.lineTo(x,yy);}
      c.strokeStyle=`rgba(224,236,239,${.05+layer*.025})`;c.lineWidth=1.3;c.stroke();
    }
   }
   this._mist(c,dt,.63,.08);
  }
  _mist(c,dt,yStart=.54,alpha=.07){
   for(const f of this.fog){let x=(f.x+this.time*f.v)%1*this.w,y=f.y*this.h;
    const rad=f.r*this.w;
    const g=c.createRadialGradient(x,y,0,x,y,rad);
    g.addColorStop(0,`rgba(217,228,215,${f.a*alpha/.07})`);g.addColorStop(1,'rgba(217,228,215,0)');
    c.fillStyle=g;c.fillRect(x-rad,y-rad,rad*2,rad*2);
   }
  }
  _forest(c,dt,id){
   // Every wilderness scene receives scene-relative movement: mist, forest wind,
   // drifting foliage, or snowfall. No breathing rhythms or generic full-screen circles.
   const W=this.w,H=this.h,t=this.time;
   const snow=/snow|winter|spruce/.test(id);
   const wet=/rain|redwood|fog|moss/.test(id);
   if(snow){
    for(let i=0;i<128;i++){
     const p=this.particles[i],x=((p.x+t*.007*p.s)%1)*W;
     const y=((p.y+t*(.015+.02*p.s))%1)*H;
     c.fillStyle=`rgba(237,246,250,${p.a*.62})`;
     c.beginPath();c.arc(x,y,.55+p.r*.68,0,TAU);c.fill();
    }
   }else if(/firefly|meadow/.test(id)){
    for(let i=0;i<28;i++){
     const p=this.particles[i],x=W*(.1+p.x*.8)+Math.sin(t*.25+p.p)*7;
     const y=H*(.38+p.y*.48)+Math.cos(t*.18+p.p)*6;
     const alpha=.05+p.a*(.16+.12*Math.sin(t*.7+p.p)**2);
     const rg=c.createRadialGradient(x,y,0,x,y,10+p.r*3);
     rg.addColorStop(0,`rgba(247,208,109,${alpha})`);rg.addColorStop(1,'rgba(247,208,109,0)');
     c.fillStyle=rg;c.fillRect(x-15,y-15,30,30);
    }
   }else if(/bamboo|autumn|birch|pine|alpine|owl|moss|redwood/.test(id)){
    // Fine swaying needle/leaves with individual phase; intentionally low-motion.
    for(let i=0;i<64;i++){
     const p=this.particles[i],x=W*p.x+Math.sin(t*.18+p.p)*2.6;
     const y=H*(.43+p.y*.43);
     const leafColor=/autumn|birch/.test(id)?'174,133,88':/bamboo/.test(id)?'126,170,117':'130,169,143';
     this._line(c,x,y,x+5+p.r*2,y-1,`rgba(${leafColor},${p.a*.08})`,.8);
    }
   }
   if(wet)this._mist(c,dt,.60,.065);
   else if(!snow)this._mist(c,dt,.68,.034);
   if(/rainforest|rain_canopy/.test(id))this._rain(c,dt,id);
   if(/camp|embers/.test(id))this._hearth(c,dt);
  }
  _cosmos(c,dt,id){
   for(let i=0;i<105;i++){const p=this.particles[i];const x=((p.x+this.time*.001*p.s)%1)*this.w,y=p.y*this.h*.86;
    const a=p.a*(.36+.25*Math.sin(this.time*.34*p.s+p.p));
    c.fillStyle=`rgba(244,244,230,${a})`;c.beginPath();c.arc(x,y,p.r*.8,0,TAU);c.fill();}
   if(/aurora/.test(id)){
    for(let k=0;k<23;k++){
     const yy=this.h*(.24+k*.009);c.beginPath();
     for(let x=0;x<=this.w+10;x+=10){const y=yy+Math.sin(x*.007+this.time*.14+k*.07)*24+Math.sin(x*.017-this.time*.10)*9;
      if(!x)c.moveTo(x,y);else c.lineTo(x,y);}
     c.strokeStyle=`rgba(102,255,193,${.016+.011*Math.sin(this.time*.29+k*.2)**2})`;c.lineWidth=2.0;c.stroke();
    }
   }else if(/perseid|starfield|solstice/.test(id)){
    const cycle=(this.time*.17)%1;
    if(cycle<.3){const x=(.72-cycle*.9)*this.w,y=(.2+cycle*.3)*this.h;
     this._line(c,x,y,x-39,y+25,`rgba(247,237,207,${.4*(1-cycle/.3)})`,1.5);}
   }else if(/nebula|astral/.test(id)){
    this._mist(c,dt,.42,.045);
   }else if(/saturn|cassini|orbit/.test(id)){
    // Sparse orbital dust drifting across planet silhouette.
    for(let i=0;i<35;i++){
     const p=this.particles[i],x=((p.x+this.time*.001*p.s)%1)*this.w,y=p.y*this.h;
     c.fillStyle=`rgba(240,219,172,${.07+p.a*.15})`;c.fillRect(x,y,1.2,1.2);}
   }
  }
  _hearth(c,dt){
   // Actual fire flicker and rising embers inside already illustrated fireplace.
   const x=this.w*.49,y=this.h*.63;
   const flicker=.65+.35*Math.abs(Math.sin(this.time*3.35)*Math.cos(this.time*2.12));
   const r=this.w*.33;const g=c.createRadialGradient(x,y,8,x,y,r);
   g.addColorStop(0,`rgba(255,139,52,${.20*flicker+this.emberBoost*.05})`);g.addColorStop(1,'rgba(255,90,19,0)');c.fillStyle=g;c.fillRect(x-r,y-r,r*2,r*2);
   for(let i=0;i<57;i++){const p=this.particles[i];const t=(p.y+this.time*(.018+p.s*.025))%1;
    const xx=(.32+p.x*.37)*this.w+Math.sin(this.time+p.p)*8;
    const yy=(.77-t*.36)*this.h;
    c.fillStyle=`rgba(255,${160+Math.round(p.s*55)},78,${(.25+p.a*.46)*(1-t)})`;c.beginPath();c.arc(xx,yy,p.r*1.1,0,TAU);c.fill();}
  }
  _interior(c,dt,id){
   const t=this.time;
   if(/hearth|chalet|cabin|fire|brazier|attic|tea/.test(id))this._hearth(c,dt);
   if(/train|sleeper|orient/.test(id)){
    // Passing window highlights seen from the sleeper cabin. No entire-screen rainfall.
    const W=this.w,H=this.h;
    c.save();c.beginPath();
    c.roundRect?.(W*.17,H*.305,W*.24,H*.31,12);
    c.roundRect?.(W*.58,H*.305,W*.24,H*.31,12);
    c.clip();
    for(let i=0;i<22;i++){
     const p=this.particles[i],x=((p.x+t*(.038+p.s*.027))%1)*W;
     const y=(.38+p.y*.16)*H;
     this._line(c,x,y,x+4+p.s*18,y,`rgba(248,216,154,${p.a*.12})`,.8);
    }
    c.restore();
   }
   if(/attic|storm|cabin|rain|pavilion/.test(id)){
    // Rain and wind only behind/window-adjacent where appropriate.
    for(let i=0;i<52;i++){
     const p=this.particles[i],x=(p.x+.06*t*p.s)%1*this.w,y=(p.y+.23*t*p.s)%1*this.h;
     this._line(c,x,y,x-2,y+10+p.r*4,`rgba(206,221,233,${p.a*.045})`,.75);
    }
   }
   if(/candle/.test(id))for(let k=0;k<3;k++){
     const x=this.w*(.24+.245*k),y=this.h*(.60-.018*(k%2));
     const g=c.createRadialGradient(x,y,3,x,y,54);
     g.addColorStop(0,`rgba(255,202,101,${.10+.045*Math.sin(t*2.2+k)})`);g.addColorStop(1,'rgba(255,148,59,0)');
     c.fillStyle=g;c.fillRect(x-54,y-54,108,108);
   }
   if(/fan|flight|air/.test(id))this._mist(c,dt,.60,.018);
  }
  _noise(c,dt,id){
   if(this.lowMotion)return;
   for(let i=0;i<22;i++){const p=this.particles[i],x=(p.x+Math.sin(this.time*.018+p.p)*.11)*this.w;
    const y=(p.y+Math.cos(this.time*.013+p.p)*.045)*this.h;
    const r=20+p.r*33;const g=c.createRadialGradient(x,y,0,x,y,r);
    g.addColorStop(0,`rgba(209,188,147,${p.a*.035})`);g.addColorStop(1,'rgba(209,188,147,0)');
    c.fillStyle=g;c.fillRect(x-r,y-r,r*2,r*2);
   }
  }
  render(dt){if(!this.env||this.blackout)return;
   const c=this.ctx,id=this.env.id,realm=this.env.realm;
   this._plate(c);
   this._parallax(c);
   if(!this.lowMotion){
    if(realm==='rain_storms')this._rain(c,dt,id);
    else if(realm==='coastal_water')this._water(c,dt,id);
    else if(realm==='forest_wilderness')this._forest(c,dt,id);
    else if(realm==='celestial_space')this._cosmos(c,dt,id);
    else if(realm==='warm_interiors')this._interior(c,dt,id);
    else this._noise(c,dt,id);
   }
   this.pulseFlash=Math.max(0,this.pulseFlash-dt*.85);
   this.emberBoost=Math.max(0,this.emberBoost-dt*1.5);
   if(this.amber){c.fillStyle='rgba(93,46,14,.075)';c.fillRect(0,0,this.w,this.h);}
   if(this.dimmerLevel<1){c.fillStyle=`rgba(0,0,0,${1-this.dimmerLevel})`;c.fillRect(0,0,this.w,this.h);}
  }
 }
 global.SleepVisualEngine=SleepVisualEngine;
})(window);
