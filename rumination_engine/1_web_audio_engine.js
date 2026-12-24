/**
 * ANEIRA Rumination Hub — Web Audio API Synthesis & Psychoacoustic Engine
 * Headphones: 400 Hz dichotic binaural/monaural triangle carriers, 340 Hz HPF.
 * Speaker: missing-fundamental triad, smoothed isochronic amplitude modulation.
 */
export const HARDWARE_PROFILES = Object.freeze({ HEADPHONES: 'headphones', SPEAKER: 'speaker' });
export const MODULATION_MODES = Object.freeze({ BINAURAL: 'binaural', MONAURAL: 'monaural', ISOCHRONIC: 'isochronic' });

export function dbToGain(db) { return Math.pow(10, db / 20); }

export function createTriangleWave(ctx, harmonics = 32, symmetry = 0.5) {
  const d = Math.min(0.95, Math.max(0.05, symmetry));
  const real = new Float32Array(harmonics + 1);
  const imag = new Float32Array(harmonics + 1);
  real[0] = 0;
  imag[0] = 0;
  for (let n = 1; n <= harmonics; n += 1) {
    if (Math.abs(d - 0.5) < 1e-6) {
      if (n % 2 === 1) {
        const sign = ((n - 1) / 2) % 2 === 0 ? 1 : -1;
        imag[n] = (sign * 8) / (Math.PI * Math.PI * n * n);
      } else {
        imag[n] = 0;
      }
      real[n] = 0;
    } else {
      const coeff = (2 * Math.sin(n * Math.PI * d)) / (n * n * Math.PI * Math.PI * d * (1 - d));
      real[n] = 0;
      imag[n] = coeff;
    }
  }
  return ctx.createPeriodicWave(real, imag, { disableNormalization: false });
}

export class RuminationAudioEngine {
  constructor(options = {}) {
    this.options = {
      profile: options.profile || HARDWARE_PROFILES.HEADPHONES,
      modulation: options.modulation || MODULATION_MODES.BINAURAL,
      carrierHz: options.carrierHz ?? 400.0,
      beatHz: options.beatHz ?? 10.0,
      symmetry: options.symmetry ?? 0.5,
      masterGain: options.masterGain ?? 0.65,
      isochronicDepth: options.isochronicDepth ?? 0.55,
      duckDepthDb: options.duckDepthDb ?? -9.5,
      fadeMs: options.fadeMs ?? 180,
    };
    this.ctx = null;
    this.isRunning = false;
    this.isPaused = false;
    this.currentBeatHz = this.options.beatHz;
    this.nodes = {};
    this.oscillators = [];
    this.audioBufferCache = new Map();
    this.activeVoiceSource = null;
    this.generation = 0;
    this.ramp = null;
  }

