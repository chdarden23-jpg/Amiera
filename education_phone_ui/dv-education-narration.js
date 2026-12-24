/* Published ANEIRA recordings only. No browser/system speech and no fallback voice. */
(() => {
  'use strict';
  const page = document.getElementById('pageContent');
  const stage = document.getElementById('readerStage');
  const progress = document.getElementById('saveStatus');
  const chapter = document.getElementById('runningChapter');
  const position = document.getElementById('pageIndicator');
  const module = location.pathname.match(/^\/education\/module(0[1-3])\/?$/)?.[1];
  if (!page || !stage || !progress || !chapter || !position || !module || document.getElementById('eduNarration')) return;

  const make = (tag,cls) => Object.assign(document.createElement(tag),{className:cls});
  const bar = make('div','edu-narration-bar');
  const play = make('button','edu-narration-button');
  const message = make('p','edu-narration-message');
  const announcement = make('span','edu-narration-sr');
  play.type = 'button';
  play.id = 'eduNarration';
  play.setAttribute('aria-describedby','eduNarrationMessage');
  message.id = 'eduNarrationMessage';
  message.hidden = true;
  announcement.setAttribute('role','status');
  progress.before(bar);
  bar.append(progress,play);
  bar.after(message,announcement);

  let active = null, source = null, playing = false, pending = false;
  const label = () => {
    play.textContent = playing || pending ? 'Pause narration' :
      active && active.currentTime > 0 && !active.ended ? 'Resume narration' : 'Play narration';
  };
  function note(text='') {
    message.textContent = text;
    message.hidden = !text;
  }
  function reset() {
    const old = active;
    active = null;
    playing = pending = false;
    if (old) {
      old.pause();
      old.removeAttribute('src');
      old.load();
    }
    announcement.textContent = '';
    note();
    label();
  }
  function currentPage() {
    const body = !stage.hidden && page.querySelector(':scope > .page-body');
    if (!body) return null;
    const ch = chapter.textContent.match(/\bCHAPTER\s+(\d+)/i)?.[1];
    const index = position.textContent.match(/\bPage\s+(\d+)/i)?.[1];
    if (!ch || !index) return null;
    return {body,key:'m'+module+'-c'+ch.padStart(2,'0')+'-p'+index.padStart(2,'0')};
  }
  function sync() {
    const now = currentPage();
    if (source?.body !== now?.body || source?.key !== now?.key) {
      reset();
      source = now;
    }
    play.hidden = !now;
  }
  function unavailable(audio) {
    if (audio!==active) return;
    reset();
    note('The ANEIRA recording isn’t available for this page yet.');
  }
  play.addEventListener('click', () => {
    sync();
    if (!source) return;
    if (active && (playing || pending)) {
      pending=false;active.pause();playing=false;label();
      announcement.textContent='Narration paused.';
      return;
    }
    note();
    if (!active) {
      const audio = new Audio('/education/narration/'+source.key+'.mp3');
      audio.preload = 'none';
      active = audio;
      audio.addEventListener('playing',()=>{if(audio!==active)return;pending=false;playing=true;label();announcement.textContent='Playing ANEIRA narration.';});
      audio.addEventListener('pause',()=>{if(audio!==active)return;pending=false;playing=false;label();});
      audio.addEventListener('ended',()=>{if(audio!==active)return;reset();announcement.textContent='Narration finished.';});
      audio.addEventListener('error',()=>unavailable(audio));
    }
    const audio = active;
    pending = true; label();
    try {audio.play().catch(()=>{if(pending)unavailable(audio);});}
    catch {unavailable(audio);}
  });
  new MutationObserver(sync).observe(page,{childList:true});
  new MutationObserver(sync).observe(stage,{attributes:true,attributeFilter:['hidden']});
  document.addEventListener('visibilitychange',()=>{if(document.hidden)reset();});
  window.addEventListener('pagehide',reset);
  label(); sync();
})();
