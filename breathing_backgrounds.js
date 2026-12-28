// Background preference is independent of the server-persisted breathing ball.
// It is device-local, opt-in and falls back to each ball's original atmosphere.
const BACKGROUND_KEY='aneira_breathing_background_v1';
const BACKGROUND_OPTIONS=Object.freeze({
 original:{name:'Original Atmosphere'},
 night_water:{name:'Night Water Pool',original:true},
 forest_stream:{name:'Forest Stream',file:'breathing_forest_stream.jpg',width:880,height:587},
 sunlit_waterfall:{name:'Sunlit Waterfall',file:'breathing_sunlit_waterfall.jpg',width:1024,height:1024},
 cave_waterfall:{name:'Cave Waterfall',file:'breathing_cave_waterfall.jpg',width:1290,height:860},
 starry_cherry:{name:'Starry Cherry Blossoms',file:'breathing_starry_cherry.jpg',width:1290,height:860},
 firefly_forest:{name:'Firefly Forest',file:'breathing_firefly_forest.jpg',width:1290,height:860},
 firefly_forest_waterfalls:{name:'Firefly Forest Waterfalls',file:'breathing_firefly_forest_waterfalls.jpg',width:1086,height:1448},
 blossom_canal:{name:'Blossom Canal',file:'breathing_blossom_canal.jpg',width:750,height:562},
 solar_sanctuary:{name:'Solar Sanctuary',file:'breathing_solar_sanctuary.jpg',width:1254,height:1254}
});
const validBackdrop=id=>Object.prototype.hasOwnProperty.call(BACKGROUND_OPTIONS,id);
let selectedBackground='original';
try{const saved=localStorage.getItem(BACKGROUND_KEY);if(validBackdrop(saved))selectedBackground=saved;}catch(_){}
const svgNS='http://www.w3.org/2000/svg';
function backdropSvg(tag,attributes={}){
 const el=document.createElementNS(svgNS,tag);
 Object.entries(attributes).forEach(([key,value])=>el.setAttribute(key,String(value)));
 return el;
}
function makeBackgroundScene(id,animated){
 const config=BACKGROUND_OPTIONS[id];
 if(id==='night_water'){
  const svg=stage.querySelector('.bb-visual-lotus .bb-lotus-night-backdrop').cloneNode(true);
  svg.classList.add('bb-photo-background');
  if(!animated)svg.querySelectorAll('g').forEach(g=>g.remove());
  return svg;
 }
 if(id==='original')return null;
 const h=1000*config.height/config.width;
 const svg=backdropSvg('svg',{viewBox:'0 0 1000 '+h,preserveAspectRatio:'xMidYMid slice',class:'bb-photo-background','aria-hidden':'true'});
 svg.append(backdropSvg('image',{href:'/static/'+config.file,x:0,y:0,width:1000,height:h}));
 if(!animated)return svg;
 // All coordinates are tied to the actual photograph's native geometry.
 // Nothing moves, zooms or distorts the background image itself.
 const point=(x,y)=>[x*10,y*h/100];
 function makePath(coords,cls,delay,width=1.2){
  const d=coords.map((p,i)=>(i?'L':'M')+point(...p).join(' ')).join(' ');
  const el=backdropSvg('path',{d,fill:'none','stroke-width':width,'stroke-linecap':'round',class:cls});
  el.style.animationDelay=delay+'s';svg.append(el);
 }
 function twinkle(x,y,r,delay,firefly=false){
  const [cx,cy]=point(x,y),el=backdropSvg('circle',{cx,cy,r,class:firefly?'bb-photo-firefly':'bb-photo-star'});
  el.style.animationDelay=delay+'s';el.style.animationDuration=(firefly?7+Math.abs(delay):4+Math.abs(delay))+'s';
  if(firefly){el.style.setProperty('--drift-x',(Math.sin(delay*2)*7)+'px');el.style.setProperty('--drift-y',(-6+Math.cos(delay)*4)+'px')}
  svg.append(el);
 }
 if(id==='forest_stream'){
  // Existing foreground stream, between the large moss stones.
  [[[26,86],[29,89],[32,91],[35,94]],[[21,98],[27,94],[31,91]],[[36,83],[37,86],[35,91]],[[62,78],[67,81],[75,85],[82,86]],[[67,84],[72,87],[78,88]],[[83,87],[91,92],[98,96]]].forEach((coords,i)=>makePath(coords,'bb-photo-ripple',-i*1.6,1.5));
 }
 if(id==='sunlit_waterfall'){
  // Vertical highlights lie over the existing cascades, not foliage or rocks.
  [[[30,23],[28,38],[26,52]],[[36,19],[34,31],[33,50]],[[47,17],[49,31],[49,50]],[[57,16],[59,32],[63,56]],[[68,17],[72,36],[74,55]],[[77,18],[79,39],[79,55]],[[87,18],[90,35],[93,49]],[[96,20],[97,33],[99,47]]].forEach((coords,i)=>makePath(coords,'bb-photo-fall',-i*.6,1.65));
  [[[41,77],[48,80],[56,81]],[[68,87],[73,88],[77,86]],[[5,85],[13,85],[18,84]]].forEach((coords,i)=>makePath(coords,'bb-photo-ripple',-i*2,1.2));
 }
 if(id==='cave_waterfall'){
  [[[14,44],[14,55],[15,68]],[[17,42],[16,54],[17,69]],[[20,43],[20,56],[20,70]],[[54,32],[56,49],[61,79]],[[59,29],[61,47],[62,78]],[[72,26],[72,46],[75,63]],[[79,24],[81,47],[88,77]],[[81,25],[85,47],[90,78]]].forEach((coords,i)=>makePath(coords,'bb-photo-fall',-i*.7,1.4));
  [[[30,80],[43,81],[58,82]],[[49,83],[64,82],[79,82]],[[12,79],[24,80],[32,80]]].forEach((coords,i)=>makePath(coords,'bb-photo-ripple',-i*2,1.3));
 }
 if(id==='starry_cherry'){
  [[9,12],[17,27],[25,18],[31,8],[36,24],[44,16],[49,6],[53,20],[61,12],[69,7],[76,10],[82,4],[87,6],[5,20]].forEach(([x,y],i)=>twinkle(x,y,1+i%3*.3,-i*.67));
 }
 if(id==='firefly_forest'){
  [[8,58],[18,68],[24,84],[39,75],[44,91],[46,55],[53,69],[61,82],[68,47],[73,71],[86,58],[90,84],[96,70],[7,88],[30,62],[34,92],[56,92],[82,86]].forEach(([x,y],i)=>twinkle(x,y,1.1+i%3*.45,-i*.47,true));
 }
 if(id==='firefly_forest_waterfalls'){
  // Trace only the two original cascades and their reflections; the source
  // photograph stays stationary, with discrete drifting firefly glints.
  [[[14,39],[17,42],[18,49]],[[17,40],[20,43],[20,49]],[[20,41],[22,45],[22,49]],[[23,46],[25,48],[25,50]],[[76,36],[76,41],[75,46]],[[80,35],[79,40],[78,47]],[[83,34],[83,40],[81,46]],[[86,35],[85,40],[84,46]],[[89,35],[88,40],[86,45]],[[72,47],[73,48],[72,50]]].forEach((coords,i)=>makePath(coords,'bb-photo-fall',-i*.7,1.2));
  [[[12,56],[19,56],[26,56]],[[69,55],[77,55],[84,55]],[[25,64],[40,64],[53,64]],[[47,75],[62,75],[75,75]],[[15,86],[29,86],[44,85]],[[56,92],[71,92],[83,91]]].forEach((coords,i)=>makePath(coords,'bb-photo-ripple',-i*1.8,1.0));
  [[8,36],[18,38],[23,45],[28,33],[36,40],[45,23],[38,28],[65,26],[75,30],[87,26],[91,34],[95,40],[85,44],[68,41],[64,39],[42,47],[30,46],[93,63],[12,62],[83,67]].forEach(([x,y],i)=>twinkle(x,y,1.05+i%3*.28,-i*.58,true));
 }
 if(id==='blossom_canal'){
  [[[43,63],[51,63],[58,64]],[[36,68],[48,68],[61,67]],[[38,76],[52,75],[72,77]],[[22,91],[38,90],[59,91]],[[44,96],[56,95],[74,96]],[[48,55],[55,54],[62,55]]].forEach((coords,i)=>makePath(coords,'bb-photo-ripple',-i*1.6,1.35));
 }
 if(id==='solar_sanctuary'){
  // Fixed photograph, with slow radiance at its existing golden corona only.
  const aura=backdropSvg('circle',{cx:492,cy:480,r:270,class:'bb-photo-solar-radiance',fill:'none',stroke:'#fff0ac','stroke-width':5});
  svg.append(aura);
  [[26,29],[48,22],[75,32],[79,55],[62,78],[34,74],[20,49]].forEach(([x,y],i)=>twinkle(x,y,1.6+i%2*.75,-i*1.25));
 }
 return svg;
}
function chooseBackground(id,persist=true){
 if(!validBackdrop(id))id='original';
 selectedBackground=id;
 const backdrop=$('bbChosenBackdrop');backdrop.replaceChildren();
 backdrop.hidden=id==='original';
 stage.dataset.bbBackground=id;
 if(id!=='original'){
  const scene=makeBackgroundScene(id,true);if(scene)backdrop.append(scene);
 }
 if(persist){try{localStorage.setItem(BACKGROUND_KEY,id)}catch(_){}}
 $('bbPillBackground').textContent=BACKGROUND_OPTIONS[id].name;
 $('bbBackgroundLibrary')?.querySelectorAll('[data-backdrop]').forEach(button=>button.setAttribute('aria-pressed',String(button.dataset.backdrop===id)));
}
function drawBackground(){
 const body=initDrawer('Choose Your Background');
 const list=node('div','bb-visual-library bb-picker-gallery bb-background-library');list.id='bbBackgroundLibrary';list.setAttribute('role','group');list.setAttribute('aria-label','Independent backgrounds');
 body.append(node('p','bb-picker-hint','Scroll to browse all '+Object.keys(BACKGROUND_OPTIONS).length+' backgrounds.'),list);
 const illustrated=node('div','bb-picker-column'),other=node('div','bb-picker-column');list.append(illustrated,other);
 for(const [id,config] of Object.entries(BACKGROUND_OPTIONS)){
  const btn=node('button','bb-library-card bb-background-card');btn.type='button';btn.dataset.backdrop=id;
  const preview=node('div','bb-preview bb-background-preview');preview.setAttribute('aria-hidden','true');
  if(id==='original')preview.classList.add('bb-original-background-preview');
  else preview.append(makeBackgroundScene(id,false));
  btn.append(preview,node('span','bb-library-name',config.name));
  btn.addEventListener('click',()=>{chooseBackground(id);closeDrawer();});(id==='original'?other:illustrated).append(btn);
 }
 chooseBackground(selectedBackground,false);
}