  async _initContext() {
    if (this.ctx) return;
    const AudioCtx = window.AudioContext || window.webkitAudioContext;
    if (!AudioCtx) throw new Error('Web Audio API is not supported in this browser.');
    this.ctx = new AudioCtx();
    const now = this.ctx.currentTime;
    this.nodes.bedInput = this.ctx.createGain();
    this.nodes.bedInput.gain.setValueAtTime(1.0, now);
    this.nodes.vocalPocketEQ = this.ctx.createBiquadFilter();
    this.nodes.vocalPocketEQ.type = 'peaking';
    this.nodes.vocalPocketEQ.frequency.setValueAtTime(2500, now);
    this.nodes.vocalPocketEQ.Q.setValueAtTime(1.0, now);
    this.nodes.vocalPocketEQ.gain.setValueAtTime(-1.5, now);
    this.nodes.duckGain = this.ctx.createGain();
    this.nodes.duckGain.gain.setValueAtTime(1.0, now);
    this.nodes.interruptGate = this.ctx.createGain();
    this.nodes.interruptGate.gain.setValueAtTime(1.0, now);
    this.nodes.safetyFilter = this.ctx.createBiquadFilter();
    this.nodes.safetyFilter.type = 'highpass';
    this.nodes.safetyFilter.Q.setValueAtTime(Math.SQRT1_2, now);
    this.nodes.safetyFilter.frequency.setValueAtTime(this.options.profile === HARDWARE_PROFILES.HEADPHONES ? 340.0 : 300.0, now);
    this.nodes.airLPF = this.ctx.createBiquadFilter();
    this.nodes.airLPF.type = 'lowpass';
    this.nodes.airLPF.Q.setValueAtTime(Math.SQRT1_2, now);
    this.nodes.airLPF.frequency.setValueAtTime(3600.0, now);
    this.nodes.voiceGain = this.ctx.createGain();
    this.nodes.voiceGain.gain.setValueAtTime(0.95, now);
    this.nodes.fxGain = this.ctx.createGain();
    this.nodes.fxGain.gain.setValueAtTime(0.55, now);
    this.nodes.compressor = this.ctx.createDynamicsCompressor();
    this.nodes.compressor.threshold.setValueAtTime(-12, now);
    this.nodes.compressor.knee.setValueAtTime(12, now);
    this.nodes.compressor.ratio.setValueAtTime(4, now);
    this.nodes.compressor.attack.setValueAtTime(0.005, now);
    this.nodes.compressor.release.setValueAtTime(0.15, now);
    this.nodes.masterGain = this.ctx.createGain();
    this.nodes.masterGain.gain.setValueAtTime(0.0001, now);
    this.nodes.bedInput.connect(this.nodes.vocalPocketEQ).connect(this.nodes.duckGain)
      .connect(this.nodes.interruptGate).connect(this.nodes.safetyFilter)
      .connect(this.nodes.airLPF).connect(this.nodes.compressor);
    this.nodes.voiceGain.connect(this.nodes.compressor);
    this.nodes.fxGain.connect(this.nodes.compressor);
    this.nodes.compressor.connect(this.nodes.masterGain).connect(this.ctx.destination);
  }

  _teardownOscillators() {
    for (const osc of this.oscillators) {
      try { osc.stop(); } catch (_) {}
      try { osc.disconnect(); } catch (_) {}
    }
    this.oscillators = [];
    for (const key of ['isoGain','lfoDepth','panL','panR','oscL','oscR','isoLfo']) {
      if (this.nodes[key]) { try { this.nodes[key].disconnect(); } catch (_) {} delete this.nodes[key]; }
    }
  }

  _buildOscillatorBank() {
    this._teardownOscillators();
    const now = this.ctx.currentTime;
    const wave = createTriangleWave(this.ctx, 32, this.options.symmetry);
    if (this.options.profile === HARDWARE_PROFILES.HEADPHONES) {
      const fBase = Math.max(340.0, this.options.carrierHz);
      const halfBeat = this.currentBeatHz / 2.0;
      const oscL = this.ctx.createOscillator();
      const oscR = this.ctx.createOscillator();
      oscL.setPeriodicWave(wave);
      oscR.setPeriodicWave(wave);
      oscL.frequency.setValueAtTime(fBase - halfBeat, now);
      oscR.frequency.setValueAtTime(fBase + halfBeat, now);
      const gainL = this.ctx.createGain();
      const gainR = this.ctx.createGain();
      gainL.gain.setValueAtTime(0.42, now);
      gainR.gain.setValueAtTime(0.42, now);
      const panL = this.ctx.createStereoPanner();
      const panR = this.ctx.createStereoPanner();
      const isBinaural = this.options.modulation === MODULATION_MODES.BINAURAL;
      panL.pan.setValueAtTime(isBinaural ? -1.0 : 0.0, now);
      panR.pan.setValueAtTime(isBinaural ? 1.0 : 0.0, now);
      oscL.connect(gainL).connect(panL).connect(this.nodes.bedInput);
      oscR.connect(gainR).connect(panR).connect(this.nodes.bedInput);
      oscL.start(now); oscR.start(now);
      Object.assign(this.nodes, {oscL, oscR, panL, panR});
      this.oscillators.push(oscL, oscR);
    } else {
      const partials = [{ hz: 293.66, gain: 0.36 }, { hz: 369.99, gain: 0.24 }, { hz: 440.00, gain: 0.20 }, { hz: 587.33, gain: 0.12 }];
      const isoGain = this.ctx.createGain();
      const depth = this.options.isochronicDepth;
      const baseLevel = 1.0 - depth / 2.0;
      isoGain.gain.setValueAtTime(baseLevel, now);
      const isoLfo = this.ctx.createOscillator();
      isoLfo.type = 'sine';
      isoLfo.frequency.setValueAtTime(this.currentBeatHz, now);
      const lfoDepth = this.ctx.createGain();
      lfoDepth.gain.setValueAtTime(depth / 2.0, now);
      isoLfo.connect(lfoDepth).connect(isoGain.gain);
      isoGain.connect(this.nodes.bedInput);
      for (const p of partials) {
        const osc = this.ctx.createOscillator();
        osc.setPeriodicWave(wave);
        osc.frequency.setValueAtTime(p.hz, now);
        const g = this.ctx.createGain();
        g.gain.setValueAtTime(p.gain, now);
        osc.connect(g).connect(isoGain);
        osc.start(now);
        this.oscillators.push(osc);
      }
      isoLfo.start(now);
      this.oscillators.push(isoLfo);
      Object.assign(this.nodes, {isoGain, isoLfo, lfoDepth});
    }
    this.nodes.safetyFilter.frequency.setTargetAtTime(this.options.profile === HARDWARE_PROFILES.HEADPHONES ? 340.0 : 300.0, now, 0.03);
  }

