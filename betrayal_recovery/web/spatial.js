'use strict';
// ACN/SN3D W,Y,Z,X. Six cardinal virtual speakers, basic first-order
// mode-matching decoder: w/6 + dot(direction, XYZ)/2.
// Browser HRTF convolution is generic, not individualized.
window.AneiraSpatial=(()=>{
 const Offline=window.OfflineAudioContext||window.webkitOfflineAudioContext;
 const directions=[[1,0,0],[-1,0,0],[0,1,0],[0,-1,0],[0,0,1],[0,0,-1]];
 function readPCM(bytes){
  const d=new DataView(bytes),tag=i=>String.fromCharCode(...new Uint8Array(bytes,i,4));
  if(d.byteLength<44||tag(0)!=='RIFF'||tag(8)!=='WAVE')throw Error('Invalid spatial reference.');
  let fmt=null,start=-1,size=0;
  for(let i=12;i+8<=d.byteLength;){
   const n=d.getUint32(i+4,true),p=i+8;
   if(p+n>d.byteLength)throw Error('Truncated spatial reference.');
   if(tag(i)==='fmt '&&n>=16)fmt={format:d.getUint16(p,true),channels:d.getUint16(p+2,true),rate:d.getUint32(p+4,true),bits:d.getUint16(p+14,true)};
   if(tag(i)==='data'){start=p;size=n;}
   i=p+n+(n%2);
  }
  if(!fmt||fmt.format!==1||fmt.channels!==4||fmt.rate!==48000||fmt.bits!==16||start<0||size!==960000*8)throw Error('Unexpected spatial reference format.');
  const channels=Array.from({length:4},()=>new Float32Array(size/8));
  for(let i=0;i<size/8;i++)for(let ch=0;ch<4;ch++)channels[ch][i]=d.getInt16(start+8*i+2*ch,true)/32768;
  return channels;
 }
 async function decode(bytes,target=.065){
  if(!Offline)throw Error('Spatial rendering is not supported on this browser.');
  const [w,y,z,x]=readPCM(bytes),n=w.length,offline=new Offline(2,n,48000);
  for(const [dx,dy,dz] of directions){
   const mono=offline.createBuffer(1,n,48000),v=mono.getChannelData(0);
   for(let i=0;i<n;i++)v[i]=w[i]/6+(dx*x[i]+dy*y[i]+dz*z[i])/2;
   const src=offline.createBufferSource(),p=offline.createPanner();src.buffer=mono;
   p.panningModel='HRTF';p.distanceModel='inverse';p.refDistance=1;p.rolloffFactor=0;
   // FOA X=front, Y=left, Z=up; WebAudio front is -Z.
   if(p.positionX){p.positionX.value=-dy;p.positionY.value=dz;p.positionZ.value=-dx;}else p.setPosition(-dy,dz,-dx);
   src.connect(p).connect(offline.destination);src.start(0);
  }
  const result=await offline.startRendering();
  if(result.numberOfChannels!==2)throw Error('Spatial stereo rendering failed.');
  let peak=0,energy=0;
  for(let ch=0;ch<2;ch++){const v=result.getChannelData(ch);for(let i=0;i<v.length;i++){
    // Short endpoint taper only for the new convolution output, not the original file.
    const taper=Math.min(1,i/480,(v.length-1-i)/480);v[i]*=taper;
    if(!Number.isFinite(v[i]))throw Error('Invalid spatial output.');
    peak=Math.max(peak,Math.abs(v[i]));energy+=v[i]*v[i];
  }}
  const rms=Math.sqrt(energy/(2*result.length));
  if(!rms||!peak)throw Error('Spatial rendering produced no signal.');
  const gain=Math.min(target/rms,.32/peak);
  for(let ch=0;ch<2;ch++){const v=result.getChannelData(ch);for(let i=0;i<v.length;i++)v[i]*=gain;}
  return {buffer:result,peak:peak*gain,rms:rms*gain};
 }
 return Object.freeze({supported:()=>!!Offline,decode});
})();
