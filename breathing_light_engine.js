// Separate atmosphere from the stationary owner artwork. The existing session clock
// supplies exactly the same cosine-eased signal used by audio and phase controls.
const lightCanvas=$('bbGlitterCanvas'), lightContext=lightCanvas.getContext('2d');
const lightParticles=Array.from({length:100},(_,i)=>{
 const noise=n=>((Math.sin(n*127.1+311.7)*43758.5453123)%1+1)%1;
 return {angle:2*Math.PI*(i+noise(i+1)*.82)/100, radius:67+noise(i+101)*30,
  size:.55+noise(i+201)*1.35, brightness:.62+noise(i+301)*.38,
  travel:12+noise(i+401)*13,color:i%3===0?'#D4AA70':'#FFF0CF'};
});
// Actual visible circular perimeter of each exact transparent master, relative
// to the fixed image rectangle. Artwork itself is never scaled during a breath.
const artworkRims={
 golden_lotus:{x:.5,y:.5,r:.492,inner:.28},
 rose_quartz_heart:{x:.487,y:.481,r:.468},
 winged_heart:{x:.495,y:.494,r:.404},
 aneira_herself:{x:.5,y:.486,r:.49}
};
const lightReduced=window.matchMedia('(prefers-reduced-motion: reduce)');
let lightLayout=null;
function resizeLight(){
 const canvas=lightCanvas,box=stage.getBoundingClientRect();
 if(!box.width||!box.height)return;
 const visual=stage.dataset.visual,scene=stage.querySelector('.bb-visual.is-active');
 const center=scene?.querySelector('.bb-light-sphere,.bb-locked-master');
 if(!center)return;
 const art=center.getBoundingClientRect(),dpr=Math.min(2,window.devicePixelRatio||1);
 if(!art.width||!art.height)return;
 if(canvas.width!==Math.round(box.width*dpr)||canvas.height!==Math.round(box.height*dpr)){
  canvas.width=Math.round(box.width*dpr);canvas.height=Math.round(box.height*dpr);
 }
 const reference=visual==='purple_gold_shimmer',rim=artworkRims[visual];
 if(!reference&&!rim)return;
 const radius=reference?art.width/2:art.width*rim.r;
 const cx=art.left-box.left+art.width*(reference?.5:rim.x);
 const cy=art.top-box.top+art.height*(reference?.5:rim.y);
 const scale=radius/64,room=Math.min(cx,box.width-cx,cy,box.height-cy)-3;
 // Reserve space for the entire maximum aura AND the countdown. The label
 // sits above that maximum envelope for every phase, so no jumping/overlap.
 const labelHeight=Math.max(38,$('bbPhasePill').offsetHeight||0);
 const free=Math.min(cx,box.width-cx,cy-labelHeight-18,box.height-cy)-4;
 const maxAura=reference?radius:Math.max(radius+1,Math.min(free,radius+Math.max(26,radius*.50)));
 if(!reference)stage.style.setProperty('--bb-aura-clearance',(box.height/2-cy+maxAura+14)+'px');
 else stage.style.removeProperty('--bb-aura-clearance');
 lightLayout={visual,reference,cx,cy,radius,scale,dpr,room,w:box.width,h:box.height,maxAura,inner:rim?.inner*art.width};
 paintBreathingLight(s.expand);
}
function paintArtworkAura(c,l,b){
 const {cx,cy,radius,maxAura,visual,inner}=l;
 const lotus=visual==='golden_lotus';
 // The winged, kintsugi, and figure fields originate at the stationary rim.
 // Lotus begins at its existing INNER gold illumination, then passes its
 // outer layer. All paths use the existing cosine-eased phase signal.
 const start=lotus?inner:radius*.985;
 const rest=lotus?inner+(radius-inner)*.20:Math.min(maxAura,radius+Math.max(6,radius*.07));
 const end=rest+(maxAura-rest)*b;
 if(end<=start)return;
 const g=c.createRadialGradient(cx,cy,start,cx,cy,end);
 const white=visual==='winged_heart',gold=visual==='rose_quartz_heart';
 const tint=(rgb,a)=>'rgba('+rgb+','+a+')';
 const rimColor=white?'255,252,247':gold?'255,210,135':lotus?'173,94,232':'255,208,130';
 const outerColor=white?'255,252,247':gold?'255,187,83':lotus?'155,72,221':'175,99,235';
 // A continuous soft FILLED glow, no strokes, dots, flares, or additive
 // blending. Interior alpha is zero for the three rim-originating effects.
 // Lotus gets a gentle purple interior layer, never a white flash.
 const peak=lotus?.15+.14*b:.19+.25*b;
 g.addColorStop(0,tint(rimColor,0));
 g.addColorStop(.15,tint(rimColor,peak*.72));
 g.addColorStop(.32,tint(rimColor,peak));
 g.addColorStop(.58,tint(outerColor,peak*.74));
 g.addColorStop(.82,tint(outerColor,peak*.25));
 g.addColorStop(1,tint(outerColor,0));
 c.fillStyle=g;
 c.fillRect(cx-end,cy-end,end*2,end*2);
}
function paintBreathingLight(signal){
 const l=lightLayout,c=lightContext;if(!l||!c)return;
 const b=lightReduced.matches?0:Math.max(0,Math.min(1,signal));
 c.setTransform(l.dpr,0,0,l.dpr,0,0);c.clearRect(0,0,l.w,l.h);
 if(root.dataset.bbView==='library')return;
 if(!l.reference){paintArtworkAura(c,l,b);return;}
 // Prior separately approved fifth Purple & Gold Shimmer visual only.
 const {cx,cy,radius,scale,reference,room,visual}=l;
 // Map radial distances without ever moving the artwork. The reference uses
 // exact radius 88→124; locked art has a viewport-bounded outward envelope.
 const radial=r=>r*scale;
 const aura=radial(88+36*b);
 if(aura<=radius)return;
 const purple=true;
 const white=false;
 const warm=white?'255,248,229':'255,218,153';
 // Atmosphere is light, never a solid or hollow expanding disk. Keep the
 // sharply defined gold perimeter and individual luminous particles distinct.
 const g=c.createRadialGradient(cx,cy,radius,cx,cy,aura);
 g.addColorStop(0,'rgba('+warm+',0)');
 g.addColorStop(.22,'rgba('+warm+','+(.06+.09*b)+')');
 g.addColorStop(.5,'rgba('+warm+','+(.045+.065*b)+')');
 g.addColorStop(.78,'rgba('+warm+','+(.018+.025*b)+')');
 g.addColorStop(1,'rgba('+warm+',0)');
 c.fillStyle=g;c.fillRect(cx-aura,cy-aura,aura*2,aura*2);
 if(purple){
  const haze=c.createRadialGradient(cx,cy,radius,cx,cy,aura);
  haze.addColorStop(0,'rgba(150,101,189,0)');
  haze.addColorStop(.25,'rgba(150,101,189,'+(.06+.11*b)+')');
  haze.addColorStop(.70,'rgba(150,101,189,'+(.018+.04*b)+')');
  haze.addColorStop(1,'rgba(150,101,189,0)');
  c.fillStyle=haze;c.fillRect(cx-aura,cy-aura,aura*2,aura*2);
 }
 // One hundred discrete luminous points, each with unique fixed direction,
 // smooth opacity and up to 25 coordinate units of radial movement.
 for(const p of lightParticles){
  const r=radial(p.radius+p.travel*b),x=cx+Math.cos(p.angle)*r,y=cy+Math.sin(p.angle)*r;
  c.globalAlpha=(.45+.55*b)*p.brightness;
  c.fillStyle=p.color;c.shadowColor=p.color;c.shadowBlur=(4+8*b)*Math.min(scale,2)*l.dpr;
  c.beginPath();c.arc(x,y,p.size*Math.min(scale,2),0,Math.PI*2);c.fill();
 }
 c.globalAlpha=1;c.shadowBlur=0;
 }
const lightObserver=new ResizeObserver(resizeLight);
lightObserver.observe(stage);
stage.querySelectorAll('.bb-locked-master').forEach(img=>{if(!img.complete)img.addEventListener('load',resizeLight,{once:true});});
