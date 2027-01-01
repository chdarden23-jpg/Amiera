export function detectBrowserCapabilities() {
  return {
    webAudio: Boolean(globalThis.AudioContext || globalThis.webkitAudioContext),
    mediaSession: Boolean(globalThis.navigator?.mediaSession),
    wakeLock: Boolean(globalThis.navigator?.wakeLock?.request),
    fullscreen: Boolean(globalThis.document?.documentElement?.requestFullscreen),
    visibilityApi: Boolean(globalThis.document && "visibilityState" in globalThis.document),
  };
}
export class SleepPlaybackEngine {
  constructor({ onStateChange = () => {} } = {}) {
    this.onStateChange = onStateChange; this.state = "idle"; this.contentId = null; this.title = null;
    this.narrationEl = null; this.ambientEl = null; this.additionalAmbientEls=[]; this.loopPrimary=false;
    this.masterVolume = 0.75; this.narrationVolume = 0.85; this.ambientVolume = 0.45; this.fadeOutSeconds = 30; this.fadeCurve = "equal_power";
    this.timerSlots = Array.from({ length: 9 }, (_, i) => ({
      slot_id: `TIMER-${String(i + 1).padStart(2, "0")}`, duration_seconds: null, label: null,
    }));
    this.timerDurationSec = null; this.continuousAllNight = false;
    this._timerEndMs = null; this._timerRemainingMs = null; this._tickHandle = null; this._wakeLock = null;
    this.lastError = null; this.generation=0; this.endReason=null; this.capabilities = detectBrowserCapabilities();
    this._onVisibility = () => {
      if (document.visibilityState === "visible" && this.state === "playing") this._requestWakeLock();
      this._tick();
    };
    globalThis.document?.addEventListener?.("visibilitychange", this._onVisibility);
  }
  loadTimerConfig(config) { if (Array.isArray(config?.slots) && config.slots.length === 9) this.timerSlots = config.slots.map((s) => ({ ...s })); }
  selectTimerSlot(slotId) {
    const slot = this.timerSlots.find((s) => s.slot_id === slotId);
    if (!slot || !slot.duration_seconds) throw new Error(`Timer slot ${slotId} is unconfigured (duration_seconds is null).`);
    this.continuousAllNight = false; this.timerDurationSec = slot.duration_seconds; this._timerRemainingMs = slot.duration_seconds * 1000;
    if (this.state === "playing" || this.state === "fading_out") this._timerEndMs = Date.now() + this._timerRemainingMs;
    this._emit();
  }
  setContinuousAllNight() { this.continuousAllNight = true; this.timerDurationSec = null; this._timerEndMs = null; this._timerRemainingMs = null; this._emit(); }
  async play({ contentId, title, narrationUrl, ambientUrl = null, startAt = 0, loopPrimary=false, extraAmbientUrls=[] }) {
    this.stop(); const generation=this.generation; this.contentId = contentId; this.title = title || contentId; this.lastError = null; this.endReason=null;
    if (!narrationUrl) {
      this.state = "asset_unavailable"; this.lastError = `Asset slot for ${contentId} is unconnected (UNCONNECTED_OWNER_SLOT).`;
      this._emit(); return;
    }
    this.narrationEl = new Audio(narrationUrl); this.narrationEl.crossOrigin = "anonymous"; this.loopPrimary=loopPrimary;this.narrationEl.loop=loopPrimary;
    if (startAt) { const el=this.narrationEl; el.addEventListener("loadedmetadata",()=>{if(generation===this.generation)el.currentTime=Math.min(startAt,el.duration||startAt);},{once:true}); } this.narrationEl.volume = this.masterVolume * (this.loopPrimary?this.ambientVolume:this.narrationVolume);
    if (ambientUrl) {
      this.ambientEl = new Audio(ambientUrl); this.ambientEl.crossOrigin = "anonymous";
      this.ambientEl.loop = true; this.ambientEl.volume = this.masterVolume * this.ambientVolume;
    }
    for(const url of extraAmbientUrls){const media=new Audio(url);media.crossOrigin="anonymous";media.loop=true;media.volume=this.masterVolume*this.ambientVolume;this.additionalAmbientEls.push(media);}
    this.narrationEl.addEventListener("ended", () => { if (generation===this.generation && (!this.continuousAllNight || !this.ambientEl)) this.stop("completed"); });
    try {
      this.state="loading"; this._emit();
      await this.narrationEl.play();
      if(generation!==this.generation)return;
      if (this.ambientEl) await this.ambientEl.play().catch(() => {});
      for(const media of this.additionalAmbientEls) {if(generation!==this.generation)return;await media.play().catch(()=>{});}
      if(generation!==this.generation)return;
      this.state = "playing";
      if (!this.continuousAllNight && this._timerRemainingMs) this._timerEndMs = Date.now() + this._timerRemainingMs;
      this._startTicker(); this._bindMediaSession(); this._requestWakeLock();
    } catch (err) { if(generation!==this.generation)return; this.state = "error"; this.lastError = err?.message || "Playback blocked or failed."; }
    this._emit();
  }
  pause() {
    if (this.state !== "playing" && this.state !== "fading_out") return;
    this.narrationEl?.pause(); this.ambientEl?.pause();for(const media of this.additionalAmbientEls)media.pause();
    if (this._timerEndMs) this._timerRemainingMs = Math.max(0, this._timerEndMs - Date.now());
    this._timerEndMs = null; this.state = "paused"; this._releaseWakeLock(); this._emit();
  }
  async resume() {
    if (this.state !== "paused") return;
    const generation=this.generation;
    try { await this.narrationEl?.play(); if(generation!==this.generation)return; if(this.ambientEl)await this.ambientEl.play().catch(()=>{});for(const media of this.additionalAmbientEls){if(generation!==this.generation)return;await media.play().catch(()=>{});} }
    catch(err){if(generation===this.generation){this.state="error";this.lastError=err?.message||"Playback failed.";this._emit();}return;}
    if(generation!==this.generation)return;
    if (!this.continuousAllNight && this._timerRemainingMs) this._timerEndMs = Date.now() + this._timerRemainingMs;
    this.state = "playing"; this._requestWakeLock(); this._emit();
  }
  seek(seconds) { if (!this.narrationEl || !Number.isFinite(seconds)) return; this.narrationEl.currentTime=Math.max(0,Math.min(this.narrationEl.duration || seconds,seconds)); this._emit(); }
  restart() { if (!this.narrationEl) return; this.narrationEl.currentTime = 0; if (this.state !== "playing") this.resume(); this._emit(); }
  setVolumes({ master, narration, ambient }) {
    if (master !== undefined) this.masterVolume = Math.max(0, Math.min(1, Number(master)));
    if (narration !== undefined) this.narrationVolume = Math.max(0, Math.min(1, Number(narration)));
    if (ambient !== undefined) this.ambientVolume = Math.max(0, Math.min(1, Number(ambient)));
    this._applyGain(1.0);
  }
  _applyGain(fade) {
    if (this.narrationEl) this.narrationEl.volume = Math.max(0, Math.min(1, this.masterVolume * (this.loopPrimary?this.ambientVolume:this.narrationVolume) * fade));
    if (this.ambientEl) this.ambientEl.volume = Math.max(0, Math.min(1, this.masterVolume * this.ambientVolume * fade));
    for(const media of this.additionalAmbientEls)media.volume=Math.max(0,Math.min(1,this.masterVolume*this.ambientVolume*fade));
  }
  _startTicker() { clearInterval(this._tickHandle); this._tickHandle = setInterval(() => this._tick(), 500); }
  _tick() {
    if ((this.state === "playing" || this.state === "fading_out") && this._timerEndMs) {
      const remSec = (this._timerEndMs - Date.now()) / 1000;
      if (remSec <= 0) { this.stop("timer"); return; }
      if (this.fadeOutSeconds > 0 && remSec <= this.fadeOutSeconds) {
        this.state = "fading_out";
        const progress=1-remSec/this.fadeOutSeconds;
        const gain=this.fadeCurve==="linear"?1-progress:this.fadeCurve==="exponential"?Math.max(0,(10**(-3*progress)-.001)/.999):Math.cos(progress*Math.PI*.5);
        this._applyGain(gain);
      }
    }
    this._emit();
  }
  _bindMediaSession() {
    const ms = globalThis.navigator?.mediaSession; if (!ms) return;
    try {
      ms.metadata = new MediaMetadata({ title: this.title || "ANEIRA Sleep Suite", artist: "ANEIRA" });
      ms.setActionHandler("play", () => this.resume()); ms.setActionHandler("pause", () => this.pause()); ms.setActionHandler("stop", () => this.stop());
    } catch {}
  }
  async _requestWakeLock() { if (!globalThis.navigator?.wakeLock?.request) return; try { this._wakeLock = await globalThis.navigator.wakeLock.request("screen"); } catch {} }
  _releaseWakeLock() { try { this._wakeLock?.release?.(); } catch {} this._wakeLock = null; }
  stop(reason="stop") {
    this.generation++; this.endReason=reason;
    clearInterval(this._tickHandle); this._tickHandle = null;
    if (this.narrationEl) { this.narrationEl.pause(); this.narrationEl.removeAttribute("src"); this.narrationEl.load(); this.narrationEl = null; }
    if (this.ambientEl) { this.ambientEl.pause(); this.ambientEl.removeAttribute("src"); this.ambientEl.load(); this.ambientEl = null; }
    for(const media of this.additionalAmbientEls){media.pause();media.removeAttribute("src");media.load();}this.additionalAmbientEls=[];this.loopPrimary=false;
    this._timerEndMs = null; this._releaseWakeLock(); this.state = "stopped"; this._emit();
  }
  dispose() { this.stop(); globalThis.document?.removeEventListener?.("visibilitychange", this._onVisibility); }
  _emit() {
    const remainingSec = this._timerEndMs ? Math.max(0, (this._timerEndMs - Date.now()) / 1000) : null;
    this.onStateChange({
      state: this.state, contentId: this.contentId, title: this.title,
      positionSec: this.narrationEl?.currentTime || 0,
      durationSec: Number.isFinite(this.narrationEl?.duration) ? this.narrationEl.duration : null,
      remainingSec, continuousAllNight: this.continuousAllNight, lastError: this.lastError, endReason: this.endReason, capabilities: this.capabilities,
    });
  }
}