  // Unlock the context directly from the Start gesture, before asynchronous API preparation.
  async unlock() {
    await this._initContext();
    if (this.ctx.state === 'suspended') await this.ctx.resume();
  }

  async start() {
    if (this.isRunning) return;
    await this.unlock();
    this.generation++;
    this.currentBeatHz = this.options.beatHz;
    this.ramp = null;
    this._buildOscillatorBank();
    const now = this.ctx.currentTime;
    const tau = Math.max(0.02, this.options.fadeMs / 1000 / 3);
    for (const key of ['bedInput','duckGain','interruptGate']) {
      const g = this.nodes[key].gain;
      g.cancelScheduledValues(now); g.setValueAtTime(1, now);
    }
    this.nodes.vocalPocketEQ.gain.setValueAtTime(-1.5, now);
    this.nodes.masterGain.gain.cancelScheduledValues(now);
    this.nodes.masterGain.gain.setValueAtTime(Math.max(0.0001, this.nodes.masterGain.gain.value), now);
    this.nodes.masterGain.gain.setTargetAtTime(this.options.masterGain, now, tau);
    this.isRunning = true;
    this.isPaused = false;
  }

  async pause() {
    if (!this.ctx || !this.isRunning || this.isPaused) return;
    this.isPaused = true;
    const now = this.ctx.currentTime;
    this.nodes.masterGain.gain.cancelScheduledValues(now);
    this.nodes.masterGain.gain.setTargetAtTime(0.0001, now, 0.04);
    await new Promise((r) => setTimeout(r, 150));
    if (this.isPaused && this.isRunning) await this.ctx.suspend();
  }

  async resume() {
    if (!this.ctx || !this.isPaused || !this.isRunning) return;
    await this.ctx.resume();
    const now = this.ctx.currentTime;
    this.nodes.masterGain.gain.cancelScheduledValues(now);
    this.nodes.masterGain.gain.setTargetAtTime(this.options.masterGain, now, 0.05);
    this.isPaused = false;
  }

  async stop() {
    if (!this.ctx || !this.isRunning) return;
    this.generation++;
    this.isRunning = false;
    const now = this.ctx.currentTime;
    this.nodes.masterGain.gain.cancelScheduledValues(now);
    this.nodes.masterGain.gain.setTargetAtTime(0.0001, now, 0.04);
    if (this.activeVoiceSource) {
      try { this.activeVoiceSource.stop(); } catch (_) {}
      this.activeVoiceSource = null;
    }
    if (this.ctx.state !== 'suspended') await new Promise((r) => setTimeout(r, 160));
    this._teardownOscillators();
    this.isPaused = false;
    this.ramp = null;
  }

