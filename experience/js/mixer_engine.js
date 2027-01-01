function createNoiseBuffer(ctx, color, seconds = 4) {
  const length = Math.floor(ctx.sampleRate * seconds);
  const buffer = ctx.createBuffer(1, length, ctx.sampleRate);
  const out = buffer.getChannelData(0);
  if (color === "brown") {
    let last = 0.0;
    for (let i = 0; i < length; i++) {
      const white = Math.random() * 2 - 1;
      out[i] = (last + 0.02 * white) / 1.02; last = out[i]; out[i] *= 3.2;
    }
  } else if (color === "pink") {
    let b0 = 0, b1 = 0, b2 = 0, b3 = 0, b4 = 0, b5 = 0, b6 = 0;
    for (let i = 0; i < length; i++) {
      const white = Math.random() * 2 - 1;
      b0 = 0.99886 * b0 + white * 0.0555179; b1 = 0.99332 * b1 + white * 0.0750759;
      b2 = 0.96900 * b2 + white * 0.1538520; b3 = 0.86650 * b3 + white * 0.3104856;
      b4 = 0.55000 * b4 + white * 0.5329522; b5 = -0.7616 * b5 - white * 0.0168980;
      out[i] = (b0 + b1 + b2 + b3 + b4 + b5 + b6 + white * 0.5362) * 0.05;
      b6 = white * 0.115926;
    }
  } else if (color === "green") {
    let lp = 0, hp = 0;
    for (let i = 0; i < length; i++) {
      const white = Math.random() * 2 - 1;
      lp += 0.08 * (white - lp);
      hp = 0.985 * (hp + lp - (out[i - 1] || 0));
      out[i] = Math.max(-1, Math.min(1, hp * 1.4));
    }
  }
  return buffer;
}
class MixerChannelNode {
  constructor(index) {
    this.index = index; this.channelId = `CH-${index + 1}`;
    this.config = {
      channel_index: index, channel_id: this.channelId,
      primary_stem_id: null, secondary_stem_id: null, crossfade_balance: 0.0,
      volume: 0.5, muted: false, masking_enabled: false,
      noise_color: "none", noise_level: 0.0, loop_seamless: true, crossfade_ms: 2000,
      warmth: { enabled: false, cutoff_hz: 3200, warmth_depth: 0.35 },
      effects: { enabled: false, stereo_drift_hz: 0.04, stereo_drift_depth: 0.2 },
    };
    this.revision = 0; this.isPlaying = false;
    this._primaryEl = null; this._secondaryEl = null; this._gain = null;
    this._primaryGain = null; this._secondaryGain = null; this._warmthFilter = null;
    this._panner = null; this._noiseSrc = null; this._noiseGain = null;
  }
  _ensureGraph(ctx, masterGain) {
    if (this._gain) return;
    this._gain = ctx.createGain(); this._primaryGain = ctx.createGain(); this._secondaryGain = ctx.createGain();
    this._warmthFilter = ctx.createBiquadFilter(); this._warmthFilter.type = "lowpass"; this._warmthFilter.frequency.value = 20000;
    this._noiseGain = ctx.createGain(); this._noiseGain.gain.value = 0;
    this._primaryGain.connect(this._warmthFilter); this._secondaryGain.connect(this._warmthFilter); this._noiseGain.connect(this._warmthFilter);
    if (typeof ctx.createStereoPanner === "function") {
      this._panner = ctx.createStereoPanner(); this._warmthFilter.connect(this._panner); this._panner.connect(this._gain);
    } else { this._warmthFilter.connect(this._gain); }
    this._gain.connect(masterGain); this.applyParams(ctx);
  }
  applyParams(ctx) {
    if (!this._gain) return;
    const now = ctx.currentTime;
    this._gain.gain.setTargetAtTime(this.config.muted ? 0 : this.config.volume, now, 0.04);
    const bal = Math.max(0, Math.min(1, this.config.crossfade_balance));
    this._primaryGain.gain.setTargetAtTime(Math.cos(bal * Math.PI * 0.5), now, 0.05);
    this._secondaryGain.gain.setTargetAtTime(Math.sin(bal * Math.PI * 0.5), now, 0.05);
    this._warmthFilter.frequency.setTargetAtTime(this.config.warmth.enabled ? this.config.warmth.cutoff_hz : 20000, now, 0.08);
    this._noiseGain.gain.setTargetAtTime(this.config.noise_color === "none" ? 0 : this.config.noise_level, now, 0.06);
  }
  async setStemUrl(ctx, masterGain, slotKind, url) {
    this._ensureGraph(ctx, masterGain);
    const key = slotKind === "secondary" ? "_secondaryEl" : "_primaryEl";
    const gainNode = slotKind === "secondary" ? this._secondaryGain : this._primaryGain;
    if (!url) {
      if (this[key]) { this[key].pause(); this[key].removeAttribute("src"); this[key].load(); }
      return { status: "UNCONNECTED_OWNER_SLOT" };
    }
    if (!this[key]) {
      const el = new Audio(); el.crossOrigin = "anonymous"; el.loop = this.config.loop_seamless; el.preload = "none";
      ctx.createMediaElementSource(el).connect(gainNode); this[key] = el;
    }
    this[key].src = url; this[key].loop = this.config.loop_seamless;
    if (this.isPlaying) await this[key].play();
    this.revision += 1; return { status: "CONNECTED" };
  }
  updateNoise(ctx, masterGain, color, level) {
    this.config.noise_color = color; this.config.noise_level = Math.max(0, Math.min(1, level)); this.revision += 1;
    if (!ctx) return;
    this._ensureGraph(ctx, masterGain);
    if (this._noiseSrc) { try { this._noiseSrc.stop(); } catch {} this._noiseSrc.disconnect(); this._noiseSrc = null; }
    if (color !== "none" && this.isPlaying) {
      const src = ctx.createBufferSource(); src.buffer = createNoiseBuffer(ctx, color, 4); src.loop = true;
      src.connect(this._noiseGain); src.start(); this._noiseSrc = src;
    }
    this.applyParams(ctx);
  }
  async start(ctx, masterGain) {
    this._ensureGraph(ctx, masterGain); this.isPlaying = true;
    if (this._primaryEl && this._primaryEl.src) await this._primaryEl.play().catch(() => {});
    if (this._secondaryEl && this._secondaryEl.src) await this._secondaryEl.play().catch(() => {});
    if (this.config.noise_color !== "none" && !this._noiseSrc) this.updateNoise(ctx, masterGain, this.config.noise_color, this.config.noise_level);
  }
  stop() {
    this.isPlaying = false;
    if (this._primaryEl) this._primaryEl.pause();
    if (this._secondaryEl) this._secondaryEl.pause();
    if (this._noiseSrc) { try { this._noiseSrc.stop(); } catch {} this._noiseSrc.disconnect(); this._noiseSrc = null; }
  }
}
export class PersonalSoundMixerEngine {
  constructor() {
    this.ctx = null; this.masterGain = null; this.masterVolume = 0.75;
    this.channels = [0, 1, 2, 3].map((i) => new MixerChannelNode(i));
  }
  _ensureContext() {
    if (!this.ctx) {
      const AudioCtx = globalThis.AudioContext || globalThis.webkitAudioContext;
      if (!AudioCtx) throw new Error("Web Audio API is unavailable in this browser.");
      this.ctx = new AudioCtx(); this.masterGain = this.ctx.createGain();
      this.masterGain.gain.value = this.masterVolume; this.masterGain.connect(this.ctx.destination);
    }
    if (this.ctx.state === "suspended") this.ctx.resume().catch(() => {});
  }
  setMasterVolume(vol) {
    this.masterVolume = Math.max(0, Math.min(1, Number(vol)));
    if (this.masterGain && this.ctx) this.masterGain.gain.setTargetAtTime(this.masterVolume, this.ctx.currentTime, 0.04);
  }
  setChannelVolume(index, vol) {
    const ch = this.channels[index]; ch.config.volume = Math.max(0, Math.min(1, Number(vol))); ch.revision += 1;
    if (this.ctx) ch.applyParams(this.ctx);
  }
  setChannelMuted(index, muted) {
    const ch = this.channels[index]; ch.config.muted = Boolean(muted); ch.revision += 1;
    if (this.ctx) ch.applyParams(this.ctx);
  }
  setChannelNoise(index, color, level) {
    if (color !== "none") this._ensureContext();
    this.channels[index].updateNoise(this.ctx, this.masterGain, color, level);
  }
  async setChannelStem(index, slotKind, stemId, r2Url) {
    const ch = this.channels[index];
    if (slotKind === "secondary") ch.config.secondary_stem_id = stemId; else ch.config.primary_stem_id = stemId;
    ch.revision += 1;
    if (!r2Url) { if (this.ctx) await ch.setStemUrl(this.ctx,this.masterGain,slotKind,null); return { status: "UNCONNECTED_OWNER_SLOT" }; }
    this._ensureContext(); return ch.setStemUrl(this.ctx, this.masterGain, slotKind, r2Url);
  }
  async startChannel(index) { this._ensureContext(); await this.channels[index].start(this.ctx, this.masterGain); }
  stopChannel(index) { this.channels[index].stop(); }
  exportSnapshot() { return { master_volume: this.masterVolume, channels: this.channels.map((c) => structuredClone(c.config)) }; }
  restoreSnapshot(snapshot) {
    if (typeof snapshot.master_volume === "number") this.setMasterVolume(snapshot.master_volume);
    for (const cfg of snapshot.channels || []) {
      const ch = this.channels[cfg.channel_index]; if (!ch) continue;
      ch.config = structuredClone(cfg); ch.revision += 1; if (this.ctx) ch.applyParams(this.ctx);
    }
  }
  dispose() {
    for (const ch of this.channels) ch.stop();
    if (this.ctx && typeof this.ctx.close === "function") this.ctx.close().catch(() => {});
    this.ctx = null; this.masterGain = null;
  }
}
