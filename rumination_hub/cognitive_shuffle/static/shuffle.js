import { AneiraCognitiveShuffleAudio } from "/static/js/aneira_cognitive_shuffle_audio.js";
import { CognitiveShuffleAudio } from "./audio_engine.js";

let audio = null, droneAudio = null;
function stopAcoustics() {
  if (droneAudio) droneAudio.stopBed();
  droneAudio = null;
  if (audio) audio.stop();
  audio = null;
}
const $ = (id) => document.getElementById(id);
// Recorded voice playback is isolated from the unchanged acoustic engine.
// Decode the approved recordings once into separate immutable word buffers,
// rather than seeking a media element on every word (which races on mobile Safari).
const recordingBase="/rumination-hub/cognitive-shuffle/static/";
let voiceContext=null,voiceSource=null,voiceClips=null,voiceLoading=null;
function prepareVoices() {
  if (voiceClips) return Promise.resolve(voiceClips);
  if (voiceLoading) return voiceLoading;
  const Context=window.AudioContext||window.webkitAudioContext;
  if (!Context) return Promise.reject(Error("Recorded speech playback is unavailable"));
  voiceContext ||= new Context();
  voiceLoading=fetch(recordingBase+"recorded-words.json",{cache:"no-store"})
    .then(r=>{if(!r.ok)throw Error("Unable to load voice manifest");return r.json();})
    .then(async groups=>{
      const clips=new Map();
      await Promise.all(groups.map(async group=>{
        const r=await fetch(recordingBase+group.file);
        if(!r.ok)throw Error("Unable to load word recordings");
        const data=await r.arrayBuffer();
        const sprite=await new Promise((resolve,reject)=>voiceContext.decodeAudioData(data,resolve,reject));
        const rate=sprite.sampleRate,clipLength=Math.round(rate*group.clip_seconds);
        for(let index=0;index<group.words.length;index++){
          for(let parity=0;parity<2;parity++){
            const offset=Math.round((2*index+parity)*group.slot_seconds*rate);
            if(offset+clipLength>sprite.length)throw Error("Missing word recording");
            const clip=voiceContext.createBuffer(sprite.numberOfChannels,clipLength,rate);
            for(let c=0;c<sprite.numberOfChannels;c++){
              clip.getChannelData(c).set(sprite.getChannelData(c).subarray(offset,offset+clipLength));
            }
            const key=group.words[index]+":"+parity;
            if(clips.has(key))throw Error("Duplicate word recording");
            clips.set(key,clip);
          }
        }
      }));
      voiceClips=clips;return clips;
    }).catch(error=>{voiceLoading=null;throw error;});
  return voiceLoading;
}
function stopWordVoice() {
  if(!voiceSource)return;
  try {voiceSource.stop();}catch(_){}
  try {voiceSource.disconnect();}catch(_){}
  voiceSource=null;
}
function playRecordedWord(word,sequenceIndex) {
  const clip=voiceClips?.get(word.toLowerCase()+":"+(sequenceIndex%2));
  if(!clip||voiceContext?.state!=="running")throw Error("Word recording not ready");
  stopWordVoice();
  const source=voiceContext.createBufferSource();
  source.buffer=clip;
  source.connect(voiceContext.destination);
  source.onended=()=>{if(voiceSource===source){source.disconnect();voiceSource=null;}};
  voiceSource=source;
  source.start();
}
let words = [], index = 0, remaining = 0, running = false, paused = false;
const sessions = new Map();
let stepTimer = null, clock = null, generation = 0, deadline = 0, stepMs = 0;

function renderTime() {
  const seconds = Math.max(0, Math.ceil(remaining / 1000));
  $("shuf-timer").classList.add("live");
  const progress = $("shuf-progress");
  if (progress) {
    progress.max = Number($("shuf-duration").value) * 1000;
    progress.value = Math.max(0, progress.max - remaining);
    progress.classList.add("live");
  }
  $("shuf-timer").textContent = `${String(Math.floor(seconds / 60)).padStart(2, "0")}:${String(seconds % 60).padStart(2, "0")}`;
}

function stop(message) {
  generation++;
  clearTimeout(stepTimer);
  clearInterval(clock);
  stopAcoustics();
  stopWordVoice();
  running = paused = false;
  $("shuf-stage").classList.add("paused");
  $("shuf-status").textContent = message;
}

