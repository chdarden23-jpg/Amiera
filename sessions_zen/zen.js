/* Independent, opt-in music for the two native prompted journal writing areas.
 * No journal handlers, data, existing media controllers or Freestyle DOM are changed. */
(() => {
  'use strict';
  if(new URLSearchParams(location.search).get('via')==='dv-hub') return;
  const source=document.currentScript?.dataset.audioSrc;
  const root=document.body, entry=document.getElementById('master-entry');
  const prompted=document.getElementById('master-prompted');
  if(!source||!entry||!prompted||!document.getElementById('aneira-sessions-native'))return;

  let activeMode=null, modal=null, control=null, sheet=null, player=null, generation=0;
  const styles=`
body:is([data-sessions-native="guided"],[data-sessions-native="gratitude"]) .sj-zen-dialog {
 box-sizing:border-box; width:min(420px,calc(100vw - 32px));max-height:calc(100dvh - 28px);overflow:auto;
 margin:auto;padding:23px 18px 18px;border:2px solid transparent;border-radius:22px;
 color:var(--sj-text);background:var(--sj-silk) padding-box,var(--sj-metal) border-box;
 box-shadow:0 12px 50px #000a,var(--sj-bevel);text-align:center;color-scheme:dark
}
body:is([data-sessions-native="guided"],[data-sessions-native="gratitude"]) .sj-zen-dialog::backdrop{background:#080808bf}
body:is([data-sessions-native="guided"],[data-sessions-native="gratitude"]) .sj-zen-dialog h2{
 font:600 clamp(23px,5.8vw,29px)/1.12 var(--sj-serif);color:var(--sj-gold);margin:0 0 21px
}
body:is([data-sessions-native="guided"],[data-sessions-native="gratitude"]) .sj-zen-actions{display:grid;grid-template-columns:1fr 1fr;gap:12px}
body:is([data-sessions-native="guided"],[data-sessions-native="gratitude"]) #sj-zen-dialog .sj-zen-actions button{min-height:44px;width:100%;font-size:21px}
body:is([data-sessions-native="guided"],[data-sessions-native="gratitude"]) .sj-prompt-nav>.sj-zen-control{
 grid-column:3;grid-row:1;justify-self:end;width:min(100%,100px);min-width:0;padding:4px 6px;min-height:35px;
 white-space:normal;font-size:15px;line-height:1
}
`;
  function button(label,classes){
    const node=document.createElement('button');node.type='button';node.className='sj-action '+classes;node.textContent=label;return node;
  }
  function ensureSheet(){
    if(sheet) return;
    sheet=document.createElement('style');sheet.id='aneira-sessions-zen-style';sheet.textContent=styles;
    document.head.append(sheet);
  }
  function closePrompt(){
    if(!modal)return;
    const old=modal;modal=null;
    if(old.open)old.close();
    old.remove();
  }
  function trimSheet(){
    if(!modal&&!control&&sheet){sheet.remove();sheet=null}
  }
  function stopAudio(){
    ++generation;
    const old=player;player=null;
    if(old){old.pause();old.removeAttribute('src');old.load()}
    if(control){control.remove();control=null}
    trimSheet();
  }
  function leave(){
    closePrompt();stopAudio();trimSheet();activeMode=null;
  }

  function currentWritingMode(){
    const mode=root.dataset.sessionsNative;
    if((mode!=='guided'&&mode!=='gratitude')||root.dataset.sessionsMaster!==mode)return null;
    if(prompted.hidden||entry.hidden||entry.readOnly||!entry.isConnected)return null;
    return mode;
  }
  function setControl(label,handler,description){
    ensureSheet();
    if(!control){
      control=button(label,'sj-zen-control');
      const nav=prompted.querySelector('.sj-prompt-nav');
      if(!nav)return;
      nav.append(control);
    }
    control.textContent=label;control.setAttribute('aria-label',description||label);control.onclick=handler;
  }
  function playMusic(){
    if(!activeMode||currentWritingMode()!==activeMode||player)return;
    closePrompt();
    const audio=new Audio();
    player=audio;const token=++generation;
    audio.preload='none';audio.loop=true;audio.volume=.75;audio.src=source;
    setControl('Stop music',stopAudio,'Stop Zen music');
    function failed(){
      if(token!==generation||player!==audio)return;
      stopAudio();
      if(activeMode&&currentWritingMode()===activeMode)setControl('Try music',playMusic,'Zen music could not play. Try again.');
    }
    audio.addEventListener('error',failed,{once:true});
    // play() is called within Yes' explicit user gesture. No fetch, preload,
    // playback or audio element is created on arrival or after No.
    try{Promise.resolve(audio.play()).catch(failed)}catch(_){failed()}
  }

  function ask(){
    ensureSheet();
    const dialog=document.createElement('dialog');modal=dialog;
    dialog.className='sj-zen-dialog';dialog.id='sj-zen-dialog';dialog.setAttribute('aria-labelledby','sj-zen-title');
    const title=document.createElement('h2');title.id='sj-zen-title';
    title.textContent='Would you like to hear Zen music while you are reflecting?';
    const actions=document.createElement('div');actions.className='sj-zen-actions';
    const yes=button('Yes','sj-zen-yes'), no=button('No','sj-zen-no');
    no.autofocus=true;
    const decline=()=>{closePrompt();trimSheet()};
    yes.addEventListener('click',playMusic);
    no.addEventListener('click',decline);
    dialog.addEventListener('cancel',event=>{event.preventDefault();decline()});
    actions.append(yes,no);dialog.append(title,actions);root.append(dialog);
    try{dialog.showModal()}catch(_){dialog.remove();modal=null;trimSheet()}
  }
  function sync(){
    const mode=currentWritingMode();
    if(mode===activeMode)return;
    leave();
    if(!mode)return;
    activeMode=mode;ask();
  }
  const schedule=()=>queueMicrotask(sync);
  // Observe only the three attributes which describe actual entry/exit from the native writing areas.
  const observer=new MutationObserver(schedule);
  observer.observe(root,{attributes:true,attributeFilter:['data-sessions-native','data-sessions-master']});
  observer.observe(prompted,{attributes:true,attributeFilter:['hidden']});
  observer.observe(entry,{attributes:true,attributeFilter:['hidden','readonly']});
  document.addEventListener('aneira:journal-render',schedule);
  document.addEventListener('aneira:journal-hub',schedule);
  window.addEventListener('pagehide',leave);
  window.addEventListener('pageshow',schedule);
  sync();
})();
