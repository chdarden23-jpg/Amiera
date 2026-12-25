'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

class Param {
  constructor() { this.events = []; }
  setValueAtTime(value, time) { this.events.push(['set', value, time]); }
  linearRampToValueAtTime(value, time) { this.events.push(['ramp', value, time]); }
  cancelScheduledValues(time) { this.events.push(['cancel', time]); }
}
class Node {
  constructor() { this.gain = new Param(); this.frequency = new Param(); this.connections = []; }
  connect(...args) { this.connections.push(args); }
  disconnect() { this.disconnected = true; }
  start(time) { this.started = time; }
  stop(time) { this.stopped = time; }
}
class AudioContext {
  constructor() { this.currentTime = 10; this.state = 'running'; this.destination = {}; }
  createGain() { return new Node(); }
  createOscillator() { return new Node(); }
  createChannelMerger(channels) { this.channels = channels; return new Node(); }
}

async function main() {
  const source = fs.readFileSync(path.join(__dirname, '../static/js/aneira_hypnosis_audio.js'), 'utf8');
  const Audio = vm.runInNewContext(source.replace('export class', 'class') + '\nAneiraHypnosisAudio', {
    window: { AudioContext },
  });
  const spec = { waveform: 'triangle', carrier_hz: 174, stereo_offset_hz: 5.5,
    mod_hz: 6, mod_depth: 0.45, peak_gain: 0.22 };
  const player = new Audio({ track: spec });
  await assert.rejects(player.startTrack('unknown'), /Unknown hypnosis track/);
  assert.equal(await player.startTrack('track'), true);
  const session = player.session;
  assert.equal(player.ctx.channels, 2);
  assert.equal(session.left.type, 'triangle');
  assert.equal(session.right.type, 'triangle');
  assert.equal(session.left.frequency.events[0][1], 174);
  assert.equal(session.right.frequency.events[0][1], 179.5);
  assert.equal(session.lfo.frequency.events[0][1], 6);
  assert.equal(session.modBus.gain.events[0][1], 1 - 0.45 / 2);
  assert.equal(session.lfoGain.gain.events[0][1], 0.45 / 2);
  assert.equal(session.left.connections[0][2], 0);
  assert.equal(session.right.connections[0][2], 1);
  assert.equal(session.lfoGain.connections[0][0], session.modBus.gain);
  assert.equal(session.master.gain.events[1][1], spec.peak_gain);
  player.ctx.currentTime = 10.1;
  player.stop();
  assert.equal(session.left.stopped, 10.35);
  assert.equal(session.master.gain.events.at(-1)[1], 0);
  session.lfo.onended();
  assert.ok(session.master.disconnected);

  player.ctx.state = 'suspended';
  let resume;
  player.ctx.resume = () => new Promise(resolve => { resume = resolve; });
  const pending = player.startTrack('track');
  player.stop();
  resume();
  assert.equal(await pending, false);
  assert.equal(player.session, null);
}
main().catch(error => { console.error(error); process.exitCode = 1; });
