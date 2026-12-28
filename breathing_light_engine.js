// Separate atmosphere from the stationary owner artwork. The existing session clock
// supplies exactly the same cosine-eased signal used by audio and phase controls.
const lightCanvas=$('bbGlitterCanvas'), lightContext=lightCanvas.getContext('2d');
const lightParticles=Array.from({length:100},(_,i)=>{
 const noise=n=>((Math.sin(n*127.1+311.7)*43758.5453123)%1+1)%1;
 return {angle:2*Math.PI*(i+noise(i+1)*.82)/100, radius:67+noise(i+101)*30,
  size:.55+noise(i+201)*1.35, brightness:.62+noise(i+301)*.38,
  travel:12+noise(i+401)*13,color:i%3===0?'#D4AA70':'#FFF0CF'};
});
const lightRims={golden_lotus:.493,rose_quartz_heart:.466,winged_heart:.402,aneira_herself:.49};
const lightReduced=window.matchMedia('(prefers-reduced-motion: reduce)');
let lightLayout=null;
function resizeLight(){
 const canvas=lightCanvas, box=stage.getBoundingClientRect();
 if(!box.width||!box.height)return;
 const visual=stage.dataset.visual,scene=stage.querySelector('.bb-visual.is-active');
 const center=scene?.querySelector('.bb-light-sphere,.bb-locked-master');
 if(!center)return;
 const art=center.getBoundingClientRect(),dpr=Math.min(2,window.devicePixelRatio||1);
 if(!art.width||!art.height)return;
 if(canvas.width!==Math.round(box.width*dpr)||canvas.height!==Math.round(box.height*dpr)){
  canvas.width=Math.round(box.width*dpr);canvas.height=Math.round(box.height*dpr);
 }
 const reference=visual==='purple_gold_shimmer',radius=reference?art.width/2:art.width*lightRims[visual];
 const cx=art.left-box.left+art.width/2,cy=art.top-box.top+art.height/2;
 // In the 320×260 reference the central radius is 64. For locked artwork,
 // preserve its size and adapt only the independent atmosphere to the space.
 const scale=radius/64,room=Math.min(cx,box.width-cx,cy,box.height-cy)-3;
 lightLayout={visual,reference,cx,cy,radius,scale,dpr,room,w:box.width,h:box.height};
 paintBreathingLight(s.expand);
}
function paintBreathingLight(signal){
 const l=lightLayout,c=lightContext;if(!l||!c)return;
 const b=lightReduced.matches?0:Math.max(0,Math.min(1,signal));
 c.setTransform(l.dpr,0,0,l.dpr,0,0);c.clearRect(0,0,l.w,l.h);
 const {cx,cy,radius,scale,reference,room,visual}=l;
 if(root.dataset.bbView==='library')return;
 // Map radial distances without ever moving the artwork. The reference uses
 // exact radius 88→124; locked art has a viewport-bounded outward envelope.
 const radial=r=>reference?r*scale:radius+(r-64)*Math.min(scale,Math.max(0,(room-radius)/66));
 const aura=radial(88+36*b);
 if(aura<=radius)return;
 const purple=visual==='purple_gold_shimmer'||visual==='aneira_herself';
 const white=visual==='winged_heart';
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
 // Derive a separate transparent illumination mask from the exact original
 // heart's gold-colored pixels. The original JPEG remains untouched.
 if(visual==='rose_quartz_heart'){
  const img=stage.querySelector('.bb-visual.is-active .bb-locked-master');
  const art=img.getBoundingClientRect(),mask=kintsugiLightMask(img);
  if(mask){
   c.globalAlpha=.04+.86*b;
   c.drawImage(mask,art.left-stage.getBoundingClientRect().left,art.top-stage.getBoundingClientRect().top,art.width,art.height);
   c.globalAlpha=1;
  }
 }
}
let veinMask=null;
function kintsugiLightMask(img){
 if(veinMask)return veinMask;
 if(!img.complete||!img.naturalWidth)return null;
 const mask=document.createElement('canvas');mask.width=mask.height=600;
 const ctx=mask.getContext('2d',{willReadFrequently:true});ctx.drawImage(img,0,0,600,600);
 const data=ctx.getImageData(0,0,600,600),px=data.data;
 ctx.clearRect(0,0,600,600);
 // Limit the overlay to the heart silhouette, not the outer frame or flowers.
 const inside=(x,y)=>ctx.isPointInPath(heart,x,y);
 const heart=new Path2D('M300 177 C220 80 93 103 92 230 C92 325 190 390 300 459 C410 390 508 325 508 230 C507 103 380 80 300 177 Z');
 for(let y=0;y<600;y++)for(let x=0;x<600;x++){
  const i=4*(y*600+x),r=px[i],g=px[i+1],b=px[i+2],gold= g-b>22&&r>=g&&g/r>.55&&g/r<.96&&r>110;
  if(gold&&inside(x,y)){px[i]=255;px[i+1]=232;px[i+2]=180;px[i+3]=Math.min(255,90+2*(g-b));}
  else px[i+3]=0;
 }
 ctx.putImageData(data,0,0);veinMask=mask;return mask;
}
const lightObserver=new ResizeObserver(resizeLight);
lightObserver.observe(stage);
stage.querySelectorAll('.bb-locked-master').forEach(img=>{if(!img.complete)img.addEventListener('load',resizeLight,{once:true});});