function next() {
  if (!running || paused) return;
  if (index >= words.length) { stop("Session complete."); return; }
  const entry = words[index++];
  try { playRecordedWord(entry.word,index-1); } catch (_) { stop("Word voice unavailable. Please try again."); return; }
  $("shuf-word").textContent = entry.word;
  $("shuf-word").classList.add("live");
  $("shuf-meta").textContent = `Word ${index} of ${words.length} · ${entry.category}`;
  stepTimer = setTimeout(next, stepMs);
}

function startClock() {
  deadline = Date.now() + remaining;
  clock = setInterval(() => {
    remaining = Math.max(0, deadline - Date.now());
    renderTime();
    if (!remaining) stop("Session complete.");
  }, 250);
}

function preloadSession(duration) {
  const params = new URLSearchParams({duration_sec:duration,inter_word_gap_sec:$("shuf-gap").value,speech_rate:$("shuf-rate").value,unique:"true",count:"96"});
  return fetch(`/rumination-hub/cognitive-shuffle/api/session?${params}`,{cache:"no-store"})
    .then(response => {if (!response.ok) throw new Error("Unable to load session");return response.json();})
    .then(data => {
      const list=data.words;
      if (!list?.length || new Set(list.map(entry=>entry.word.toLowerCase())).size!==list.length) throw new Error("Unique word sequence unavailable");
      sessions.set(duration,list);
    });
}

async function start(preparedContext = null) {
  stop("Loading word sequence…");
  const request=generation;
  const duration=Number($("shuf-duration").value);
  const gap=Number($("shuf-gap").value);
  try {
    const loadingVoice=prepareVoices();
    const startingVoice=voiceContext?.resume();
    const startingAudio=startAudio(request, preparedContext);
    const loadingSession=sessions.has(duration)?Promise.resolve():preloadSession(duration);
    if(!voiceClips||!sessions.has(duration)){
      $("shuf-word").textContent="Loading…";
      $("shuf-word").classList.add("live");
    }
    await Promise.all([loadingVoice,startingVoice,startingAudio,loadingSession]);
    if(request!==generation)return;
    words=sessions.get(duration); sessions.delete(duration);
    if(words.length<Math.ceil(duration/gap)||words.some(entry=>!voiceClips.has(entry.word.toLowerCase()+":0")||!voiceClips.has(entry.word.toLowerCase()+":1")))throw Error("Incomplete word bank");
    index=0;remaining=duration*1000;stepMs=gap*1000;running=true;paused=false;
    $("shuf-stage").classList.remove("paused");
    $("shuf-status").textContent="Running.";
    renderTime();startClock();next();
  } catch (_) { if (request===generation) stop("Unable to start session. Please try again."); }
}

async function startAudio(request, preparedContext = null) {
  const current = new AneiraCognitiveShuffleAudio({
    slope: $("shuf-slope").value,
    bedGain: Number($("shuf-bed-vol").value),
    stereoBeatEnabled: $("shuf-beat-enabled").checked,
    beatWaveform: $("shuf-waveform").value,
    carrierHz: Number($("shuf-carrier").value),
    beatOffsetHz: Number($("shuf-offset").value),
    beatGain: Number($("shuf-beat-vol").value),
  });
  if (preparedContext) current.ctx = preparedContext;
  audio = current;
  await current.start();
  if (request !== generation) { current.stop(); return; }
  // Owner-approved combination: reuse the archived dual-triangle drone with
  // its original default volume and the same active audio context.
  const drone = new CognitiveShuffleAudio();
  drone.ctx = current.ctx;
  droneAudio = drone;
  drone.startBed("triangle_drone");
}

for (const button of document.querySelectorAll("[data-duration], [data-intro-duration]")) {
  button.addEventListener("click", () => {
    if (running) return;
    const duration = button.dataset.duration || button.dataset.introDuration;
    $("shuf-duration").value = duration;
    document.querySelector(".onyx-shuffle")?.classList.add("duration-changed");
    for (const option of document.querySelectorAll("[data-duration], [data-intro-duration]")) {
      option.setAttribute("aria-pressed", String((option.dataset.duration || option.dataset.introDuration) === duration));
    }
    remaining = Number(duration) * 1000;
    renderTime();
  });
}

