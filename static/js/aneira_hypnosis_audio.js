export class AneiraHypnosisAudio {
  constructor(tracks) {
    this.tracks = tracks;
    this.ctx = null;
    this.session = null;
    this.generation = 0;
  }

  async startTrack(trackId) {
    const spec = this.tracks[trackId];
    if (!spec) throw new Error(`Unknown hypnosis track: ${trackId}`);
    this.stop();
    const generation = this.generation;
    const AudioCtx = window.AudioContext || window.webkitAudioContext;
    this.ctx = this.ctx || new AudioCtx();
    if (this.ctx.state === "suspended") await this.ctx.resume();
    if (generation !== this.generation) return false;

    const now = this.ctx.currentTime;
    const master = this.ctx.createGain();
    master.gain.setValueAtTime(0, now);
    master.gain.linearRampToValueAtTime(spec.peak_gain, now + 0.45);
    master.connect(this.ctx.destination);

    const modBus = this.ctx.createGain();
    modBus.gain.setValueAtTime(1 - spec.mod_depth * 0.5, now);
    modBus.connect(master);
    const lfo = this.ctx.createOscillator();
    lfo.type = "sine";
    lfo.frequency.setValueAtTime(spec.mod_hz, now);
    const lfoGain = this.ctx.createGain();
    lfoGain.gain.setValueAtTime(spec.mod_depth * 0.5, now);
    lfo.connect(lfoGain);
    lfoGain.connect(modBus.gain);

    const merger = this.ctx.createChannelMerger(2);
    const left = this.ctx.createOscillator();
    const right = this.ctx.createOscillator();
    left.type = right.type = spec.waveform;
    left.frequency.setValueAtTime(spec.carrier_hz, now);
    right.frequency.setValueAtTime(spec.carrier_hz + spec.stereo_offset_hz, now);
    left.connect(merger, 0, 0);
    right.connect(merger, 0, 1);
    merger.connect(modBus);
    left.start(now);
    right.start(now);
    lfo.start(now);
    this.session = { master, modBus, lfoGain, merger, left, right, lfo, start: now, peak: spec.peak_gain };
    return true;
  }

  stop() {
    this.generation++;
    const session = this.session;
    this.session = null;
    if (!session) return;
    const now = this.ctx.currentTime;
    const gain = session.master.gain;
    if (typeof gain.cancelAndHoldAtTime === "function") {
      gain.cancelAndHoldAtTime(now);
    } else {
      gain.cancelScheduledValues(now);
      gain.setValueAtTime(session.peak * Math.min(1, (now - session.start) / 0.45), now);
    }
    gain.linearRampToValueAtTime(0, now + 0.25);
    for (const oscillator of [session.left, session.right, session.lfo]) {
      oscillator.stop(now + 0.25);
    }
    session.lfo.onended = () => {
      for (const node of [session.left, session.right, session.lfo, session.lfoGain, session.merger, session.modBus, session.master]) {
        node.disconnect();
      }
    };
  }
}
