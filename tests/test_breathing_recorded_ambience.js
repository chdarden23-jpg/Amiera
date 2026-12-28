'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

async function main() {
 const sources = [], timers = [], notices = [];
 let resolveDownload;
 const context = {
  currentTime: 0,
  createGain() {
   return {
    gain: {value: 0, setValueAtTime() {}, setValueCurveAtTime() {}},
    connect(destination) {return destination;},
    disconnect() {}
   };
  },
  createBufferSource() {
   const source = {
    starts: [], stops: [],
    connect(destination) {return destination;},
    start(time) {this.starts.push(time);},
    stop(time) {this.stops.push(time);},
    disconnect() {}
   };
   sources.push(source);
   return source;
  },
  async decodeAudioData() {return {duration: 60};}
 };
 const audio = {
  ctx: context, ambientBus: {}, isRunning: true, generation: 1,
  soundscapeId: 'forest_wood', layers: new Set(), currentLayer: null,
  startLayer() {this.nativeStarted = true;},
  activateLayer(layer) {this.currentLayer = layer;},
  disposeLayer(layer) {layer.disposed = true;this.layers.delete(layer);}
 };
 const sandbox = {
  audio, Math, Float32Array, notice: message => notices.push(message),
  fetch: () => new Promise(resolve => {resolveDownload = resolve;}),
  setTimeout(callback) {timers.push(callback);return callback;},
  clearTimeout() {}
 };
 const code = fs.readFileSync(path.join(__dirname, '../breathing_recorded_ambience.js'), 'utf8');
 vm.runInNewContext(code, sandbox);

 audio.startLayer();
 const ready = audio.recordedReady;
 resolveDownload({ok: true, arrayBuffer: async () => new ArrayBuffer(1)});
 assert.equal(await ready, true, 'recorded ambience must activate after decoding');
 assert.equal(audio.currentLayer.id, 'forest_wood');
 assert.deepEqual(sources.map(source => source.starts), [[0.03], [58.03]]);
 for (let boundary = 1; boundary <= 3; boundary++) {
  context.currentTime = 58.03 * boundary;
  const timer = timers.shift();
  assert.ok(timer, 'next overlap must be scheduled');
  timer();
  assert.equal(sources.length, boundary + 2, 'one new source per boundary');
  assert.ok(sources.every(source => source.starts.length === 1), 'each source starts exactly once');
  assert.ok(Math.abs(sources.at(-1).starts[0] - (0.03 + 58 * (boundary + 1))) < 1e-8);
 }
 assert.deepEqual(notices, []);

 audio.soundscapeId = 'hearth_drum';
 audio.startLayer();
 const cancelled = audio.recordedReady;
 const pendingLayer = [...audio.layers].find(layer => layer.id === 'hearth_drum');
 audio.soundscapeId = 'warm_brown';
 audio.startLayer();
 resolveDownload({ok: true, arrayBuffer: async () => new ArrayBuffer(1)});
 assert.equal(await cancelled, false, 'superseded downloads must not start');
 assert.equal(pendingLayer.disposed, true);
 assert.equal(audio.nativeStarted, true);
 console.log('PASS: recorded ambience starts, reuses overlap sources, and cancels stale downloads');
}
main().catch(error => {console.error(error);process.exitCode = 1;});
