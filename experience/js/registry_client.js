export const SLOT_STATUS_UNCONNECTED = "UNCONNECTED_OWNER_SLOT";
export class AssetRegistryClient {
  constructor(initialManifest = null) {
    this.manifest = initialManifest || {
      collections: [], environments: [], graphics: [], stems: [],
      stories: [], guided_sessions: [], affirmations: [],
      ocean_night_sky_scenes: [], reset_3am: null,
    };
  }
  async loadFromUrl(manifestUrl) {
    const res = await fetch(manifestUrl, { cache: "no-store", credentials: "include" });
    if (!res.ok) throw new Error(`Failed to load registry manifest: HTTP ${res.status}`);
    this.manifest = await res.json();
    return this.manifest;
  }
  getEnvironmentGraphics(environmentId) {
    return (this.manifest.graphics || []).filter((g) => g.environment_id === environmentId).sort((a, b) => a.z_index - b.z_index);
  }
  getStemById(stemId) {
    return (this.manifest.stems || []).find((s) => s.stem_id === stemId) || null;
  }
  updateSlotUrl(assetId, r2Url) {
    const trimmed = typeof r2Url === "string" ? r2Url.trim() : "";
    let local = false;
    if (trimmed.startsWith("/static/") || trimmed.startsWith("assets/")) {
      try {
        const decoded=decodeURIComponent(trimmed);
        local=!decoded.includes("..")&&!decoded.includes("\\")&&!decoded.includes("%")&&!decoded.includes("?")&&!decoded.includes("#");
      } catch { local=false; }
    }
    const isConnected = trimmed.startsWith("https://") || local;
    const status = r2Url ? (isConnected ? "CONNECTED" : "INVALID_URL") : SLOT_STATUS_UNCONNECTED;
    if (status === "INVALID_URL") throw new Error(`Refusing invalid media URL for ${assetId}`);
    const patch = (slot) => {
      if (slot && slot.asset_id === assetId) { slot.r2_url = r2Url ? (trimmed.startsWith("assets/") ? "/static/sleep-suite/"+trimmed : trimmed) : null; slot.status = status; return true; }
      return false;
    };
    for (const art of this.manifest.interface_artwork || []) if (patch(art.slot)) return true;
    for (const g of this.manifest.graphics || []) if (patch(g.slot)) return true;
    for (const s of this.manifest.stems || []) if (patch(s.slot)) return true;
    for (const st of this.manifest.stories || []) if (patch(st.narration_slot) || patch(st.default_ambient_slot) || patch(st.cover_slot)) return true;
    for (const gs of this.manifest.guided_sessions || []) if (patch(gs.narration_slot) || patch(gs.ambient_slot) || patch(gs.artwork_slot)) return true;
    for (const af of this.manifest.affirmations || []) if (patch(af.spoken_slot) || patch(af.ambient_slot)) return true;
    for (const ons of this.manifest.ocean_night_sky_scenes || []) {
      for (const l of ons.visual_layer_slots || []) if (patch(l)) return true;
      if (patch(ons.acoustic_slot)) return true;
    }
    if (this.manifest.reset_3am) {
      const r = this.manifest.reset_3am;
      if (patch(r.narration_slot) || patch(r.ambient_slot) || patch(r.artwork_slot)) return true;
    }
    return false;
  }
  search(query, { collectionId = null, savedMixes = [] } = {}) {
    const q = String(query ?? "").trim().toLowerCase();
    const match = (fields) => !q || fields.filter(Boolean).join(" ").toLowerCase().includes(q);
    return {
      environments: (this.manifest.environments || []).filter((e) => (!collectionId || e.collection_id === collectionId) && match([e.environment_id, e.name, e.subtitle, ...(e.tags || [])])),
      stories: (this.manifest.stories || []).filter((st) => match([st.story_id, st.title, st.narrator, st.synopsis, ...(st.tags || [])])),
      guided_sessions: (this.manifest.guided_sessions || []).filter((gs) => match([gs.session_id, gs.canonical_name, gs.notes])),
      affirmations: (this.manifest.affirmations || []).filter((af) => match([af.session_id, af.title])),
      saved_mixes: savedMixes.filter((m) => match([m.name, m.notes])),
    };
  }
}
