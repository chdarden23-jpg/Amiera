// Separate atmosphere from the stationary owner artwork. The existing session clock
// supplies exactly the same cosine-eased signal used by audio and phase controls.
const lightCanvas=$('bbGlitterCanvas'), lightContext=lightCanvas.getContext('2d');
// Actual visible circular perimeter of each exact transparent master, relative
// to the fixed image rectangle. Artwork itself is never scaled during a breath.
const artworkRims={
 golden_lotus:{x:.5,y:.5,r:.492,inner:.28},
 rose_quartz_heart:{x:.487,y:.481,r:.468},
 winged_heart:{x:.495,y:.494,r:.404},
 aneira_herself:{x:.5,y:.486,r:.49}
};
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
 const maxAura=radius*1.5;
 stage.style.setProperty('--bb-aura-clearance',(box.height/2-cy+maxAura+14)+'px');
 lightLayout={visual,cx,cy,radius,dpr,w:box.width,h:box.height,maxAura,inner:rim?.inner*art.width};
 paintBreathingLight(s.expand);
}
function paintArtworkAura(c,l,b){
 const {cx,cy,radius,maxAura,visual,inner}=l;
 const lotus=visual==='golden_lotus';
 // The winged, kintsugi, and figure fields originate at the stationary rim.
 // Lotus begins at its existing INNER gold illumination, then passes its
 // outer layer. All paths use the existing cosine-eased phase signal.
 const start=lotus?inner:radius*.985;
 const rest=lotus?inner+(radius-inner)*.20:radius*1.07;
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
 const peak=.32+.20*b;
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
 const b=Math.max(0,Math.min(1,signal));
 c.setTransform(l.dpr,0,0,l.dpr,0,0);c.clearRect(0,0,l.w,l.h);
 if(root.dataset.bbView==='library')return;
 paintArtworkAura(c,l,b);
}
const lightObserver=new ResizeObserver(resizeLight);
lightObserver.observe(stage);
stage.querySelectorAll('.bb-locked-master').forEach(img=>{if(!img.complete)img.addEventListener('load',resizeLight,{once:true});});
