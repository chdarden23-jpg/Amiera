"""Neuro-acoustic specifications & offline voice-asset profiles for the 3 hypnosis tracks."""
from typing import Dict, Any

OFFLINE_VOICE_COMMON_SPEC: Dict[str, Any] = {
"format": "wav_or_m4a",
"sample_rate_hz": 48000,
"bit_depth": 24,
"channels": 1,
"target_lufs": -18.0,
"true_peak_db": -1.5,
"voice_to_bed_ratio_db": 18.0,
}

TRACK_SPECS: Dict[str, Dict[str, Any]] = {
"track_1_nervous_system": {
"id": "track_1_nervous_system",
"index": 1,
"title": "Nervous-System Down-Regulation",
"target_state": "Acute threat quieting & vagal settling",
"brain_regions": ["Amygdala", "Locus Coeruleus", "Vagal Afferents", "vmPFC"],
"default_duration_min": 12,
"acoustic_profile": {
"waveform": "triangle",
"carrier_hz": 174.0,
"sub_harmonic_ratio": 0.5,
"modulation_hz": 6.0,
"breath_lfo_hz": 0.1,
"lowpass_hz": 850.0,
"lowpass_q": 0.7,
"pan_rate_hz": 0.06,
"phone_shelf_boost_db": 2.5,
"phone_shelf_hz": 320.0,
},
"voice_spec": {
**OFFLINE_VOICE_COMMON_SPEC,
"filename": "hypnosis_t1_nervous_system.m4a",
"wpm": 110,
"pitch_offset_semitones": -0.5,
"micro_pause_sec": [0.9, 1.4],
},
"script_beats": [
{"phase": "induction", "start_ratio": 0.0, "text": "Let the jaw unhinge slightly and notice the weight of your shoulders dropping on each exhale."},
{"phase": "deepening", "start_ratio": 0.25, "text": "With every slow out-breath, your nervous system recognizes that nothing demands an answer right now."},
{"phase": "reframing", "start_ratio": 0.55, "text": "Urgency is only a sensation passing through—not an instruction you are required to obey."},
{"phase": "reorientation", "start_ratio": 0.85, "text": "Keep this steady quiet underneath your attention as you return to the room."},
],
},
"track_2_trauma_bond": {
"id": "track_2_trauma_bond",
"index": 2,
"title": "Trauma-Bond Unwinding",
"target_state": "Intermittent-reinforcement detachment & agency return",
"brain_regions": ["Ventral Striatum / NAc", "Anterior Insula", "dACC", "dlPFC"],
"default_duration_min": 18,
"acoustic_profile": {
"waveform": "triangle",
"carrier_hz": 196.0,
"sub_harmonic_ratio": 0.5,
"modulation_hz": 5.0,
"breath_lfo_hz": 0.08,
"lowpass_hz": 920.0,
"lowpass_q": 0.72,
"pan_rate_hz": 0.08,
"phone_shelf_boost_db": 2.5,
"phone_shelf_hz": 360.0,
},
"voice_spec": {
**OFFLINE_VOICE_COMMON_SPEC,
"filename": "hypnosis_t2_trauma_bond.m4a",
"wpm": 104,
"pitch_offset_semitones": -0.7,
"micro_pause_sec": [1.0, 1.6],
},
"script_beats": [
{"phase": "induction", "start_ratio": 0.0, "text": "Notice the pull in your chest as a signal from habit—familiar, loud, and temporary."},
{"phase": "deepening", "start_ratio": 0.25, "text": "Unpredictability taught your brain to keep waiting for a payoff. Waiting is not love; it is a loop."},
{"phase": "reframing", "start_ratio": 0.55, "text": "You release the job of decoding mixed signals. Consistency is the only baseline you keep."},
{"phase": "reorientation", "start_ratio": 0.85, "text": "Step back into your own center, clear-headed and unhooked."},
],
},
"track_3_deep_rest": {
"id": "track_3_deep_rest",
"index": 3,
"title": "Deep Restorative Rest",
"target_state": "Slow-wave tapering & silent mental recovery",
"brain_regions": ["DMN (mPFC/PCC)", "sgACC", "Thalamocortical Relay", "Hippocampus"],
"default_duration_min": 25,
"acoustic_profile": {
"waveform": "triangle",
"carrier_hz": 136.1,
"sub_harmonic_ratio": 0.5,
"modulation_hz": 3.0,
"breath_lfo_hz": 0.07,
"lowpass_hz": 650.0,
"lowpass_q": 0.65,
"pan_rate_hz": 0.04,
"phone_shelf_boost_db": 3.0,
"phone_shelf_hz": 280.0,
},
"voice_spec": {
**OFFLINE_VOICE_COMMON_SPEC,
"filename": "hypnosis_t3_deep_rest.m4a",
"wpm": 98,
"pitch_offset_semitones": -1.0,
"micro_pause_sec": [1.2, 2.0],
},
"script_beats": [
{"phase": "induction", "start_ratio": 0.0, "text": "Let unfinished thoughts sit outside the door until morning."},
{"phase": "deepening", "start_ratio": 0.25, "text": "Each breath grows heavier and quieter, sinking smoothly below words."},
{"phase": "reframing", "start_ratio": 0.50, "text": "There is nothing left to solve, rehearse, or prove tonight."},
{"phase": "silent_tail", "start_ratio": 0.72, "text": ""},
],
},
}

def list_tracks() -> list[Dict[str, Any]]:
    return list(TRACK_SPECS.values())

def get_track(track_id: str) -> Dict[str, Any] | None:
    return TRACK_SPECS.get(track_id)
