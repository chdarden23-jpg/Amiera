import { AneiraHypnosisAudio } from "/static/js/aneira_hypnosis_audio.js";

const $ = (id) => document.getElementById(id);
let audio;
let selected;
let timer;
let narrationTimer = null;
let narrationStarted = false;
const NARRATION_LEAD_IN_MS = 7000;
let request = 0;
let start = 0;
let elapsedMs = 0;
let playing = false;
let paused = false;
const narrationFiles={
  down_regulation:"hypnosis_t1_nervous_system.m4a",
  trauma_bond_unwinding:"hypnosis_t2_trauma_bond.m4a",
  deep_restorative_focus:"hypnosis_t3_deep_rest.m4a",
  reclaim_your_control:"hypnosis_t4_reclaim_your_control.m4a"
};
const narration=$("hyp-narration");
function playNarration(position=0) {
  if(!selected || !narration.src) return;
  try { if(Math.abs(narration.currentTime-position)>.2) narration.currentTime=position; }
  catch (_) {}
  void narration.play().catch(()=>{ $("hyp-status").textContent="Playing acoustic session; narration unavailable."; });
}

function cancelPendingNarration() {
  if (narrationTimer !== null) clearTimeout(narrationTimer);
  narrationTimer = null;
}

// Schedule words against the existing active-session clock. Acoustics
// start immediately and retain their original synthesized signal and gain.
// Paused time is not counted toward the seven-second acoustic-only lead-in.
function scheduleNarration() {
  cancelPendingNarration();
  const currentRequest = request;
  const track = selected;
  const attempt = () => {
    narrationTimer = null;
    if (currentRequest !== request || !playing || paused || selected !== track) return;
    const activeMs = performance.now() - start;
    if (activeMs < NARRATION_LEAD_IN_MS) {
      narrationTimer = setTimeout(attempt, NARRATION_LEAD_IN_MS - activeMs);
      return;
    }
    const position = narrationStarted ? Math.max(0, (activeMs - NARRATION_LEAD_IN_MS) / 1000) : 0;
    narrationStarted = true;
    playNarration(position);
  };
  narrationTimer = setTimeout(attempt, Math.max(0, NARRATION_LEAD_IN_MS - (performance.now() - start)));
}

function expandFocus() {
  if(!selected) return;
  const button=document.querySelector('.track-btn[data-track-id="'+selected.track_id+'"]');
  if(!button) return;
  const banner=$("hyp-focus-banner");
  const side=["one","two","three","four","five"].find(name=>button.classList.contains("hyp-card-"+name))||"one";
  banner.className="from-"+side;
  banner.querySelector("span").textContent=button.getAttribute("aria-label")||selected.title;
  banner.hidden=false;
  $("hyp-track-list").inert=true;
  $("hypnosis-tool").classList.add("hyp-focus-active");
}
function collapseFocus() {
  $("hyp-focus-banner").hidden=true;
  $("hyp-track-list").inert=false;
  $("hypnosis-tool").classList.remove("hyp-focus-active");
}
$("hyp-focus-banner").addEventListener("click",collapseFocus);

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
  cancelPendingNarration();
  narrationStarted = false;
  narration.pause();
  try { narration.currentTime=0; } catch (_) {}
  if (audio) {
    audio.stop();
    if (audio.ctx?.state === "suspended") void audio.ctx.resume().catch(() => {});
  }
  clearInterval(timer);
  timer = null;
  playing = paused = false;
  $("hyp-pulse").classList.remove("playing");
  $("hyp-portal-glow").classList.remove("playing");
  $("hyp-status").textContent = message;
}

function selectTrack(track) {
  stopSession(`${track.title} ready. ${track.framing}`);
  selected = track;
  narration.src="/rumination-hub/hypnosis/static/narration/"+narrationFiles[track.track_id];
  narration.load();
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
    audio = new AneiraHypnosisAudio(Object.fromEntries(tracks.map((track) => [track.track_id, track])));
    for (const button of document.querySelectorAll(".track-btn")) {
      const track = tracks.find((entry) => entry.track_id === button.dataset.trackId);
      if (!track) continue;
      button.disabled = false;
      button.addEventListener("click", () => { selectTrack(track); expandFocus(); });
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
    if (elapsed >= track.duration_sec) { stopSession("Session complete."); collapseFocus(); }
  }, 250);
}

async function startPlayback() {
  if (!selected || !audio) return;
  stopSession("Starting…");
  const currentRequest = request;
  const track = selected;
  elapsedMs = 0;
  try {
    const starting=audio.startTrack(track.track_id);
    const started = await starting;
    if (!started || currentRequest !== request) return;
    $("hyp-status").textContent = `Playing: ${track.title}`;
    $("hyp-coming-status").hidden = true;
    $("hyp-pulse").classList.add("playing");
    $("hyp-portal-glow").classList.add("playing");
    expandFocus();
    playing = true;
    renderProgress(0, track.duration_sec);
    startClock(track);
    scheduleNarration();
  } catch (_) {
    if (currentRequest === request) stopSession("Unable to start audio.");
  }
}

$("hyp-play").addEventListener("click", async () => {
  if (!audio || playing) return;
  if (!paused) return void startPlayback();
  const currentRequest = request;
  try {
    await audio.ctx.resume();
    if (currentRequest !== request) return;
    paused = false;
    playing = true;
    $("hyp-pulse").classList.add("playing");
    $("hyp-portal-glow").classList.add("playing");
    $("hyp-status").textContent = `Playing: ${selected.title}`;
    startClock(selected);
    scheduleNarration();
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
  cancelPendingNarration();
  try {
    narration.pause();
    await audio.ctx.suspend();
    if (currentRequest !== request) return;
    $("hyp-pulse").classList.remove("playing");
  $("hyp-portal-glow").classList.remove("playing");
    $("hyp-status").textContent = "Paused.";
    renderProgress(Math.floor(elapsedMs / 1000), selected.duration_sec);
  } catch (_) {
    if (currentRequest === request) stopSession("Unable to pause audio.");
  }
});
$("hyp-restart").addEventListener("click", startPlayback);
$("hyp-stop").addEventListener("click", () => {stopSession(); collapseFocus();});
for (const button of document.querySelectorAll(".hyp-coming")) {
  button.addEventListener("click", () => {
    $("hyp-coming-status").hidden = false;
  });
}
init();
