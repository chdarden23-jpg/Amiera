import { HypnosisTriangleEngine } from "./audio_engine.js";

const engine = new HypnosisTriangleEngine();
let tracks = [];
let selectedTrack = null;
let timerId = null;
let elapsedSec = 0;
let totalSec = 720;

const $ = (id) => document.getElementById(id);

function formatTime(s) {
const m = Math.floor(s / 60);
const r = Math.floor(s % 60);
return `${String(m).padStart(2, "0")}:${String(r).padStart(2, "0")}`;
}

function renderTracks() {
const wrap = $("hyp-track-list");
wrap.innerHTML = "";
tracks.forEach((t) => {
const btn = document.createElement("button");
btn.className = "track-btn" + (selectedTrack && selectedTrack.id === t.id ? " active" : "");
btn.innerHTML = `<strong>${t.index}. ${t.title}</strong><br><small>${t.acoustic_profile.carrier_hz} Hz · ${t.acoustic_profile.modulation_hz} Hz mod</small>`;
btn.addEventListener("click", () => {
selectedTrack = t;
$("hyp-duration").value = String(t.default_duration_min);
renderTracks();
$("hyp-status").textContent = `${t.title} ready (${t.target_state}).`;
});
wrap.appendChild(btn);
});
}

function updateBeat() {
if (!selectedTrack) return;
const ratio = elapsedSec / Math.max(1, totalSec);
let current = selectedTrack.script_beats[0];
for (const b of selectedTrack.script_beats) {
if (ratio >= b.start_ratio) current = b;
}
$("hyp-beat-display").textContent = current.text || "Silent restorative wave…";
$("hyp-timer").textContent = `${formatTime(elapsedSec)} / ${formatTime(totalSec)}`;
}

function stopSession() {
engine.stop();
if (timerId) clearInterval(timerId);
timerId = null;
elapsedSec = 0;
$("hyp-status").textContent = "Stopped.";
updateBeat();
}

async function init() {
const res = await fetch("/rumination-hub/hypnosis/api/tracks");
const data = await res.json();
tracks = data.tracks || [];
selectedTrack = tracks[0] || null;
renderTracks();

$("hyp-play").addEventListener("click", () => {
if (!selectedTrack) return;
if (engine.isPaused) {
engine.resume();
$("hyp-status").textContent = `Playing: ${selectedTrack.title}`;
return;
}
totalSec = Math.max(1, Number($("hyp-duration").value || selectedTrack.default_duration_min)) * 60;
elapsedSec = 0;
engine.start(selectedTrack.acoustic_profile, {
bedVolume: Number($("hyp-bed-vol").value),
toneDepth: Number($("hyp-tone-depth").value),
outputProfile: $("hyp-output-profile").value,
});
if (timerId) clearInterval(timerId);
timerId = setInterval(() => {
if (engine.isPaused) return;
elapsedSec += 1;
updateBeat();
if (elapsedSec >= totalSec) stopSession();
}, 1000);
updateBeat();
$("hyp-status").textContent = `Playing: ${selectedTrack.title}`;
});

$("hyp-pause").addEventListener("click", () => {
engine.pause();
$("hyp-status").textContent = "Paused.";
});
$("hyp-restart").addEventListener("click", () => {
stopSession();
$("hyp-play").click();
});
$("hyp-stop").addEventListener("click", stopSession);
$("hyp-bed-vol").addEventListener("input", (e) => engine.setBedVolume(Number(e.target.value)));
}

init();
