import { AneiraHypnosisAudio } from "/static/js/aneira_hypnosis_audio.js";

const $ = (id) => document.getElementById(id);
let audio;
let selected;
let timer;
let request = 0;

function formatTime(seconds) {
  const minutes = Math.floor(seconds / 60);
  return `${String(minutes).padStart(2, "0")}:${String(seconds % 60).padStart(2, "0")}`;
}

function stopSession(message = "Stopped.") {
  request++;
  if (audio) audio.stop();
  clearInterval(timer);
  timer = null;
  $("hyp-pulse").classList.remove("playing");
  $("hyp-status").textContent = message;
}

function selectTrack(track) {
  stopSession(`${track.title} ready. ${track.framing}`);
  selected = track;
  $("hyp-timer").textContent = `00:00 / ${formatTime(track.duration_sec)}`;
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
    for (const track of tracks) {
      const button = document.createElement("button");
      button.type = "button";
      button.className = "track-btn";
      button.dataset.trackId = track.track_id;
      button.textContent = track.title;
      button.addEventListener("click", () => selectTrack(track));
      $("hyp-track-list").appendChild(button);
    }
    if (tracks.length) {
      selectTrack(tracks[0]);
      $("hyp-play").disabled = false;
    } else {
      $("hyp-status").textContent = "No tracks available.";
    }
  } catch (_) {
    $("hyp-status").textContent = "Unable to load tracks. Please try again later.";
  }
}

$("hyp-play").addEventListener("click", async () => {
  if (!selected || !audio) return;
  stopSession("Starting…");
  const currentRequest = request;
  const track = selected;
  try {
    const started = await audio.startTrack(track.track_id);
    if (!started || currentRequest !== request) return;
    const start = performance.now();
    $("hyp-status").textContent = `Playing: ${track.title}`;
    $("hyp-pulse").classList.add("playing");
    $("hyp-timer").textContent = `00:00 / ${formatTime(track.duration_sec)}`;
    timer = setInterval(() => {
      const elapsed = Math.min(track.duration_sec, Math.floor((performance.now() - start) / 1000));
      $("hyp-timer").textContent = `${formatTime(elapsed)} / ${formatTime(track.duration_sec)}`;
      if (elapsed >= track.duration_sec) stopSession("Session complete.");
    }, 250);
  } catch (_) {
    if (currentRequest === request) stopSession("Unable to start audio.");
  }
});
$("hyp-stop").addEventListener("click", () => stopSession());
init();
