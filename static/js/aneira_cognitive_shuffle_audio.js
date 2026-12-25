export class AneiraCognitiveShuffleAudio {
  constructor(options = {}) {
    this.slope = options.slope === "brown" ? "brown" : "pink";
    this.bedGainTarget = typeof options.bedGain === "number" ? options.bedGain : 0.14;
    this.stereoBeatEnabled = Boolean(options.stereoBeatEnabled);
    this.beatWaveform = options.beatWaveform === "triangle" ? "triangle" : "sine";
    this.carrierHz = options.carrierHz ?? 196;
    this.beatOffsetHz = options.beatOffsetHz ?? 3.5;
    this.beatGainTarget = options.beatGain ?? 0.08;

    this.ctx = null;
    this.masterGain = null;
    this.bedGain = null;
    this.beatGain = null;
    this.noiseSource = null;
    this.leftOsc = null;
    this.rightOsc = null;
    this.running = false;
  }

  _buildNoiseBuffer(ctx) {
    const length = ctx.sampleRate * 6;
    const buffer = ctx.createBuffer(1, length, ctx.sampleRate);
    const data = buffer.getChannelData(0);

    let b0 = 0, b1 = 0, b2 = 0, b3 = 0, b4 = 0, b5 = 0, b6 = 0;
    let brown = 0;

    for (let i = 0; i < length; i++) {
      const white = Math.random() * 2 - 1;
      if (this.slope === "brown") {
        brown = (brown + 0.02 * white) / 1.02;
        data[i] = brown * 3.5;
      } else {
        b0 = 0.99886 * b0 + white * 0.0555179;
        b1 = 0.99332 * b1 + white * 0.0750759;
        b2 = 0.96900 * b2 + white * 0.1538520;
        b3 = 0.86650 * b3 + white * 0.3104856;
        b4 = 0.55000 * b4 + white * 0.5329522;
        b5 = -0.7616 * b5 - white * 0.0168980;
        data[i] = (b0 + b1 + b2 + b3 + b4 + b5 + b6 + white * 0.5362) * 0.05;
        b6 = white * 0.115926;
      }
    }
    return buffer;
  }

  async start() {
    if (this.running) return;
    const AudioCtx = window.AudioContext || window.webkitAudioContext;
    this.ctx = this.ctx || new AudioCtx();
    if (this.ctx.state === "suspended") await this.ctx.resume();

    const now = this.ctx.currentTime;
    this.masterGain = this.ctx.createGain();
    this.masterGain.gain.setValueAtTime(0.0001, now);
    this.masterGain.gain.exponentialRampToValueAtTime(1.0, now + 0.35);
    this.masterGain.connect(this.ctx.destination);

    this.bedGain = this.ctx.createGain();
    this.bedGain.gain.setValueAtTime(this.bedGainTarget, now);
    this.noiseSource = this.ctx.createBufferSource();
    this.noiseSource.buffer = this._buildNoiseBuffer(this.ctx);
    this.noiseSource.loop = true;
    this.noiseSource.connect(this.bedGain);
    this.bedGain.connect(this.masterGain);
    this.noiseSource.start(now);

    if (this.stereoBeatEnabled) {
      const merger = this.ctx.createChannelMerger(2);
      this.beatGain = this.ctx.createGain();
      this.beatGain.gain.setValueAtTime(this.beatGainTarget, now);

      this.leftOsc = this.ctx.createOscillator();
      this.rightOsc = this.ctx.createOscillator();
      this.leftOsc.type = this.beatWaveform;
      this.rightOsc.type = this.beatWaveform;
      this.leftOsc.frequency.setValueAtTime(this.carrierHz, now);
      this.rightOsc.frequency.setValueAtTime(this.carrierHz + this.beatOffsetHz, now);

      this.leftOsc.connect(merger, 0, 0);
      this.rightOsc.connect(merger, 0, 1);
      merger.connect(this.beatGain);
      this.beatGain.connect(this.masterGain);

      this.leftOsc.start(now);
      this.rightOsc.start(now);
    }

    this.running = true;
  }

  setBedGain(value) {
    this.bedGainTarget = value;
    if (this.bedGain && this.ctx) {
      this.bedGain.gain.setTargetAtTime(value, this.ctx.currentTime, 0.05);
    }
  }

  setBeatGain(value) {
    this.beatGainTarget = value;
    if (this.beatGain && this.ctx) {
      this.beatGain.gain.setTargetAtTime(value, this.ctx.currentTime, 0.05);
    }
  }

  stop() {
    if (!this.running || !this.ctx) return;
    const now = this.ctx.currentTime;
    try {
      this.masterGain.gain.cancelScheduledValues(now);
      this.masterGain.gain.setValueAtTime(Math.max(0.0001, this.masterGain.gain.value), now);
      this.masterGain.gain.exponentialRampToValueAtTime(0.0001, now + 0.2);
    } catch (_) {}

    const src = this.noiseSource, l = this.leftOsc, r = this.rightOsc;
    setTimeout(() => {
      for (const node of [src, l, r]) {
        if (!node) continue;
        try { node.stop(); node.disconnect(); } catch (_) {}
      }
    }, 240);

    this.noiseSource = null;
    this.leftOsc = null;
    this.rightOsc = null;
    this.bedGain = null;
    this.beatGain = null;
    this.running = false;
  }
}
