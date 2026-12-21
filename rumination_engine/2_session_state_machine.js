/**
 * ANEIRA — Deterministic three-phase session state machine.
 */
export const PHASES = Object.freeze({IDLE:'IDLE', INTERRUPT:'INTERRUPT', CAPTURE_INDUCE:'CAPTURE_INDUCE', REDIRECT:'REDIRECT', COMPLETE:'COMPLETE'});
export const DURATION_PRESETS = Object.freeze({
  acute: {key:'acute',label:'Acute Circuit-Breaker (3 min)',totalSec:180,phases:[
    {id:PHASES.INTERRUPT,startSec:0,endSec:25,beatStartHz:10.0,beatEndHz:10.0},
    {id:PHASES.CAPTURE_INDUCE,startSec:25,endSec:125,beatStartHz:10.0,beatEndHz:6.0},
    {id:PHASES.REDIRECT,startSec:125,endSec:180,beatStartHz:6.0,beatEndHz:9.5}],
    interrupts:[{atSec:2,type:'transient_chime'},{atSec:10,type:'dropout'},{atSec:19,type:'harmonic_shift'}]},
  standard: {key:'standard',label:'Standard Reset (7 min)',totalSec:420,phases:[
    {id:PHASES.INTERRUPT,startSec:0,endSec:30,beatStartHz:10.0,beatEndHz:10.0},
    {id:PHASES.CAPTURE_INDUCE,startSec:30,endSec:270,beatStartHz:10.0,beatEndHz:5.8},
    {id:PHASES.REDIRECT,startSec:270,endSec:420,beatStartHz:5.8,beatEndHz:9.5}],
    interrupts:[{atSec:2,type:'transient_chime'},{atSec:12,type:'dropout'},{atSec:22,type:'spatial_sweep'}]},
  deep: {key:'deep',label:'Deep Redirection (12 min)',totalSec:720,phases:[
    {id:PHASES.INTERRUPT,startSec:0,endSec:40,beatStartHz:10.0,beatEndHz:10.0},
    {id:PHASES.CAPTURE_INDUCE,startSec:40,endSec:480,beatStartHz:10.0,beatEndHz:5.5},
    {id:PHASES.REDIRECT,startSec:480,endSec:720,beatStartHz:5.5,beatEndHz:9.5}],
    interrupts:[{atSec:2,type:'transient_chime'},{atSec:14,type:'dropout'},{atSec:26,type:'spatial_sweep'},{atSec:34,type:'harmonic_shift'}]}
});
const FALLBACK_SDIT_WORDS = [
  'lighthouse', 'teacup', 'umbrella', 'bicycle', 'cinnamon', 'hammock', 'compass',
  'lantern', 'pinecone', 'typewriter', 'backpack', 'pretzel', 'fountain', 'mailbox',
  'tangerine', 'windmill', 'notebook', 'seashell', 'origami', 'kettle', 'acorn',
  'telescope', 'paintbrush', 'luggage', 'cactus', 'marigold', 'bookmark', 'thermos',
  'sailboat', 'button', 'pretzel', 'accordion', 'pebble', 'lantern', 'apricot',
  'bench', 'clover', 'domino', 'envelope', 'fern', 'glacier', 'harp', 'igloo',
  'jigsaw', 'kayak', 'lemon', 'mitten', 'noodle', 'olive', 'paddle', 'quilt',
];
export class RuminationSessionController {
  constructor(audioEngine, callbacks = {}, apiBase = '/api/rumination-engine') {
    this.audio = audioEngine;
    this.callbacks = callbacks;
    this.apiBase = apiBase.replace(/\/$/, '');
    this.preset = DURATION_PRESETS.standard;
    this.cadenceMode = 'standard';
    this.phase = PHASES.IDLE;
    this.elapsedSec = 0;
    this.timerId = null;
    this.isPaused = false;
    this.scriptCues = [];
    this.firedCueIndices = new Set();
    this.firedInterruptIndices = new Set();
    this.wordQueue = [];
    this.wordIndex = 0;
    this.nextWordAtSec = null;
    this.wordsShown = 0;
  }
  async prepare(durationKey = 'standard', cadenceMode = 'standard') {
    this.preset = DURATION_PRESETS[durationKey] || DURATION_PRESETS.standard;
    this.cadenceMode = cadenceMode;
    this.elapsedSec = 0; this.phase = PHASES.IDLE;
    this.firedCueIndices.clear(); this.firedInterruptIndices.clear();
    this.wordIndex = 0; this.wordsShown = 0; this.nextWordAtSec = null;
    try {
      const resp = await fetch(this.apiBase + '/scripts/' + this.preset.key);
      if (!resp.ok) throw new Error('HTTP ' + resp.status);
      const data = await resp.json();
      this.scriptCues = Array.isArray(data.cues) && data.cues.length ? data.cues : this._defaultCuesForPreset(this.preset.key);
    } catch (_) { this.scriptCues = this._defaultCuesForPreset(this.preset.key); }
    try {
      const resp = await fetch(this.apiBase + '/sdit-words', {
        method:'POST',headers:{'Content-Type':'application/json'},
        body:JSON.stringify({count:100,exclude:[]}),
      });
      if (!resp.ok) throw new Error('HTTP ' + resp.status);
      const data = await resp.json();
      this.wordQueue = Array.isArray(data.words) && data.words.length ? data.words : [...new Set(FALLBACK_SDIT_WORDS)];
    } catch (_) { this.wordQueue = [...new Set(FALLBACK_SDIT_WORDS)]; }
  }
  async start() {
    if (this.timerId) return;
    await this.audio.start();
    this.isPaused = false;
    this.startedAt = this.audio.ctx.currentTime;
    this._step(0);
    this.timerId = setInterval(() => {
      if (!this.isPaused) {
        const elapsed = Math.min(this.preset.totalSec, Math.floor(this.audio.ctx.currentTime - this.startedAt));
        if (elapsed > this.elapsedSec) { this.elapsedSec = elapsed; this._step(elapsed); }
      }
    }, 150);
  }
  async pause() {
    if (!this.timerId || this.isPaused) return;
    this.isPaused = true;
    await this.audio.pause();
  }
  async resume() {
    if (!this.timerId || !this.isPaused) return;
    await this.audio.resume();
    this.isPaused = false;
  }
  async stop() {
    if (this.timerId) { clearInterval(this.timerId); this.timerId = null; }
    this.isPaused = false;
    await this.audio.stop();
    this.phase = PHASES.IDLE;
    this.elapsedSec = 0;
  }
  _currentWordInterval(sec, capturePhase) {
    if (this.cadenceMode === 'standard') return 8;
    const progress = Math.min(1, Math.max(0,(sec-capturePhase.startSec)/(capturePhase.endSec-capturePhase.startSec)));
    return Math.round(5+progress*3);
  }
  _step(sec) {
    if (sec >= this.preset.totalSec) { this._finish(); return; }
    const activePhase = this.preset.phases.find((p) => sec >= p.startSec && sec < p.endSec);
    if (activePhase && activePhase.id !== this.phase) {
      this.phase = activePhase.id;
      this.audio.rampBeatFrequency(activePhase.beatEndHz, activePhase.endSec-sec, 'linear');
      if (activePhase.id === PHASES.CAPTURE_INDUCE) this.nextWordAtSec = sec+3;
      else { this.nextWordAtSec = null; this.callbacks.onWord?.(null); }
      this.callbacks.onPhaseChange?.(activePhase);
    }
    this.preset.interrupts.forEach((intr,idx) => {
      if (!this.firedInterruptIndices.has(idx) && sec >= intr.atSec) {
        this.firedInterruptIndices.add(idx);
        if (sec-intr.atSec <= 2) this.audio.triggerInterrupt(intr.type);
      }
    });
    this.scriptCues.forEach((cue,idx) => {
      if (!this.firedCueIndices.has(idx) && sec >= cue.at_sec) {
        this.firedCueIndices.add(idx);
        if (cue.phase !== this.phase) return;
        this.callbacks.onCue?.(cue);
        if (cue.audio_url) this.audio.playVoiceCue(cue.audio_url).catch(() => this.callbacks.onAudioError?.());
      }
    });
    if (this.phase === PHASES.CAPTURE_INDUCE && this.nextWordAtSec !== null && sec >= this.nextWordAtSec) {
      const word = this.wordQueue[this.wordIndex % this.wordQueue.length];
      this.wordIndex += 1; this.wordsShown += 1;
      const interval = this._currentWordInterval(sec,activePhase);
      this.nextWordAtSec = sec+interval;
      this.callbacks.onWord?.({word,intervalSec:interval,index:this.wordsShown});
    }
    this.callbacks.onTick?.({elapsedSec:sec,totalSec:this.preset.totalSec,phase:this.phase,beatHz:Number(this.audio.getBeatHz().toFixed(2))});
  }
  async _finish() {
    clearInterval(this.timerId); this.timerId = null;
    this.phase = PHASES.COMPLETE;
    this.callbacks.onWord?.(null);
    const summary = {presetKey:this.preset.key,durationSec:this.preset.totalSec,cadenceMode:this.cadenceMode,
      wordsShown:this.wordsShown,profile:this.audio.options.profile,completedAt:new Date().toISOString()};
    await this.audio.stop();
    try {
      const resp = await fetch(this.apiBase+'/sessions', {method:'POST',headers:{'Content-Type':'application/json'},
        body:JSON.stringify({preset_key:summary.presetKey,hardware_profile:summary.profile,cadence_mode:summary.cadenceMode,
          duration_sec:summary.durationSec,words_shown:summary.wordsShown})});
      if (!resp.ok) throw new Error('HTTP '+resp.status);
      summary.saved = true;
    } catch (_) { summary.saved = false; }
    this.callbacks.onComplete?.(summary);
  }
  _defaultCuesForPreset(key) {
    const p = DURATION_PRESETS[key] || DURATION_PRESETS.standard;
    const tCap = p.phases[1].startSec;
    const tRed = p.phases[2].startSec;
    return [
      {at_sec:1,phase:'INTERRUPT',text:'Shift your attention to the tone. Drop your shoulders one inch.',audio_url:null},
      {at_sec:12,phase:'INTERRUPT',text:'Notice the weight of both feet on the floor right now.',audio_url:null},
      {at_sec:tCap,phase:'CAPTURE_INDUCE',text:'Picture each object briefly as it appears. Let the previous image fade.',audio_url:null},
      {at_sec:tRed,phase:'REDIRECT',text:'Bring your gaze back to the room. Choose one concrete next action.',audio_url:null},
      {at_sec:p.totalSec-12,phase:'REDIRECT',text:'Take one steady exhale. Your focus is yours to direct.',audio_url:null}
    ];
  }
}
