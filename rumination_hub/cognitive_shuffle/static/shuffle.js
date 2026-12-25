import { AneiraCognitiveShuffleAudio } from "/static/js/aneira_cognitive_shuffle_audio.js";

let audio = null;
const $ = (id) => document.getElementById(id);
const voicePlayer=$("shuf-narration");
const recordedWords=["mailbox","kettle","lantern","chair","umbrella","bridge","anchor","violin","pebble","book","window","pillow","spoon","apple","clock","shoe","basket","candle","blanket","bottle","bicycle","door","cup","table"];
const voiceSlotSeconds=5; // Voice-only recording layout, not session timing.
let voiceEnd=0;
let voiceStart=null;
function stopWordVoice() {
  voiceStart=null;voiceEnd=0;
  voicePlayer.pause();
}
function playRecordedWord(word,sequenceIndex) {
  const position=recordedWords.indexOf(word.toLowerCase());
  if(position<0) return;
  const start=(2*position+(sequenceIndex%2))*voiceSlotSeconds;
  voiceStart=start;voiceEnd=start+voiceSlotSeconds-.15;
  try { voicePlayer.currentTime=start; } catch (_) {}
  void voicePlayer.play().catch(()=>{});
}
voicePlayer.addEventListener("loadedmetadata",()=>{
  if(voiceStart!==null) voicePlayer.currentTime=voiceStart;
});
voicePlayer.addEventListener("timeupdate",()=>{
  if(voiceEnd && voicePlayer.currentTime>=voiceEnd) voicePlayer.pause();
});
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
  if (audio) audio.stop();
  audio = null;
  stopWordVoice();
  running = paused = false;
  $("shuf-stage").classList.add("paused");
  $("shuf-status").textContent = message;
}

function next() {
  if (!running || paused || index >= words.length) return;
  const entry = words[index++];
  $("shuf-word").textContent = entry.word;
  $("shuf-word").classList.add("live");
  $("shuf-meta").textContent = `Word ${index} of ${words.length} · ${entry.category}`;
  playRecordedWord(entry.word,index-1);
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
  const params = new URLSearchParams({duration_sec:duration,inter_word_gap_sec:$("shuf-gap").value,speech_rate:$("shuf-rate").value});
  return fetch(`/rumination-hub/cognitive-shuffle/api/session?${params}`)
    .then(response => {if (!response.ok) throw new Error("Unable to load session");return response.json();})
    .then(data => {if (!data.words?.length) throw new Error("No words available"); sessions.set(duration,data.words);});
}

async function start() {
  stop("Loading word sequence…");
  const request=generation;
  const duration=Number($("shuf-duration").value);
  const gap=Number($("shuf-gap").value);
  if (!sessions.has(duration)) {
    $("shuf-status").textContent="Loading sequence. Tap Play again when ready.";
    void preloadSession(duration).catch(()=>{ $("shuf-status").textContent="Unable to load session. Please try again."; });
    return;
  }
  try {
    // Start the same existing acoustic engine and first spoken word directly from
    // the user's tap, before the asynchronous audio-context resume on iOS.
    const startingAudio=startAudio(request);
    words=sessions.get(duration);
    index=0;remaining=duration*1000;stepMs=gap*1000;running=true;paused=false;
    $("shuf-stage").classList.remove("paused");
    $("shuf-status").textContent="Running.";
    renderTime();startClock();next();
    await startingAudio;
  } catch (_) { if (request===generation) stop("Unable to start session. Please try again."); }
}

async function startAudio(request) {
  const current = new AneiraCognitiveShuffleAudio({
    slope: $("shuf-slope").value,
    bedGain: Number($("shuf-bed-vol").value),
    stereoBeatEnabled: $("shuf-beat-enabled").checked,
    beatWaveform: $("shuf-waveform").value,
    carrierHz: Number($("shuf-carrier").value),
    beatOffsetHz: Number($("shuf-offset").value),
    beatGain: Number($("shuf-beat-vol").value),
  });
  audio = current;
  await current.start();
  if (request !== generation) current.stop();
}

for (const button of document.querySelectorAll("[data-duration]")) {
  button.addEventListener("click", () => {
    if (running) return;
    $("shuf-duration").value = button.dataset.duration;
    button.closest(".onyx-shuffle")?.classList.add("duration-changed");
    for (const option of document.querySelectorAll("[data-duration]")) {
      option.setAttribute("aria-pressed", String(option === button));
    }
    remaining = Number(button.dataset.duration) * 1000;
    renderTime();
  });
}

$("shuf-play").addEventListener("click", async () => {
  if (running && !paused) return;
  if (!paused) return void start();
  const request = ++generation;
  try {
    const startingAudio = startAudio(request);
    paused = false;
    $("shuf-stage").classList.remove("paused");
    $("shuf-status").textContent = "Running.";
    startClock();
    next();
    await startingAudio;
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
  if (audio) audio.stop();
  audio = null;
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
$("shuf-restart").addEventListener("click", start);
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
    if (audio) audio.stop();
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

for (const duration of [90,120,180]) { void preloadSession(duration).catch(()=>{}); }