  async dispose() {
    await this.stop();
    if (this.ctx) { await this.ctx.close(); this.ctx = null; }
    this.nodes = {};
    this.audioBufferCache.clear();
  }

  getBeatHz() {
    if (!this.ctx || !this.ramp) return this.currentBeatHz;
    const r = this.ramp;
    const t = Math.min(1, Math.max(0,(this.ctx.currentTime-r.start)/(r.end-r.start)));
    return r.curve === 'exponential' ? r.from * Math.pow(r.to/r.from,t) : r.from+(r.to-r.from)*t;
  }

  async setProfile(profile) {
    if (!Object.values(HARDWARE_PROFILES).includes(profile)) throw new Error('Unsupported profile: ' + profile);
    if (profile === this.options.profile) return;
    this.options.profile = profile;
    if (this.isRunning && this.ctx) {
      const now = this.ctx.currentTime;
      const prior = this.ramp;
      this.currentBeatHz = this.getBeatHz();
      this.nodes.bedInput.gain.setTargetAtTime(0.0001, now, 0.025);
      if (!this.isPaused) await new Promise((r) => setTimeout(r, 90));
      if (!this.isRunning) return;
      this.ramp = null;
      this._buildOscillatorBank();
      if (prior && prior.end > this.ctx.currentTime) this.rampBeatFrequency(prior.to, prior.end-this.ctx.currentTime, prior.curve);
      this.nodes.bedInput.gain.setTargetAtTime(1.0, this.ctx.currentTime, 0.03);
    }
  }

  setMasterGain(value) {
    this.options.masterGain = Math.min(1.0, Math.max(0.0, value));
    if (this.ctx && this.nodes.masterGain && !this.isPaused && this.isRunning) {
      this.nodes.masterGain.gain.setTargetAtTime(Math.max(0.0001, this.options.masterGain), this.ctx.currentTime, 0.025);
    }
  }

  rampBeatFrequency(targetHz, durationSec = 10, curve = 'linear') {
    const clamped = Math.min(30.0, Math.max(0.5, targetHz));
    const from = this.getBeatHz();
    this.currentBeatHz = clamped;
    if (!this.ctx || !this.isRunning) return;
    const now = this.ctx.currentTime;
    const end = now + Math.max(0.05, durationSec);
    this.ramp = {from, to:clamped, start:now, end, curve};
    if (this.options.profile === HARDWARE_PROFILES.HEADPHONES && this.nodes.oscL && this.nodes.oscR) {
      const fBase = Math.max(340.0, this.options.carrierHz);
      const half = clamped / 2.0;
      const paramL = this.nodes.oscL.frequency;
      const paramR = this.nodes.oscR.frequency;
      paramL.cancelScheduledValues(now); paramR.cancelScheduledValues(now);
      paramL.setValueAtTime(fBase-from/2, now); paramR.setValueAtTime(fBase+from/2, now);
      if (curve === 'exponential') {
        paramL.exponentialRampToValueAtTime(fBase - half, end); paramR.exponentialRampToValueAtTime(fBase + half, end);
      } else {
        paramL.linearRampToValueAtTime(fBase - half, end); paramR.linearRampToValueAtTime(fBase + half, end);
      }
    } else if (this.nodes.isoLfo) {
      const param = this.nodes.isoLfo.frequency;
      param.cancelScheduledValues(now);
      param.setValueAtTime(Math.max(0.5, from), now);
      if (curve === 'exponential') param.exponentialRampToValueAtTime(clamped, end);
      else param.linearRampToValueAtTime(clamped, end);
    }
  }

  duck(amountDb = this.options.duckDepthDb, attackMs = 40) {
    if (!this.ctx || !this.nodes.duckGain) return;
    const now = this.ctx.currentTime;
    const tau = Math.max(0.005, attackMs / 1000 / 3);
    this.nodes.duckGain.gain.cancelScheduledValues(now);
    this.nodes.duckGain.gain.setTargetAtTime(dbToGain(amountDb), now, tau);
    this.nodes.vocalPocketEQ.gain.setTargetAtTime(-4.5, now, tau);
  }

