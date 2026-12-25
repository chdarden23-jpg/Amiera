export class CognitiveShuffleAudio {
  constructor() {
    this.ctx = null;
    this.bedGain = null;
    this.bedNodes = [];
  }

  startBed(mode = "off", volume = 0.25) {
    this.stopBed();
    if (mode === "off") return;
    const AudioCtx = window.AudioContext || window.webkitAudioContext;
    if (!AudioCtx) return;
    this.ctx ||= new AudioCtx();
    if (this.ctx.state === "suspended") this.ctx.resume();
    const ctx = this.ctx;
    this.bedGain = ctx.createGain();
    this.bedGain.gain.setValueAtTime(Math.max(0, volume) * 0.4, ctx.currentTime);
    this.bedGain.connect(ctx.destination);

    if (mode === "soft_noise") {
      const buffer = ctx.createBuffer(1, ctx.sampleRate * 2, ctx.sampleRate);
      const data = buffer.getChannelData(0);
      let last = 0;
      for (let i = 0; i < data.length; i++) {
        last = (last + 0.04 * (Math.random() * 2 - 1)) / 1.04;
        data[i] = last * 2.4;
      }
      const source = ctx.createBufferSource();
      const filter = ctx.createBiquadFilter();
      filter.type = "lowpass";
      filter.frequency.value = 900;
      source.buffer = buffer;
      source.loop = true;
      source.connect(filter).connect(this.bedGain);
      source.start();
      this.bedNodes.push(source, filter);
    } else if (mode === "triangle_drone" || mode === "pulse_anchor") {
      const oscillator = ctx.createOscillator();
      oscillator.type = "triangle";
      oscillator.frequency.value = mode === "triangle_drone" ? 220 : 196;
      const gain = ctx.createGain();
      gain.gain.value = 0.5;
      oscillator.connect(gain).connect(this.bedGain);
      oscillator.start();
      this.bedNodes.push(oscillator, gain);
      const second = ctx.createOscillator();
      const secondGain = ctx.createGain();
      if (mode === "triangle_drone") {
        second.type = "triangle";
        second.frequency.value = 330;
        secondGain.gain.value = 0.35;
        second.connect(secondGain).connect(this.bedGain);
      } else {
        second.frequency.value = 0.5;
        secondGain.gain.value = 0.45;
        second.connect(secondGain).connect(gain.gain);
      }
      second.start();
      this.bedNodes.push(second, secondGain);
    }
  }

  setBedVolume(volume) {
    if (this.bedGain && this.ctx) {
      this.bedGain.gain.setTargetAtTime(Math.max(0, volume) * 0.4, this.ctx.currentTime, 0.08);
    }
  }

  stopBed() {
    for (const node of this.bedNodes) {
      if (typeof node.stop === "function") node.stop();
      node.disconnect();
    }
    this.bedNodes = [];
    if (this.bedGain) this.bedGain.disconnect();
    this.bedGain = null;
  }

  speakWord(word, { rate = 0.88, volume = 0.85 } = {}) {
    if (!("speechSynthesis" in window)) return;
    window.speechSynthesis.cancel();
    if (volume <= 0) return;
    const utterance = new SpeechSynthesisUtterance(word);
    utterance.rate = Math.max(0.65, Math.min(1.25, rate));
    utterance.volume = Math.max(0, Math.min(1, volume));
    window.speechSynthesis.speak(utterance);
  }

  stopAll() {
    this.stopBed();
    if ("speechSynthesis" in window) window.speechSynthesis.cancel();
  }
}
