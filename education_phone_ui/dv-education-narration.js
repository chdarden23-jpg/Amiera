/* User-started local speech for published Education reading pages only.
   Never inspect saved answers, reflection summaries, or form values. */
(() => {
  'use strict';
  const page = document.getElementById('pageContent');
  const stage = document.getElementById('readerStage');
  const progress = document.getElementById('saveStatus');
  if (!page || !stage || !progress || document.getElementById('eduNarration')) return;

  const synth = window.speechSynthesis;
  const available = Boolean(synth && typeof synth.getVoices === 'function'
    && typeof window.SpeechSynthesisUtterance === 'function');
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

  let current = null, chunks = [], index = 0, offset = 0;
  let playing = false, paused = false, utterance = null, sequence = 0;
  let voice = null, watchdog = null;

  const label = () => {
    play.textContent = playing ? 'Pause narration' : paused ? 'Resume narration' : 'Play narration';
  };
  function note(value='') {
    message.textContent = value;
    message.hidden = !value;
  }
  function announce(value) {announcement.textContent = value;}

  function stopEngine() {
    sequence++;
    clearTimeout(watchdog);
    if (utterance) {
      utterance.onend = utterance.onerror = utterance.onboundary = utterance.onstart = null;
      utterance = null;
      synth.cancel();
    }
  }
  function reset() {
    stopEngine();
    chunks = []; index = offset = 0;
    playing = paused = false;
    voice = null;
    note();
    label();
  }
  function reading() {return !stage.hidden && page.querySelector(':scope > .page-body');}

  function pageChanged() {
    const source = reading() || null;
    if (source !== current) {
      reset();
      current = source;
      announce('');
    }
    play.hidden = !source;
  }

  function publishedText(source) {
    const copy = source.cloneNode(true);
    // Do not narrate citations, controls, or hidden nodes.
    copy.querySelectorAll('button, input, textarea, select, output, [hidden], [aria-hidden="true"]').forEach(n=>n.remove());
    const title = [...page.children].filter(n=>n.matches('h2,h3')).map(n=>n.textContent.trim());
    const paragraphs = [...copy.querySelectorAll('p,li,blockquote')]
      .filter(n=>!n.querySelector('p,li,blockquote'))
      .map(n=>n.textContent.trim());
    return [...title,...(paragraphs.length?paragraphs:[copy.textContent.trim()])].filter(Boolean);
  }
  function smallChunks(blocks) {
    // Short utterances keep long education pages responsive on phones.
    const cap = 230;
    const out = [];
    for (let block of blocks) {
      block = block.replace(/\s+/g,' ').trim();
      while (block.length > cap) {
        const section = block.slice(0,cap+1);
        const lastBreak = Math.max(section.lastIndexOf('. '),section.lastIndexOf('? '),section.lastIndexOf('! '));
        const boundary = lastBreak > 75 ? lastBreak+1 : section.lastIndexOf(' ');
        const at = boundary>0 ? boundary : cap;
        out.push(block.slice(0,at).trim());
        block = block.slice(at).trim();
      }
      if (block) out.push(block);
    }
    return out;
  }
  function localVoice() {
    const lang = (document.documentElement.lang || 'en').toLowerCase();
    const base = lang.split('-')[0];
    const list = synth.getVoices().filter(v=>v.localService === true &&
      v.lang.toLowerCase().split('-')[0] === base);
    return list.find(v=>v.default && v.lang.toLowerCase()===lang)
      || list.find(v=>v.default) || list.find(v=>v.lang.toLowerCase()===lang) || list[0];
  }
  function failed(value) {
    stopEngine();
    playing = false;
    paused = false;
    index = offset = 0;
    label();
    note(value);
    announce('');
  }
  function next(expected) {
    if (!playing || expected !== sequence || current !== reading()) return;
    if (index >= chunks.length) {
      stopEngine();
      playing = paused = false;
      index = offset = 0;
      label();
      announce('Narration finished.');
      return;
    }
    // Resume at the most recent word boundary when provided by the device.
    const start = offset;
    const sentence = chunks[index].slice(start).trimStart();
    if (!sentence) {index++;offset=0;next(expected);return;}
    const item = new SpeechSynthesisUtterance(sentence);
    const startAt = chunks[index].length - sentence.length;
    item.voice = voice;
    item.lang = voice.lang;
    item.rate = 0.95;
    utterance = item;
    item.onstart = ()=>{if (utterance===item) clearTimeout(watchdog);};
    item.onboundary = e=>{
      if (utterance===item && Number.isFinite(e.charIndex) && e.charIndex>=0
          && e.charIndex<sentence.length) offset=startAt+e.charIndex;
    };
    item.onend = ()=>{
      if (utterance!==item || sequence!==expected) return;
      clearTimeout(watchdog);
      utterance=null;
      index++;
      offset=0;
      next(expected);
    };
    item.onerror = ()=>{
      if (utterance===item && sequence===expected) failed('Narration couldn’t start. Check your device’s speech settings and try again.');
    };
    watchdog=setTimeout(()=>{
      if (utterance===item && sequence===expected) failed('No audio started. Check your device’s speech settings and try again.');
    },9000);
    try {synth.speak(item);} catch {failed('Narration isn’t available on this device right now.');}
  }
  play.addEventListener('click',()=>{
    pageChanged();
    if (!current) return;
    if (!available) {note('Read-aloud isn’t available in this browser.');return;}
    if (playing) {
      stopEngine();
      playing = false;
      paused = true;
      label();
      announce('Narration paused.');
      return;
    }
    try {voice=localVoice();} catch {voice=null;}
    if (!voice) {note('No on-device voice is available. Check your device’s speech settings, then try again.');return;}
    if (!paused) {
      chunks=smallChunks(publishedText(current));
      index=offset=0;
    }
    if (!chunks.length) return;
    note();
    playing=true;
    paused=false;
    label();
    announce('Reading this page aloud.');
    next(++sequence);
  });

  new MutationObserver(pageChanged).observe(page,{childList:true});
  new MutationObserver(pageChanged).observe(stage,{attributes:true,attributeFilter:['hidden']});
  document.addEventListener('visibilitychange',()=>{if (document.hidden) {reset();announce('');}});
  window.addEventListener('pagehide',reset);
  if (available) try {synth.getVoices();} catch {}
  label();
  pageChanged();
})();