  unduck(releaseMs = 280) {
    if (!this.ctx || !this.nodes.duckGain) return;
    const now = this.ctx.currentTime;
    const tau = Math.max(0.02, releaseMs / 1000 / 3);
    this.nodes.duckGain.gain.cancelScheduledValues(now);
    this.nodes.duckGain.gain.setTargetAtTime(1.0, now, tau);
    this.nodes.vocalPocketEQ.gain.setTargetAtTime(-1.5, now, tau);
  }

  async playVoiceCue(audioUrl) {
    if (!audioUrl || !this.ctx || !this.isRunning) return;
    const generation = this.generation;
    let buffer = this.audioBufferCache.get(audioUrl);
    if (!buffer) {
      const resp = await fetch(audioUrl);
      if (!resp.ok) throw new Error('Failed to fetch voice cue: ' + resp.status);
      const arr = await resp.arrayBuffer();
      buffer = await this.ctx.decodeAudioData(arr);
      this.audioBufferCache.set(audioUrl, buffer);
    }
    if (!this.isRunning || generation !== this.generation) return;
    if (this.activeVoiceSource) { try { this.activeVoiceSource.stop(); } catch (_) {} }
    const src = this.ctx.createBufferSource();
    src.buffer = buffer;
    src.connect(this.nodes.voiceGain);
    this.activeVoiceSource = src;
    this.duck();
    return new Promise((resolve) => {
      src.onended = () => {
        if (this.activeVoiceSource === src) { this.activeVoiceSource = null; this.unduck(); }
        resolve();
      };
      src.start();
    });
  }

  triggerInterrupt(type = 'dropout') {
    if (!this.ctx || !this.isRunning || this.isPaused) return;
    const now = this.ctx.currentTime;
    if (type === 'dropout') {
      const g = this.nodes.interruptGate.gain;
      g.cancelScheduledValues(now); g.setValueAtTime(g.value, now);
      g.linearRampToValueAtTime(0.0001, now + 0.008);
      g.setValueAtTime(0.0001, now + 0.188);
      g.linearRampToValueAtTime(1.0, now + 0.215);
    } else if (type === 'transient_chime') {
      const freqs = [880.0, 1318.51];
      freqs.forEach((f, idx) => {
        const osc = this.ctx.createOscillator();
        const env = this.ctx.createGain();
        osc.type = 'triangle';
        osc.frequency.setValueAtTime(f, now);
        env.gain.setValueAtTime(0.0001, now);
        env.gain.linearRampToValueAtTime(idx === 0 ? 0.35 : 0.18, now + 0.006);
        env.gain.exponentialRampToValueAtTime(0.0001, now + 0.65);
        osc.connect(env).connect(this.nodes.fxGain);
        osc.start(now); osc.stop(now + 0.7);
      });
    } else if (type === 'spatial_sweep' && this.nodes.panL && this.nodes.panR && this.options.modulation === MODULATION_MODES.BINAURAL) {
      this.nodes.panL.pan.cancelScheduledValues(now);
      this.nodes.panR.pan.cancelScheduledValues(now);
      this.nodes.panL.pan.linearRampToValueAtTime(1.0, now + 0.175);
      this.nodes.panR.pan.linearRampToValueAtTime(-1.0, now + 0.175);
      this.nodes.panL.pan.linearRampToValueAtTime(-1.0, now + 0.35);
      this.nodes.panR.pan.linearRampToValueAtTime(1.0, now + 0.35);
    } else if (type === 'spatial_sweep') {
      this.triggerInterrupt('harmonic_shift');
    } else if (type === 'harmonic_shift') {
      const ratio = 1.4983;
      this.oscillators.forEach((osc) => {
        if (osc === this.nodes.isoLfo) return;
        const base = osc.frequency.value;
        osc.frequency.cancelScheduledValues(now);
        osc.frequency.setValueAtTime(base, now);
        osc.frequency.linearRampToValueAtTime(base * ratio, now + 0.025);
        osc.frequency.setValueAtTime(base * ratio, now + 0.22);
        osc.frequency.linearRampToValueAtTime(base, now + 0.28);
      });
    }
  }
}
