import assert from "node:assert/strict";
import { AneiraCognitiveShuffleAudio } from "../static/js/aneira_cognitive_shuffle_audio.js";

class Param {
  setValueAtTime(value) { this.value = value; }
  exponentialRampToValueAtTime(value) { this.ramp = value; }
  setTargetAtTime(value) { this.target = value; }
  cancelScheduledValues() {}
}
class Node {
  constructor() { this.gain = new Param(); this.frequency = new Param(); this.connections = []; }
  connect(...args) { this.connections.push(args); }
  start() { this.started = true; }
  stop() { this.stopped = true; }
  disconnect() {}
}
class Context {
  constructor() { this.sampleRate = 100; this.currentTime = 0; this.destination = new Node(); this.oscillators = []; }
  createGain() { return new Node(); }
  createBufferSource() { return new Node(); }
  createOscillator() { const node = new Node(); this.oscillators.push(node); return node; }
  createChannelMerger() { return new Node(); }
  createBuffer(channels, length) { return { getChannelData: () => new Float32Array(length) }; }
}
globalThis.window = { AudioContext: Context };

for (const slope of ["pink", "brown"]) {
  const audio = new AneiraCognitiveShuffleAudio({
    slope, bedGain: 1.7, stereoBeatEnabled: true, beatWaveform: "triangle",
    carrierHz: 210, beatOffsetHz: 4.5, beatGain: 1.3,
  });
  await audio.start();
  assert.equal(audio.slope, slope);
  assert.equal(audio.bedGain.gain.value, 1.7);
  assert.equal(audio.beatGain.gain.value, 1.3);
  assert.equal(audio.leftOsc.frequency.value, 210);
  assert.equal(audio.rightOsc.frequency.value, 214.5);
  assert.equal(audio.leftOsc.type, "triangle");
  assert.equal(audio.rightOsc.type, "triangle");
  assert.equal(audio.leftOsc.connections[0][2], 0);
  assert.equal(audio.rightOsc.connections[0][2], 1);
  audio.setBedGain(2.1);
  audio.setBeatGain(2.2);
  assert.equal(audio.bedGain.gain.target, 2.1);
  assert.equal(audio.beatGain.gain.target, 2.2);
  const source = audio.noiseSource;
  audio.stop();
  await new Promise(resolve => setTimeout(resolve, 260));
  assert.equal(source.stopped, true);
}
const defaultAudio = new AneiraCognitiveShuffleAudio();
await defaultAudio.start();
assert.equal(defaultAudio.ctx.oscillators.length, 0);
defaultAudio.stop();
