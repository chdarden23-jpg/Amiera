"use strict";
(() => {
 const uid=document.body.dataset.member, api="/api/stillness-key";
 const $=(s,r=document)=>r.querySelector(s);
 const cards=[...document.querySelectorAll("[data-module]")];
 let cfg=null, active=null;
 const pending=new Map();
 const tell=(card,msg)=>{$(".status",card).textContent=msg;};
 const number=(form,name)=>{const v=form.elements[name].value;return v===""?null:Number(v);};
 async function request(path,options={}){
   const r=await fetch(api+path,{credentials:"same-origin",...options});
   if(!r.ok){if(r.status===401){location.assign("/login");throw Error("Sign in required");}
     const e=await r.json().catch(()=>({}));throw Error(typeof e.detail==="string"?e.detail:"Request failed. Try again.");}
   return r.json();
 }
 async function history(){
   try{
     const h=await request("/history/"+encodeURIComponent(uid));
     $("#total").textContent=h.total_sessions;
     $("#reduction").textContent=h.mean_arousal_reduction;
     $("#latency").textContent=h.mean_recovery_latency_seconds===null?"—":h.mean_recovery_latency_seconds+" s";
     const list=$("#history");list.replaceChildren();
     for(const rec of h.sessions){
       const li=document.createElement("li"),name=document.createElement("strong"),sub=document.createElement("small");
       name.textContent=rec.architecture+" · "+new Date(rec.timestamp_utc).toLocaleString();
       sub.textContent=rec.duration_seconds+" s · arousal "+rec.pre_arousal_0_10+" → "+rec.post_arousal_0_10+(rec.recovery_latency_seconds===null?"":" · recovery "+rec.recovery_latency_seconds+" s");
       li.append(name,sub);
       const m=rec.metadata||{}, details=document.createElement("div");
       if(rec.architecture==="ANEIRA-IL")details.textContent="Conscious stance: "+m.conscious_stance_score+" · Autonomic response: "+m.autonomic_reactivity_0_10+" · Gap: "+m.autonomic_vs_conscious_gap+" · "+m.trigger_context+(m.notes?" · "+m.notes:"");
       if(m.entry_type==="morning")details.textContent="Awakenings: "+m.overnight_awakenings+" · Resting BPM: "+(m.morning_resting_bpm??"—")+" · Restoration: "+m.restoration_rating_0_10;
       if(rec.architecture==="ANEIRA-TV")details.textContent=m.audio_only_mode?"Audio-Only":"Audio and visual";
       if(details.textContent)li.append(details);
       list.append(li);
     }
     $("#history-status").textContent=h.total_sessions?"":"No sessions recorded yet.";
   }catch(e){$("#history-status").textContent=e.message;}
 }
 async function save(card,form,payload){
   const button=$("button",form);button.disabled=true;
   try{
     const rec=await request("/session",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({user_id:uid,...payload})});
     tell(card,"Saved."+(rec.architecture==="ANEIRA-IL"?" Autonomic vs. conscious gap: "+rec.metadata.autonomic_vs_conscious_gap:""));
     form.reset();await history();return true;
   }catch(e){tell(card,e.message);return false;}
   finally{button.disabled=false;}
 }
 function audioGraph(ctx,plan,type){
   const start=ctx.currentTime, rf=cfg.default_rf_plan.audio_chain, end=start+plan.seconds;
   const filter=ctx.createBiquadFilter();filter.type="lowpass";filter.frequency.value=rf.biquad_lowpass_hz;filter.Q.value=.707;
   const pulse=ctx.createGain(), master=ctx.createGain();filter.connect(pulse);pulse.connect(master);master.connect(ctx.destination);
   master.gain.setValueAtTime(0,start);master.gain.linearRampToValueAtTime(.13,start+rf.fade_in_sec);
   master.gain.setValueAtTime(.13,Math.max(start+rf.fade_in_sec,end-rf.fade_out_sec));master.gain.linearRampToValueAtTime(0,end);
   const len=ctx.sampleRate*8, buf=ctx.createBuffer(1,len,ctx.sampleRate), data=buf.getChannelData(0);
   let last=0;
   for(let i=0;i<len;i++){last=(last+.02*(Math.random()*2-1))/1.02;data[i]=last*3.5;}
   const seam=Math.min(512,len/8);for(let i=0;i<seam;i++){const f=i/seam;data[len-seam+i]*=1-f;data[i]*=f;}
   const noise=ctx.createBufferSource();noise.buffer=buf;noise.loop=true;const ng=ctx.createGain();ng.gain.value=.45;noise.connect(ng);ng.connect(filter);noise.start(start);noise.stop(end);
   for(const [hz,amp] of [[rf.sine_anchor_hz,.20],[rf.harmonic_fifth_hz,.075]]){
     const o=ctx.createOscillator(),g=ctx.createGain();o.type="sine";o.frequency.value=hz;g.gain.value=amp;o.connect(g);g.connect(filter);o.start(start);o.stop(end);
   }
   if(type==="ANEIRA-SW"){
     pulse.gain.setValueAtTime(1,start);
     for(const step of cfg.default_sw_plan.taper_steps){const t=start+step.at_minute*60;filter.frequency.linearRampToValueAtTime(step.lowpass_hz,t);pulse.gain.linearRampToValueAtTime(step.gain_level,t);}
   }else{
     pulse.gain.setValueAtTime(.5,start);
     for(let t=0;t<plan.seconds;t+=plan.cycle){
       pulse.gain.linearRampToValueAtTime(1,Math.min(end,start+t+plan.inhale));
       if(plan.hold)pulse.gain.setValueAtTime(1,Math.min(end,start+t+plan.inhale+plan.hold));
       pulse.gain.linearRampToValueAtTime(.5,Math.min(end,start+t+plan.cycle));
     }
   }
   return {master,start};
 }
 function planFor(type){
   if(type==="ANEIRA-RF"){const p=cfg.default_rf_plan;return {seconds:p.duration_minutes*60,cycle:p.cycle_seconds,inhale:p.inhale_sec,hold:0,exhale:p.exhale_sec};}
   if(type==="ANEIRA-TV"){const p=cfg.default_tv_plan;return {seconds:p.total_duration_sec,cycle:p.cycle_duration_sec,inhale:p.phases.inhale_sec,hold:p.phases.hold_sec,exhale:p.phases.exhale_sec};}
   return {seconds:cfg.default_sw_plan.wind_down_minutes*60};
 }
 function buttons(){
   for(const card of cards.filter(c=>$(".start",c))){$(".start",card).disabled=!cfg||!!active||pending.has(card);$(".stop",card).disabled=active?.card!==card;}
 }
 function tick(){
   const s=active;if(!s)return;
   const elapsed=Math.max(0,s.ctx.currentTime-s.start),left=Math.max(0,Math.ceil(s.plan.seconds-elapsed)),p=s.plan;
   $(".clock",s.card).textContent=Math.floor(left/60)+":"+String(left%60).padStart(2,"0");
   if(left<=0){finish();return;}
   const phase=$(".phase",s.card),orb=$(".orb",s.card);
   if(p.cycle){
     const x=elapsed%p.cycle;let f,word;
     if(x<p.inhale){f=x/p.inhale;word="Inhale";}
     else if(x<p.inhale+p.hold){f=1;word="Hold";}
     else{f=1-(x-p.inhale-p.hold)/p.exhale;word="Exhale";}
     const only=s.type==="ANEIRA-TV"&&$("#audio-only").checked;
     if(orb){orb.hidden=only;orb.style.transform="scale("+(.72+.28*(.5-.5*Math.cos(Math.PI*Math.max(0,Math.min(1,f)))))+")";}
     phase.textContent=only?"Audio-Only":word;
   }else{const stage=cfg.default_sw_plan.taper_steps.findIndex(x=>x.at_minute*60>elapsed);phase.textContent="Wind-down · stage "+(stage<0?5:stage+1)+" of 5";}
 }
 function finish(){
   const s=active;if(!s)return;active=null;clearInterval(s.timer);
   const elapsed=Math.max(1,Math.min(Math.ceil(s.plan.seconds),Math.round(s.ctx.currentTime-s.start)));
   const t=s.ctx.currentTime;s.master.gain.cancelScheduledValues(t);s.master.gain.setTargetAtTime(0,t,.12);
   setTimeout(()=>s.ctx.close().catch(()=>{}),700);
   pending.set(s.card,{architecture:s.type,duration_seconds:elapsed,pre_arousal_0_10:s.pre,metadata:s.type==="ANEIRA-TV"?{audio_only_mode:$("#audio-only").checked,plan:cfg.default_tv_plan}:s.type==="ANEIRA-SW"?{entry_type:"wind_down",plan:cfg.default_sw_plan}:{plan:cfg.default_rf_plan}});
   $(".player",s.card).hidden=true;$(".outcome",s.card).hidden=false;$(".pre",s.card).disabled=false;
   if(s.type==="ANEIRA-TV")$("#audio-only").disabled=false;
   buttons();
 }
 async function start(card){
   if(active||pending.has(card))return;
   const pre=$(".pre",card);if(!pre.reportValidity())return;
   const AC=window.AudioContext||window.webkitAudioContext;
   if(!AC){tell(card,"Audio playback is unavailable in this browser.");return;}
   let ctx;$(".start",card).disabled=true;
   try{
     ctx=new AC();await ctx.resume();
     if(active){await ctx.close();buttons();return;}
     const type=card.dataset.module,p=planFor(type),graph=audioGraph(ctx,p,type);
     active={card,type,plan:p,ctx,pre:Number(pre.value),...graph};
     pre.disabled=true;if(type==="ANEIRA-TV")$("#audio-only").disabled=true;
     $(".player",card).hidden=false;$(".outcome",card).hidden=true;tell(card,"");
     active.timer=setInterval(tick,100);buttons();tick();
   }catch(e){if(ctx)ctx.close().catch(()=>{});tell(card,e.message||"Audio could not start.");buttons();}
 }
 for(const card of cards.filter(c=>$(".start",c))){
   $(".start",card).addEventListener("click",()=>start(card));$(".stop",card).addEventListener("click",finish);
   const form=$(".outcome",card);
   form.addEventListener("submit",async e=>{
     e.preventDefault();const p=pending.get(card);if(!p)return;
     if(await save(card,form,{...p,post_arousal_0_10:number(form,"post"),recovery_latency_seconds:number(form,"latency")})){
       pending.delete(card);form.hidden=true;$(".pre",card).value="";buttons();
     }
   });
 }
 const il=$("#il-form"),morning=$("#morning-form");let ilStart=Date.now(),morningStart=Date.now();
 il.addEventListener("submit",async e=>{e.preventDefault();const latency=number(il,"latency"),reactivity=number(il,"reactivity");
   if(await save($("#il"),il,{architecture:"ANEIRA-IL",duration_seconds:Math.max(1,Math.round((Date.now()-ilStart)/1000)),pre_arousal_0_10:reactivity,post_arousal_0_10:number(il,"post"),recovery_latency_seconds:latency,metadata:{trigger_context:il.elements.context.value,conscious_stance_score:number(il,"stance"),autonomic_reactivity_0_10:reactivity,somatic_anchor:il.elements.anchor.value,notes:il.elements.notes.value}}))ilStart=Date.now();
 });
 morning.addEventListener("submit",async e=>{e.preventDefault();
   if(await save($("#sw"),morning,{architecture:"ANEIRA-SW",duration_seconds:Math.max(1,Math.round((Date.now()-morningStart)/1000)),pre_arousal_0_10:number(morning,"pre"),post_arousal_0_10:number(morning,"post"),metadata:{entry_type:"morning",overnight_awakenings:number(morning,"awakenings"),morning_resting_bpm:number(morning,"bpm"),restoration_rating_0_10:number(morning,"restoration")}}))morningStart=Date.now();
 });
 $("#refresh").addEventListener("click",history);
 window.addEventListener("pagehide",()=>{if(active){clearInterval(active.timer);active.ctx.close().catch(()=>{});active=null;}});
 request("/config").then(c=>{
   cfg=c;$("#rf-info").textContent=c.default_rf_plan.breaths_per_minute+" breaths/min · "+c.default_rf_plan.duration_minutes+" minutes · band-limited brown noise and sine anchors";
   $("#tv-info").textContent=c.default_tv_plan.total_cycles+" cycles · "+c.default_tv_plan.phases.inhale_sec+" s inhale · "+c.default_tv_plan.phases.hold_sec+" s hold · "+c.default_tv_plan.phases.exhale_sec+" s exhale";
   $("#sw-info").textContent=c.default_sw_plan.wind_down_minutes+"-minute wind-down · five-stage acoustic taper";
   buttons();$("button",il).disabled=false;$("button",morning).disabled=false;history();
 }).catch(e=>cards.forEach(c=>tell(c,e.message)));
})();
