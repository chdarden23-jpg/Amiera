// Non-destructive 709 × 1266 master layout: original images remain unchanged.
// The entire original image is painted in uniform-scale sections. Only added
// quiet separator material occupies the additional vertical space.
const canvasWidth=709,canvasHeight=1266;
const seams={
 hub:[[410,.13],[620,.30],[1240,.30],[1368,.27]],
 emotion:[[916,1]],
 hypnosis:[[904,.55],[1216,.45]],
 shuffle:[[794,.20],[878,.17],[1016,.15],[1083,.16],[1188,.15],[1282,.17]]
};
export async function masterPresentation(){
 const stage=document.getElementById('stage'),art=stage.querySelector('.art');
 if(!art.complete||!art.naturalWidth)await art.decode();
 const width=art.naturalWidth,height=art.naturalHeight,scale=canvasWidth/width;
 const extra=canvasHeight-height*scale, cuts=(seams[document.body.dataset.page]||[]).map(([y,f])=>({y,gap:extra*f}));
 const yAt=(y)=>y*scale+cuts.filter(c=>c.y<=y).reduce((n,c)=>n+c.gap,0);
 const canvas=document.createElement('canvas');canvas.className='art-layout';canvas.setAttribute('aria-hidden','true');
 canvas.width=canvasWidth*2;canvas.height=canvasHeight*2;
 const ctx=canvas.getContext('2d');ctx.scale(2,2);ctx.imageSmoothingQuality='high';
 const source=document.createElement('canvas');source.width=width;source.height=height;
 const ref=source.getContext('2d',{willReadFrequently:true});ref.drawImage(art,0,0);
 function separator(cut,dest){
  // Added area only: keep the exact side-rail row and softly continue the quiet
  // interior surface between the adjacent original rows. No original source
  // pixels are retouched; the original slices are drawn separately.
  const row=ref.getImageData(0,cut.y-1,width,1).data;
  const next=ref.getImageData(0,cut.y,width,1).data;
  const cream=document.body.dataset.page==='shuffle'&&cut.y>794;
  const quiet=cream?ref.getImageData(0,1016,width,1).data:row;
  const step=Math.max(1,Math.round(cut.gap/scale)),extension=document.createElement('canvas');
  extension.width=width;extension.height=step;
  const ex=extension.getContext('2d'),pixels=ex.createImageData(width,step),target=new Float32Array(width*3);
  const radius=cream?85:45;
  for(let x=0;x<width;x++){
   const l=Math.max(35,x-radius),r=Math.min(width-36,x+radius);
   for(let c=0;c<3;c++){
    let sum=0;for(let j=l;j<=r;j++)sum+=quiet[j*4+c];
    target[x*3+c]=r>=l?sum/(r-l+1):row[x*4+c];
   }
  }
  for(let y=0;y<step;y++){
   const t=(y+.5)/step,fade=Math.min(1,Math.sin(Math.PI*t)*1.45);
   for(let x=0;x<width;x++){
    const edge=Math.min(1,Math.max(0,(Math.min(x,width-1-x)-32)/32)),i=(y*width+x)*4,f=fade*edge;
    for(let c=0;c<3;c++){
     const adjacent=row[x*4+c]*(1-t)+next[x*4+c]*t;
     pixels.data[i+c]=adjacent*(1-f)+target[x*3+c]*f;
    }pixels.data[i+3]=255;
   }
  }
  ex.putImageData(pixels,0,0);
  ctx.drawImage(extension,0,dest,canvasWidth,cut.gap+.02);
 }
 let start=0,destination=0;
 for(const cut of [...cuts,{y:height,gap:0}]){
  const length=cut.y-start;
  if(length>0)ctx.drawImage(art,0,start,width,length,0,destination,canvasWidth,length*scale);
  destination+=length*scale;
  if(cut.gap>0){
   separator(cut,destination);destination+=cut.gap;
  }
  start=cut.y;
 }
 stage.insertBefore(canvas,art);art.classList.add('source-art');
 for(const element of stage.querySelectorAll('.placed')){
  const y=Number(element.style.getPropertyValue('--y')),h=Number(element.style.getPropertyValue('--h'));
  if(!Number.isFinite(y)||!Number.isFinite(h))continue;
  element.style.setProperty('--layout-top',(yAt(y)/canvasHeight*100)+'%');
  element.style.setProperty('--layout-height',((yAt(y+h)-yAt(y))/canvasHeight*100)+'%');
 }
 stage.classList.add('master-ready');
}
