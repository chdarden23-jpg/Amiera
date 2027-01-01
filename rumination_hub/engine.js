export const words='Lantern Spoon Chair Pencil Window Basket Pillow Clock Bottle Mirror Key Blanket Plate Cup Notebook Scissors Candle Comb Towel Shoe Door Table Lamp Brush Wallet Umbrella Ruler Button Bowl Kettle Book Fork Soap Mug Hat Backpack Envelope Vase Cushion Broom'.split(' ');
export class Engine {
 constructor(now=()=>performance.now(),random=Math.random){this.now=now;this.random=random;this.duration=120;this.reset()}
 reset(){this.state='idle';this.elapsed=0;this.anchor=0;this.slot=-1;this.word='';this.bag=[]}
 choose(){if(!this.bag.length){this.bag=[...words];for(let i=this.bag.length-1;i>0;i--){let j=Math.floor(this.random()*(i+1));[this.bag[i],this.bag[j]]=[this.bag[j],this.bag[i]]}if(this.bag.at(-1)===this.word)[this.bag[0],this.bag[this.bag.length-1]]=[this.bag.at(-1),this.bag[0]]}this.word=this.bag.pop();return this.word}
 play(){if(this.state==='running')return;if(this.state==='complete')this.reset();this.anchor=this.now()-this.elapsed;this.state='running';this.tick()}
 tick(){if(this.state!=='running')return;this.elapsed=Math.min(this.duration*1000,this.now()-this.anchor);if(this.elapsed>=this.duration*1000){this.state='complete';return}let slot=Math.floor(this.elapsed/5000);if(slot!==this.slot){this.slot=slot;this.choose()}}
 pause(){this.tick();if(this.state==='running')this.state='paused'}
 skip(){if(['running','paused'].includes(this.state))this.choose()}
}
export const fmt=s=>`${String(Math.floor(s/60)).padStart(2,'0')}:${String(Math.floor(s%60)).padStart(2,'0')}`;
