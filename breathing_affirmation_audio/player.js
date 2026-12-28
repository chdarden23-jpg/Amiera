// ANEIRA Breathing Bubble — prerecorded affirmation playback.
// Download/decode are separate from the breathing clock. Late recordings are
// skipped rather than spoken in the wrong breathing phase.
function createAffirmationNarrator(audio, report, hasSession, clipId, versions = {}) {
  const downloads = new Map(), decoded = new Map();
  let enabled = true, node = null, generation = 0, isPlaying = false;
  const MAX_DECODE_WAIT_MS = 10000;
  const MAX_BOUNDARY_LATENCY_MS = 500;

  function stop() {
    generation++;
    const source = node;
    node = null;
    isPlaying = false;
    audio.duckAmbient?.(false);
    if (source) {
      source.onended = null;
      try { source.stop(); } catch (_) {}
      try { source.disconnect(); } catch (_) {}
    }
  }

  function download(id) {
    if (!downloads.has(id)) {
      const version = versions[id] ? '?v=' + encodeURIComponent(versions[id]) : '';
      const request = fetch('/static/audio/breathing-affirmations/' + id + '.mp3' + version, {
        credentials: 'same-origin'
      }).then(response => {
        if (!response.ok) throw Error('Narration clip unavailable');
        return response.arrayBuffer();
      });
      downloads.set(id, request);
      void request.catch(() => {
        if (downloads.get(id) === request) downloads.delete(id);
      });
    }
    return downloads.get(id);
  }

  function prepare(deck, index) {
    const id = clipId(deck, index), context = audio.ctx;
    const raw = download(id);
    if (!context) return raw;
    let item = decoded.get(id);
    if (!item || item.ctx !== context) {
      item = { ctx: context, buffer: null, ready: null };
      let timeout;
      item.ready = Promise.race([
        raw.then(bytes => context.decodeAudioData(bytes.slice(0))),
        new Promise((_, reject) => { timeout = setTimeout(() => reject(Error('Narration decode timed out')), MAX_DECODE_WAIT_MS); })
      ]).then(buffer => { item.buffer = buffer; return buffer; })
        .finally(() => clearTimeout(timeout));
      decoded.set(id, item);
      void item.ready.catch(() => {
        if (decoded.get(id) === item) decoded.delete(id);
      });
    }
    return item.ready;
  }

  function sync(deck, index) {
    if (!enabled || !hasSession() || audio.isMuted || !audio.ctx) return;
    stop();
    const ticket = generation;
    const id = clipId(deck, index);
    const requestedAt = performance.now();

    // A decoded clip is played only for its own still-current cycle boundary.
    // On slow networks it can start slightly late, never after another cycle.
    void prepare(deck, index).then(() => {
      if (ticket !== generation || !enabled || !hasSession() || audio.isMuted || isPlaying) return;
      if (performance.now() - requestedAt > MAX_BOUNDARY_LATENCY_MS) return;
      const recording = decoded.get(id);
      if (!recording?.buffer || recording.ctx !== audio.ctx || !audio.voiceBus || !audio.master) return;
      const source = audio.ctx.createBufferSource();
      source.buffer = recording.buffer;
      // The member's Narration Volume control balances this shared voice bus.
      source.connect(audio.voiceBus);
      node = source;
      source.onended = () => {
        try { source.disconnect(); } catch (_) {}
        if (node === source) {
          node = null;
          isPlaying = false;
          audio.duckAmbient?.(false);
        }
      };
      try {
        source.start();
        node = source;
        isPlaying = true;
        audio.duckAmbient?.(true);
      }
      catch (error) {
        stop();
        if (enabled && hasSession()) report('Narration could not start. Visual breathing remains available.');
      }
    }).catch(() => {
      if (ticket === generation && enabled && hasSession())
        report('Voice unavailable. The breathing rhythm can continue.');
    });
    // Preload the next spoken line without starting playback early.
    void prepare(deck, index + 1).catch(() => {});
  }

  return {
    setEnabled(on) { enabled = Boolean(on); if (!enabled) stop(); },
    isEnabled: () => enabled,
    prepare, sync, stop
  };
}
