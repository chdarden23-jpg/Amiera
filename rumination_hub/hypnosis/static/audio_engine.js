/* Standalone Hypnosis Web Audio Engine — Triangle-Wave Synthesis Only (Zero Cross-Tool Coupling) */
export class HypnosisTriangleEngine {
constructor() {
this.ctx = null;
this.masterGain = null;
this.bedGain = null;
this.filterNode = null;
this.phoneShelf = null;
this.nodes = [];
this.isPlaying = false;
this.isPaused = false;
this.outputProfile = "headphones"; // "headphones" | "phone"
}

_ensureContext() {
if (!this.ctx) {
const AudioCtx = window.AudioContext || window.webkitAudioContext;
this.ctx = new AudioCtx();
}
if (this.ctx.state === "suspended") {
this.ctx.resume();
}
}

start(profile, { bedVolume = 0.45, toneDepth = 0.55, outputProfile = "headphones" } = {}) {
this.stop();
this._ensureContext();
this.outputProfile = outputProfile;

const now = this.ctx.currentTime;
const carrier = Number(profile.carrier_hz || 174);
const modHz = Number(profile.modulation_hz || 6.0);
const subRatio = Number(profile.sub_harmonic_ratio || 0.5);
const lpfHz = Number(profile.lowpass_hz || 850);
const lpfQ = Number(profile.lowpass_q || 0.7);
const breathHz = Number(profile.breath_lfo_hz || 0.1);

this.masterGain = this.ctx.createGain();
this.masterGain.gain.setValueAtTime(0.0001, now);
this.masterGain.gain.exponentialRampToValueAtTime(0.85, now + 1.8);
this.masterGain.connect(this.ctx.destination);

this.filterNode = this.ctx.createBiquadFilter();
this.filterNode.type = "lowpass";
this.filterNode.frequency.setValueAtTime(lpfHz, now);
this.filterNode.Q.setValueAtTime(lpfQ, now);

this.phoneShelf = this.ctx.createBiquadFilter();
this.phoneShelf.type = "lowshelf";
this.phoneShelf.frequency.setValueAtTime(profile.phone_shelf_hz || 320, now);
this.phoneShelf.gain.setValueAtTime(
outputProfile === "phone" ? (profile.phone_shelf_boost_db || 2.5) : 0,
now
);

this.bedGain = this.ctx.createGain();
this.bedGain.gain.setValueAtTime(bedVolume, now);

this.filterNode.connect(this.phoneShelf);
this.phoneShelf.connect(this.bedGain);
this.bedGain.connect(this.masterGain);

const subOsc = this.ctx.createOscillator();
subOsc.type = "triangle";
subOsc.frequency.setValueAtTime(carrier * subRatio, now);
const subGain = this.ctx.createGain();
subGain.gain.setValueAtTime(outputProfile === "phone" ? 0.12 : 0.24 * toneDepth, now);
subOsc.connect(subGain);
subGain.connect(this.filterNode);
subOsc.start(now);
this.nodes.push(subOsc, subGain);

if (outputProfile === "headphones") {
const oscL = this.ctx.createOscillator();
const oscR = this.ctx.createOscillator();
oscL.type = "triangle";
oscR.type = "triangle";
oscL.frequency.setValueAtTime(carrier - modHz / 2, now);
oscR.frequency.setValueAtTime(carrier + modHz / 2, now);

const panL = this.ctx.createStereoPanner();
const panR = this.ctx.createStereoPanner();
panL.pan.setValueAtTime(-0.65, now);
panR.pan.setValueAtTime(0.65, now);

const gainPair = this.ctx.createGain();
gainPair.gain.setValueAtTime(0.32 * (0.5 + toneDepth * 0.5), now);

oscL.connect(panL);
oscR.connect(panR);
panL.connect(gainPair);
panR.connect(gainPair);
gainPair.connect(this.filterNode);

oscL.start(now);
oscR.start(now);
this.nodes.push(oscL, oscR, panL, panR, gainPair);
} else {
const oscMono = this.ctx.createOscillator();
oscMono.type = "triangle";
oscMono.frequency.setValueAtTime(carrier, now);

const ampGain = this.ctx.createGain();
ampGain.gain.setValueAtTime(0.28, now);

const isoLfo = this.ctx.createOscillator();
isoLfo.type = "triangle";
isoLfo.frequency.setValueAtTime(modHz, now);
const isoDepth = this.ctx.createGain();
isoDepth.gain.setValueAtTime(0.14 * toneDepth, now);

isoLfo.connect(isoDepth);
isoDepth.connect(ampGain.gain);
oscMono.connect(ampGain);
ampGain.connect(this.filterNode);

oscMono.start(now);
isoLfo.start(now);
this.nodes.push(oscMono, ampGain, isoLfo, isoDepth);
}

const breathLfo = this.ctx.createOscillator();
breathLfo.type = "sine";
breathLfo.frequency.setValueAtTime(breathHz, now);
const breathDepth = this.ctx.createGain();
breathDepth.gain.setValueAtTime(0.08 * toneDepth, now);
breathLfo.connect(breathDepth);
breathDepth.connect(this.bedGain.gain);
breathLfo.start(now);
this.nodes.push(breathLfo, breathDepth);

this.isPlaying = true;
this.isPaused = false;
}

setBedVolume(vol) {
if (this.bedGain && this.ctx) {
this.bedGain.gain.setTargetAtTime(Math.max(0.0001, Math.min(1, vol)), this.ctx.currentTime, 0.08);
}
}

pause() {
if (this.ctx && this.isPlaying && !this.isPaused) {
this.ctx.suspend();
this.isPaused = true;
}
}

resume() {
if (this.ctx && this.isPlaying && this.isPaused) {
this.ctx.resume();
this.isPaused = false;
}
}

stop() {
const ctx = this.ctx;
if (ctx && this.masterGain) {
try {
const now = ctx.currentTime;
this.masterGain.gain.cancelScheduledValues(now);
this.masterGain.gain.setValueAtTime(Math.max(0.0001, this.masterGain.gain.value), now);
this.masterGain.gain.exponentialRampToValueAtTime(0.0001, now + 0.25);
} catch {}
}
this.nodes.forEach((n) => {
try {
if (typeof n.stop === "function") n.stop();
if (typeof n.disconnect === "function") n.disconnect();
} catch {}
});
this.nodes = [];
this.isPlaying = false;
this.isPaused = false;
}
}
