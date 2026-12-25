import { CognitiveShuffleAudio } from "./audio_engine.js";

const audio = new CognitiveShuffleAudio();
const $ = (id) => document.getElementById(id);
let words = [], index = 0, remaining = 0, running = false, paused = false;
let stepTimer = null, clock = null, generation = 0, deadline = 0, stepMs = 0;

function renderTime() {
  const seconds = Math.max(0, Math.ceil(remaining / 1000));
  $("shuf-timer").textContent = `${String(Math.floor(seconds / 60)).padStart(2, "0")}:${String(seconds % 60).padStart(2, "0")}`;
}

function stop(message) {
  generation++;
  clearTimeout(stepTimer);
  clearInterval(clock);
  audio.stopAll();
  running = paused = false;
  $("shuf-stage").classList.add("paused");
  $("shuf-status").textContent = message;
}

function next() {
  if (!running || paused || index >= words.length) return;
  const entry = words[index++];
  $("shuf-word").textContent = entry.word;
  $("shuf-meta").textContent = `Word ${index} of ${words.length} · ${entry.category}`;
  audio.speakWord(entry.word, { rate: Number($("shuf-rate").value), volume: Number($("shuf-voice-vol").value) });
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

async function start() {
  stop("Loading word sequence…");
  const request = generation;
  const duration = Number($("shuf-duration").value);
  const params = new URLSearchParams({
    duration_sec: duration,
    inter_word_gap_sec: $("shuf-gap").value,
    speech_rate: $("shuf-rate").value,
  });
  try {
    const response = await fetch(`/rumination-hub/cognitive-shuffle/api/session?${params}`);
    if (!response.ok) throw new Error("Unable to load session");
    const data = await response.json();
    if (request !== generation) return;
    words = data.words;
    if (!words.length) throw new Error("No words available");
    index = 0;
    remaining = duration * 1000;
    stepMs = remaining / words.length;
    running = true;
    paused = false;
    audio.startBed($("shuf-bed-mode").value, Number($("shuf-bed-vol").value));
    $("shuf-stage").classList.remove("paused");
    $("shuf-status").textContent = "Running.";
    renderTime();
    startClock();
    next();
  } catch (_) {
    if (request === generation) stop("Unable to start session. Please try again.");
  }
}

$("shuf-play").addEventListener("click", () => {
  if (running && !paused) return;
  if (!paused) return void start();
  paused = false;
  $("shuf-stage").classList.remove("paused");
  $("shuf-status").textContent = "Running.";
  audio.startBed($("shuf-bed-mode").value, Number($("shuf-bed-vol").value));
  startClock();
  next();
});
$("shuf-pause").addEventListener("click", () => {
  if (!running || paused) return;
  remaining = Math.max(0, deadline - Date.now());
  paused = true;
  clearTimeout(stepTimer);
  clearInterval(clock);
  audio.stopAll();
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
$("shuf-bed-vol").addEventListener("input", (event) => audio.setBedVolume(Number(event.target.value)));
$("shuf-bed-mode").addEventListener("change", (event) => {
  if (running && !paused) audio.startBed(event.target.value, Number($("shuf-bed-vol").value));
});