// Explain the tool before a new session. Audio contexts can be unlocked by
// the OK gesture, but no source starts until the visual countdown completes.
const intro = $("shuf-intro"), introOK = $("shuf-intro-ok");
const instructions = $("shuf-intro-instructions"), countdown = $("shuf-intro-countdown");
const countdownNumber = $("shuf-countdown-number");
let introTimer = null, introContext = null, introToken = 0;
function resetIntro() {
  clearTimeout(introTimer); introTimer = null; introToken++;
  if (introContext) { void introContext.close().catch(()=>{}); introContext = null; }
  instructions.hidden = false; countdown.hidden = true;
  introOK.disabled = false; countdownNumber.textContent = "3";
  for(const option of intro.querySelectorAll("[data-intro-duration]"))option.disabled=false;
}
function openIntro() {
  if (intro.open) return;
  resetIntro();
  intro.showModal();
  introOK.focus();
}
intro.addEventListener("close", resetIntro);
intro.addEventListener("click", event => {
  if (event.target === intro) {
    const rect = intro.getBoundingClientRect();
    if (event.clientX < rect.left || event.clientX > rect.right || event.clientY < rect.top || event.clientY > rect.bottom) intro.close();
  }
});
introOK.addEventListener("click", async () => {
  if (introOK.disabled) return;
  introOK.disabled = true;
  const token = ++introToken;
  try {
    const AudioCtx = window.AudioContext || window.webkitAudioContext;
    introContext = new AudioCtx();
    const acousticReady = introContext.resume();
    const loading = prepareVoices();
    const voiceReady = voiceContext.resume();
    const duration = Number($("shuf-duration").value);
    for(const option of intro.querySelectorAll("[data-intro-duration]"))option.disabled=true;
    await Promise.all([acousticReady, loading, voiceReady, preloadSession(duration)]);
    if (!intro.open || token !== introToken) return;
    instructions.hidden = true; countdown.hidden = false; countdownNumber.textContent = "3";
    let number = 3;
    function tick() {
      if (!intro.open || token !== introToken) return;
      if (--number > 0) {
        countdownNumber.textContent = String(number);
        introTimer = setTimeout(tick, 1000);
      } else {
        const prepared = introContext; introContext = null;
        intro.close();
        void start(prepared);
      }
    }
    introTimer = setTimeout(tick, 1000);
  } catch (_) {
    if (token === introToken) {
      intro.close();
      stop("Unable to start session. Please try again.");
    }
  }
});

$("shuf-play").addEventListener("click", async () => {
  if (running && !paused) return;
  if (!paused) { openIntro(); return; }
  const request = ++generation;
  try {
    const startingVoice=voiceContext.resume();
    const startingAudio=startAudio(request);
    await Promise.all([startingVoice,startingAudio]);
    if(request!==generation)return;
    paused = false;
    $("shuf-stage").classList.remove("paused");
    $("shuf-status").textContent = "Running.";
    startClock();
    next();
  } catch (_) {
    if (request === generation) stop("Unable to start session. Please try again.");
  }
});
$("shuf-pause").addEventListener("click", () => {
  if (!running || paused) return;
  remaining = Math.max(0, deadline - Date.now());
  paused = true;
  clearTimeout(stepTimer);
  clearInterval(clock);
  generation++;
  stopAcoustics();
  stopWordVoice();
  $("shuf-stage").classList.add("paused");
  $("shuf-status").textContent = "Paused.";
  renderTime();
});
$("shuf-skip").addEventListener("click", () => {
  if (!running || paused) return;
  clearTimeout(stepTimer);
  next();
});
$("shuf-restart").addEventListener("click", () => { sessions.clear(); if (running) void start(); else openIntro(); });
$("shuf-stop").addEventListener("click", () => stop("Stopped."));
$("shuf-bed-vol").addEventListener("input", (event) => {
  if (audio) audio.setBedGain(Number(event.target.value));
});
$("shuf-beat-vol").addEventListener("input", (event) => {
  if (audio) audio.setBeatGain(Number(event.target.value));
});
for (const id of ["shuf-slope", "shuf-beat-enabled", "shuf-waveform", "shuf-carrier", "shuf-offset"]) {
  $(id).addEventListener("change", async () => {
    if (!running || paused) return;
    const request = ++generation;
    stopAcoustics();
    try {
      await startAudio(request);
    } catch (_) {
      if (request === generation) stop("Unable to start session. Please try again.");
    }
  });
}

if ($("shuf-progress")) {
  remaining = Number($("shuf-duration").value) * 1000;
  renderTime();
}

// Instructions appear immediately upon entering the tool, with no audio.
openIntro();
void prepareVoices().catch(()=>{});
