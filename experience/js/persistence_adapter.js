export function createEmptyProfile(memberId) {
  return {
    member_id: memberId, favorite_environment_ids: [], favorite_session_ids: [], favorite_story_ids: [],
    last_environment_id: null, playback_positions: {}, saved_mixes: {},
    display_preferences: { mode: "standard", prefer_fullscreen_ocean_sky: false },
    audio_preferences: { master_volume: .75, narration_volume: .85, ambient_volume: .45,
      default_fade_out_seconds: 30, default_fade_curve: "equal_power", default_timer_slot_id: null,
      continuous_all_night_default: false, continuous_story_playback: false },
  };
}
export class LocalStorageFallbackAdapter {
  // Package reference adapter, not selected by the production entry point.
  constructor(namespace = "aneira_sleep_suite_v1") { this.namespace = namespace; }
  _key(memberId) { return `${this.namespace}:profile:${memberId}`; }
  async loadProfile(memberId) {
    const raw = globalThis.localStorage?.getItem(this._key(memberId));
    return raw ? { ...createEmptyProfile(memberId), ...JSON.parse(raw) } : createEmptyProfile(memberId);
  }
  async saveProfile(profile) { globalThis.localStorage?.setItem(this._key(profile.member_id), JSON.stringify(profile)); }
}
export class ApiPersistenceAdapter {
  constructor(baseUrl = "/api/sleep-suite", fetchImpl = (...args) => fetch(...args)) {
    this.baseUrl = baseUrl.replace(/\/+$/, ""); this.fetch = fetchImpl;
  }
  async request(path, method="GET", payload) {
    const csrf = globalThis.document?.cookie.split(";").map(c=>c.trim()).find(c=>c.startsWith("aneira_csrf="))?.slice("aneira_csrf=".length);
    const headers = {};
    if (method !== "GET" && csrf) headers["X-ANEIRA-CSRF"] = decodeURIComponent(csrf);
    if (payload !== undefined) headers["Content-Type"]="application/json";
    const res=await this.fetch(this.baseUrl+path,{method,credentials:"include",cache:"no-store",headers,
      ...(payload===undefined?{}:{body:JSON.stringify(payload)})});
    if (!res.ok) throw new Error(res.status===401?"Please sign back in.":`Sleep Suite request failed: HTTP ${res.status}`);
    return res.json();
  }
  loadProfile() {return this.request("/profile");}
  saveDisplayPreferences(prefs) {return this.request("/preferences/display","PUT",prefs);}
  saveAudioPreferences(prefs) {return this.request("/preferences/audio","PUT",prefs);}
  search(q,collectionId) {const p=new URLSearchParams({q:q.replace(/\0/g,"")});if(collectionId)p.set("collection_id",collectionId);return this.request("/search?"+p);}
  favorite(kind,id) {return this.request("/favorites/"+kind+"/"+encodeURIComponent(id),"POST");}
  remember(id) {return this.request("/remember/environment/"+encodeURIComponent(id),"PUT");}
  savePosition(id,position_seconds) {return this.request("/position/"+encodeURIComponent(id),"PUT",{position_seconds});}
  saveMix(mix,id=null) {return this.request(id?"/mixes/"+encodeURIComponent(id):"/mixes",id?"PUT":"POST",mix);}
  deleteMix(id) {return this.request("/mixes/"+encodeURIComponent(id),"DELETE");}
  log(entry) {return this.request("/session-logs","POST",entry);}
  logs() {return this.request("/session-logs");}
}
