import assert from "node:assert/strict";
import { AssetRegistryClient } from "../js/registry_client.js";
import { PersonalSoundMixerEngine } from "../js/mixer_engine.js";

const reg = new AssetRegistryClient({
  environments: [{ environment_id: "ENV-001", collection_id: "COL-01", name: null, tags: ["rain"] }],
  stories: [], guided_sessions: [], affirmations: [],
  stems: [{ stem_id: "STEM-01", slot: { asset_id: "STEM-01-AUDIO", r2_url: null, status: "UNCONNECTED_OWNER_SLOT" } }],
});
assert.throws(() => reg.updateSlotUrl("STEM-01-AUDIO", "http://insecure.example/a.m4a"));
assert.equal(reg.updateSlotUrl("STEM-01-AUDIO", "https://media.aneiraapp.com/a.m4a"), true);
assert.equal(reg.search("fucking rain").environments.length, 0);

const mixer = new PersonalSoundMixerEngine();
const rev1Before = mixer.channels[1].revision;
mixer.setChannelVolume(0, 0.9);
mixer.setChannelMuted(0, true);
assert.equal(mixer.channels[1].revision, rev1Before);
console.log("Local Node smoke checks passed.");

// An intentional null owner slot must never construct a media element.
const { SleepPlaybackEngine } = await import("../js/playback_engine.js");
let mediaConstructed=0;
globalThis.Audio=function(){mediaConstructed++;throw new Error("unconnected slot created Audio");};
const playback=new SleepPlaybackEngine();
assert.equal(playback.state,"idle");
await playback.play({contentId:"STORY-01",title:"STORY-01",narrationUrl:null});
assert.equal(playback.state,"asset_unavailable");
assert.equal(mediaConstructed,0);assert.equal(mixer.ctx,null);
playback.dispose();
console.log("Intentional null owner-slot playback check passed; no media or AudioContext created.");

// V2 supports byte-identical locally served files; traversal and HTTP remain rejected.
assert.equal(reg.updateSlotUrl("STEM-01-AUDIO","/static/sleep-suite/assets/stems/stem-01.wav"),true);
assert.equal(reg.updateSlotUrl("STEM-01-AUDIO","assets/stems/stem-01.wav"),true);
assert.equal(reg.getStemById("STEM-01").slot.r2_url,"/static/sleep-suite/assets/stems/stem-01.wav");
for(const invalid of ["/static/../private","assets/../x","/static/%2e%2e/private","/static/%252e%252e/private","http://example.com/x"]) assert.throws(()=>reg.updateSlotUrl("STEM-01-AUDIO",invalid));
console.log("V2 local static path and traversal/HTTP rejection checks passed.");
