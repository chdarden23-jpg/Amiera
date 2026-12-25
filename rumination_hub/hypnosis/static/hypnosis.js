import { AneiraHypnosisAudio } from "/static/js/aneira_hypnosis_audio.js";

const $ = (id) => document.getElementById(id);
let audio;
let selected;
let timer;
let request = 0;
let start = 0;
let elapsedMs = 0;
let playing = false;
let paused = false;
const narrationIds={down_regulation:"track_1_nervous_system",trauma_bond_unwinding:"track_2_trauma_bond",deep_restorative_focus:"track_3_deep_rest"};
const narration = new Map();
let nextBeat=0;
function readBeat(track, seconds) {
  const beats=narration.get(track.track_id)||[];
  while(nextBeat<beats.length && seconds>=beats[nextBeat].start_ratio*track.duration_sec) {
    const beat=beats[nextBeat++];
    if(beat.text && "speechSynthesis" in window) {
      window.speechSynthesis.speak(new SpeechSynthesisUtterance(beat.text));
    }
  }
}

function formatTime(seconds) {
  const minutes = Math.floor(seconds / 60);
  return `${String(minutes).padStart(2, "0")}:${String(seconds % 60).padStart(2, "0")}`;
}

function renderProgress(seconds, duration) {
  $("hyp-timer").textContent = `${formatTime(seconds)} / ${formatTime(duration)}`;
  $("hyp-elapsed").textContent = formatTime(seconds);
  $("hyp-total").textContent = formatTime(duration);
  $("hyp-progress").max = duration;
  $("hyp-progress").value = seconds;
  for (const id of ["hyp-elapsed", "hyp-total", "hyp-progress"]) $(id).classList.add("live");
}

function stopSession(message = "Stopped.") {
  request++;
  if ("speechSynthesis" in window) window.speechSynthesis.cancel();
  if (audio) {
    audio.stop();
    if (audio.ctx?.state === "suspended") void audio.ctx.resume().catch(() => {});
  }
  clearInterval(timer);
  timer = null;
  playing = paused = false;
  $("hyp-pulse").classList.remove("playing");
  $("hyp-status").textContent = message;
}

function selectTrack(track) {
  stopSession(`${track.title} ready. ${track.framing}`);
  selected = track;
  elapsedMs = 0;
  $("hyp-coming-status").hidden = true;
  renderProgress(0, track.duration_sec);
  document.querySelectorAll(".track-btn").forEach((button) => {
    const active = button.dataset.trackId === track.track_id;
    button.classList.toggle("active", active);
    button.setAttribute("aria-pressed", String(active));
  });
}

async function init() {
  try {
    const response = await fetch("/rumination-hub/hypnosis/api/tracks");
    if (!response.ok) throw new Error("Unable to load tracks");
    const { tracks } = await response.json();
    await Promise.allSettled(Object.entries(narrationIds).map(async ([id,legacyId])=>{
      const scriptResponse=await fetch("/rumination-hub/hypnosis/api/tracks/"+legacyId);
      if(scriptResponse.ok) {const spec=await scriptResponse.json();narration.set(id,spec.script_beats||[]);}
    }));
    audio = new AneiraHypnosisAudio(Object.fromEntries(tracks.map((track) => [track.track_id, track])));
    for (const button of document.querySelectorAll(".track-btn")) {
      const track = tracks.find((entry) => entry.track_id === button.dataset.trackId);
      if (!track) continue;
      button.disabled = false;
      button.addEventListener("click", () => selectTrack(track));
    }
    if (tracks.length) {
      selectTrack(tracks[0]);
      for (const id of ["hyp-play", "hyp-pause", "hyp-restart", "hyp-stop"]) $(id).disabled = false;
    } else {
      $("hyp-status").textContent = "No tracks available.";
    }
  } catch (_) {
    $("hyp-status").textContent = "Unable to load tracks. Please try again later.";
  }
}

function startClock(track) {
  start = performance.now() - elapsedMs;
  timer = setInterval(() => {
    elapsedMs = Math.min(track.duration_sec * 1000, performance.now() - start);
    const elapsed = Math.floor(elapsedMs / 1000);
    renderProgress(elapsed, track.duration_sec);
    readBeat(track,elapsed);
    if (elapsed >= track.duration_sec) stopSession("Session complete.");
  }, 250);
}

async function startPlayback() {
  if (!selected || !audio) return;
  stopSession("Starting…");
  const currentRequest = request;
  const track = selected;
  elapsedMs = 0;
  nextBeat=0;
  try {
    const starting=audio.startTrack(track.track_id);
    readBeat(track,0);
    const started = await starting;
    if (!started || currentRequest !== request) return;
    $("hyp-status").textContent = `Playing: ${track.title}`;
    $("hyp-coming-status").hidden = true;
    $("hyp-pulse").classList.add("playing");
    playing = true;
    renderProgress(0, track.duration_sec);
    startClock(track);
  } catch (_) {
    if (currentRequest === request) stopSession("Unable to start audio.");
  }
}

$("hyp-play").addEventListener("click", async () => {
  if (!audio || playing) return;
  if (!paused) return void startPlayback();
  const currentRequest = request;
  try {
    if ("speechSynthesis" in window) window.speechSynthesis.resume();
    await audio.ctx.resume();
    if (currentRequest !== request) return;
    paused = false;
    playing = true;
    $("hyp-pulse").classList.add("playing");
    $("hyp-status").textContent = `Playing: ${selected.title}`;
    startClock(selected);
  } catch (_) {
    if (currentRequest === request) stopSession("Unable to resume audio.");
  }
});
$("hyp-pause").addEventListener("click", async () => {
  if (!audio || !playing) return;
  const currentRequest = request;
  elapsedMs = Math.min(selected.duration_sec * 1000, performance.now() - start);
  clearInterval(timer);
  timer = null;
  playing = false;
  paused = true;
  try {
    if ("speechSynthesis" in window) window.speechSynthesis.pause();
    await audio.ctx.suspend();
    if (currentRequest !== request) return;
    $("hyp-pulse").classList.remove("playing");
    $("hyp-status").textContent = "Paused.";
    renderProgress(Math.floor(elapsedMs / 1000), selected.duration_sec);
  } catch (_) {
    if (currentRequest === request) stopSession("Unable to pause audio.");
  }
});
$("hyp-restart").addEventListener("click", startPlayback);
$("hyp-stop").addEventListener("click", () => stopSession());
for (const button of document.querySelectorAll(".hyp-coming")) {
  button.addEventListener("click", () => {
    $("hyp-coming-status").hidden = false;
  });
}
init();
