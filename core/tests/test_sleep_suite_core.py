"""Comprehensive independent verification suite for ANEIRA Sleep Suite Core."""
from __future__ import annotations

import tempfile
import unittest

from aneira_sleep_suite import (
    AssetRegistry,
    DEFAULT_ENTRY_MODULE,
    JSONFilePersistenceAdapter,
    MODULE_IDS,
    PersonalSoundMixer,
    PersonalizedLibraryService,
    PlaybackEngine,
    RegistryError,
    VIEWPORT_STANDARDS,
    compute_fade_gain,
)
from aneira_sleep_suite.governance import (
    AUTOPLAY_ON_ENTRY_ALLOWED,
    SLOT_STATUS_UNCONNECTED,
    normalize_free_text,
    validate_media_url,
)
from aneira_sleep_suite.models import (
    AcousticStem,
    AdaptiveWarmthConfig,
    AssetSlot,
    AudioPreferences,
    DisplayMode,
    DisplayPreferences,
    EnvironmentCollection,
    EnvironmentRecord,
    FadeCurve,
    NoiseColor,
    PlaybackState,
    ProceduralEffectConfig,
)
from tests.fixtures.test_fixtures import FakeClock, IS_TEST_FIXTURE, make_fixture_audio_slot


class TestGovernanceAndCapacity(unittest.TestCase):
    def test_fixtures_explicitly_labeled(self):
        self.assertTrue(IS_TEST_FIXTURE)
    def test_11_modules_and_no_autoplay(self):
        self.assertEqual(len(MODULE_IDS), 11)
        self.assertEqual(DEFAULT_ENTRY_MODULE, "sleep_suite_library")
        self.assertFalse(AUTOPLAY_ON_ENTRY_ALLOWED)
    def test_viewport_standards(self):
        dims = {(v["width"], v["height"]) for v in VIEWPORT_STANDARDS}
        self.assertEqual(dims, {(390, 844), (709, 1266), (768, 1024), (1366, 768), (1920, 1080)})
        masters = [v for v in VIEWPORT_STANDARDS if v["is_master"]]
        self.assertEqual(len(masters), 1)
        self.assertEqual((masters[0]["width"], masters[0]["height"]), (709, 1266))
    def test_default_registry_exact_capacity(self):
        reg = AssetRegistry.create_default_capacity()
        s = reg.capacity_summary()
        self.assertEqual(s["collections"], 6)
        self.assertEqual(s["environments"], 66)
        self.assertEqual(s["graphic_assets"], 264)
        self.assertEqual(s["acoustic_stems"], 21)
        self.assertEqual(s["stories"], 13)
        self.assertEqual(s["guided_sessions"], 5)
        self.assertEqual(s["affirmation_sessions"], 3)
        self.assertEqual(s["reset_3am_sessions"], 1)
        self.assertEqual(s["connected_asset_slots"], 0)
        self.assertEqual(s["unconnected_asset_slots"], s["total_asset_slots"])
    def test_guided_session_canonical_names(self):
        reg = AssetRegistry.create_default_capacity()
        names = [g.canonical_name for g in sorted(reg.guided_sessions.values(), key=lambda x: x.display_order)]
        self.assertEqual(names, ["The Body Sanctuary", "Unwind the Day", "Sleep Talk Down", "Guided Sleep Meditation", "Guided Sleep Hypnosis"])
    def test_zero_fabricated_names_and_urls(self):
        reg = AssetRegistry.create_default_capacity()
        for env in reg.environments.values(): self.assertIsNone(env.name)
        for col in reg.collections.values(): self.assertIsNone(col.name)
        for stem in reg.stems.values(): self.assertIsNone(stem.name)
        for slot in reg.iter_all_slots():
            self.assertIsNone(slot.r2_url)
            self.assertEqual(slot.status, SLOT_STATUS_UNCONNECTED)
    def test_local_media_paths_and_traversal(self):
        from aneira_sleep_suite.governance import validate_media_url
        for path in ("/static/sleep-suite/assets/stems/stem-01.wav","assets/stems/stem-01.wav"):
            self.assertEqual(validate_media_url(path),(True,"CONNECTED"))
        for path in ("/static/../private","assets/../x","/static/%2e%2e/private","/static/%252e%252e/private","/static/..\\private","http://example.com/file.wav","//example.com/static/x"):
            self.assertFalse(validate_media_url(path)[0],path)

    def test_url_validation_and_allowlist(self):
        self.assertEqual(validate_media_url(None), (True, SLOT_STATUS_UNCONNECTED))
        self.assertEqual(validate_media_url("http://insecure.example.com/a.mp3")[0], False)
        self.assertEqual(validate_media_url("fixture://test/a.mp3", allow_fixture_scheme=False)[0], False)
        self.assertEqual(validate_media_url("fixture://test/a.mp3", allow_fixture_scheme=True), (True, "TEST_FIXTURE_URI"))
        self.assertEqual(validate_media_url("https://cdn.aneiraapp.com/a.m4a", allowed_hosts=["cdn.aneiraapp.com"]), (True, "CONNECTED"))
        self.assertEqual(validate_media_url("https://evil.example.com/a.m4a", allowed_hosts=["cdn.aneiraapp.com"])[0], False)
    def test_free_text_no_censorship(self):
        raw = "3am fucking bullshit anxiety mix 🌧️ — don't censor me!"
        self.assertEqual(normalize_free_text(raw), raw)
        self.assertEqual(normalize_free_text("abc\x00def"), "abcdef")


class TestRegistryExtensibility(unittest.TestCase):
    def test_add_update_reorganize_remove(self):
        reg = AssetRegistry.create_default_capacity(allowed_r2_hosts=["media.aneiraapp.com"])
        reg.add_collection(EnvironmentCollection(collection_id="COL-07", display_order=7, name="Custom"))
        reg.add_environment(EnvironmentRecord(environment_id="ENV-067", collection_id="COL-07", display_order=67, name="Test Env"))
        reg.reorganize_environment("ENV-067", "COL-01", new_display_order=99)
        self.assertEqual(reg.environments["ENV-067"].collection_id, "COL-01")
        reg.remove_collection("COL-07")
        self.assertNotIn("COL-07", reg.collections)
        with self.assertRaises(RegistryError): reg.remove_collection("COL-01")
        slot = reg.get_slot_by_id("STEM-01-AUDIO")
        reg.connect_asset_url(slot, "https://media.aneiraapp.com/stems/rain.m4a")
        self.assertTrue(slot.is_connected())
        reg.connect_asset_url(slot, None)
        self.assertFalse(slot.is_connected())
        reg.add_stem(AcousticStem(stem_id="STEM-22", display_order=22, slot=AssetSlot("STEM-22-AUDIO", "audio_stem")))
        self.assertEqual(len(reg.stems), 22)
        reg.remove_stem("STEM-22")
        self.assertEqual(len(reg.stems), 21)
        env01_gfx = list(reg.environments["ENV-001"].graphic_layer_ids)
        self.assertEqual(len(env01_gfx), 4)
        reg.remove_environment("ENV-001", remove_graphics=True)
        for gid in env01_gfx: self.assertNotIn(gid, reg.graphics)


class TestPlaybackAndTimer(unittest.TestCase):
    def test_entry_opens_library_idle_and_no_autoplay(self):
        clock = FakeClock()
        engine = PlaybackEngine(member_id="m1", clock=clock)
        self.assertEqual(engine.active_module, "sleep_suite_library")
        self.assertEqual(engine.state, PlaybackState.IDLE)
        engine.navigate("story_time_sleep_stories")
        self.assertEqual(engine.state, PlaybackState.IDLE)
    def test_nine_timer_slots_unconfigured_by_default(self):
        clock = FakeClock()
        engine = PlaybackEngine(member_id="m1", clock=clock)
        self.assertEqual(len(engine.timer.slots), 9)
        for slot in engine.timer.slots.values():
            self.assertIsNone(slot.duration_seconds)
            self.assertIsNone(slot.label)
        with self.assertRaises(ValueError): engine.timer.select_slot("TIMER-01")
    def test_missing_asset_handling(self):
        clock = FakeClock()
        engine = PlaybackEngine(member_id="m1", clock=clock)
        unconnected = AssetSlot(asset_id="STORY-01-NARRATION", asset_type="audio_narration", r2_url=None)
        snap = engine.load_and_play(content_id="STORY-01", primary_slot=unconnected)
        self.assertEqual(snap.state, PlaybackState.ASSET_UNAVAILABLE)
    def test_fixture_rejected_without_flag(self):
        clock = FakeClock()
        engine = PlaybackEngine(member_id="m1", clock=clock)
        fx = make_fixture_audio_slot("STORY-01-NARRATION", 300.0)
        snap = engine.load_and_play(content_id="STORY-01", primary_slot=fx, allow_fixture=False)
        self.assertEqual(snap.state, PlaybackState.ERROR)
    def test_play_pause_resume_restart_seek_and_remembered_position(self):
        clock = FakeClock()
        cleaned = []
        engine = PlaybackEngine(member_id="m1", clock=clock, on_cleanup=lambda: cleaned.append(1))
        fx = make_fixture_audio_slot("STORY-01-NARRATION", 1000.0)
        snap = engine.load_and_play(content_id="STORY-01", primary_slot=fx, duration_seconds=1000.0, allow_fixture=True)
        self.assertEqual(snap.state, PlaybackState.PLAYING)
        clock.advance(42.5)
        snap = engine.pause()
        self.assertEqual(snap.state, PlaybackState.PAUSED)
        self.assertAlmostEqual(snap.position_seconds, 42.5)
        self.assertAlmostEqual(engine.remembered_positions["STORY-01"], 42.5)
        clock.advance(100.0)
        snap = engine.resume()
        self.assertAlmostEqual(snap.position_seconds, 42.5)
        clock.advance(7.5)
        self.assertAlmostEqual(engine.snapshot().position_seconds, 50.0)
        engine.set_volumes(narration=0.6, ambient=0.25)
        self.assertAlmostEqual(engine.snapshot().position_seconds, 50.0)
        self.assertEqual(engine.state, PlaybackState.PLAYING)
        engine.restart()
        self.assertAlmostEqual(engine.snapshot().position_seconds, 0.0)
        clock.advance(10.0)
        engine.stop(reason="user_stopped", completed=False)
        self.assertAlmostEqual(engine.remembered_positions["STORY-01"], 10.0)
        self.assertEqual(len(cleaned), 1)
        self.assertEqual(len(engine.session_logs), 1)
        snap2 = engine.load_and_play(content_id="STORY-01", primary_slot=fx, duration_seconds=1000.0, allow_fixture=True)
        self.assertAlmostEqual(snap2.position_seconds, 10.0)
    def test_timer_accuracy_and_progressive_fade(self):
        clock = FakeClock()
        engine = PlaybackEngine(member_id="m1", clock=clock)
        engine.timer.configure_slot("TIMER-01", 100, label="Test 100s")
        engine.timer.select_slot("TIMER-01")
        engine.fade_out_seconds = 20.0
        engine.fade_curve = FadeCurve.LINEAR
        fx = make_fixture_audio_slot("GUIDED-01-NARRATION", 600.0)
        engine.load_and_play(content_id="GUIDED-01", primary_slot=fx, duration_seconds=600.0, allow_fixture=True)
        clock.advance(80.0)
        snap = engine.tick()
        self.assertEqual(snap.state, PlaybackState.FADING_OUT)
        self.assertAlmostEqual(snap.timer_remaining_seconds, 20.0)
        clock.advance(10.0)
        snap = engine.tick()
        self.assertAlmostEqual(snap.effective_fade_gain, 0.5, places=3)
        clock.advance(10.0)
        snap = engine.tick()
        self.assertEqual(snap.state, PlaybackState.STOPPED)
        self.assertTrue(engine.session_logs[-1].completed)
    def test_continuous_all_night_never_expires(self):
        clock = FakeClock()
        engine = PlaybackEngine(member_id="m1", clock=clock)
        engine.timer.set_continuous()
        fx = make_fixture_audio_slot("STEM-01-AUDIO", 60.0)
        engine.load_and_play(content_id="STEM-01", primary_slot=fx, duration_seconds=60.0, allow_fixture=True)
        clock.advance(8 * 3600)
        snap = engine.tick()
        self.assertEqual(snap.state, PlaybackState.PLAYING)
        self.assertIsNone(snap.timer_remaining_seconds)
    def test_interruption_recovery_and_backgrounding(self):
        clock = FakeClock()
        engine = PlaybackEngine(member_id="m1", clock=clock)
        fx = make_fixture_audio_slot("AFF-01-SPOKEN", 300.0)
        engine.load_and_play(content_id="AFF-01", primary_slot=fx, duration_seconds=300.0, allow_fixture=True)
        clock.advance(15.0)
        engine.handle_interruption("incoming_call")
        self.assertEqual(engine.state, PlaybackState.INTERRUPTED)
        clock.advance(60.0)
        engine.recover_from_interruption(should_resume=True)
        self.assertEqual(engine.state, PlaybackState.PLAYING)
        self.assertAlmostEqual(engine.snapshot().position_seconds, 15.0)
        self.assertEqual(engine.interruption_count, 1)
        engine.set_background_state(True)
        self.assertTrue(engine.in_background)
        engine.set_background_state(False)
        self.assertFalse(engine.in_background)
    def test_fade_curves_bounds(self):
        for curve in FadeCurve:
            self.assertAlmostEqual(compute_fade_gain(0.0, curve), 1.0)
            self.assertAlmostEqual(compute_fade_gain(1.0, curve), 0.0)
            mid = compute_fade_gain(0.5, curve)
            self.assertGreater(mid, 0.0)
            self.assertLess(mid, 1.0)


class TestPersonalSoundMixer(unittest.TestCase):
    def test_channel_independence(self):
        clock = FakeClock()
        mixer = PersonalSoundMixer(clock=clock)
        mixer.set_channel_sound(0, primary_stem_id="STEM-01")
        mixer.set_channel_sound(1, primary_stem_id="STEM-02")
        mixer.start_all_configured()
        ch1_start = mixer.channels[1].started_at
        ch1_rev = mixer.channels[1].revision
        self.assertTrue(mixer.channels[1].is_playing)
        clock.advance(25.0)
        mixer.set_channel_sound(0, primary_stem_id="STEM-05", secondary_stem_id="STEM-06", update_secondary=True, crossfade_balance=0.4)
        mixer.set_channel_volume(0, 0.85)
        mixer.set_channel_noise(0, NoiseColor.BROWN, 0.3, masking_enabled=True)
        mixer.set_channel_warmth(0, AdaptiveWarmthConfig(enabled=True, cutoff_hz=1800.0, warmth_depth=0.6))
        mixer.set_channel_effects(0, ProceduralEffectConfig(enabled=True, stereo_drift_hz=0.02))
        self.assertTrue(mixer.channels[1].is_playing)
        self.assertEqual(mixer.channels[1].started_at, ch1_start)
        self.assertEqual(mixer.channels[1].revision, ch1_rev)
    def test_save_rename_update_restore_mix(self):
        mixer = PersonalSoundMixer()
        mixer.set_master_volume(0.8)
        mixer.set_channel_sound(0, primary_stem_id="STEM-01")
        mixer.set_channel_volume(0, 0.65)
        mixer.set_channel_noise(2, NoiseColor.GREEN, 0.25, masking_enabled=True)
        mix = mixer.save_mix(member_id="m1", name="Heavy Rain & Fucking Quiet", notes="Unfiltered note")
        self.assertEqual(mix.name, "Heavy Rain & Fucking Quiet")
        mixer.rename_mix(mix.mix_id, "Midnight Rain Sanctuary")
        self.assertEqual(mixer.saved_mixes[mix.mix_id].name, "Midnight Rain Sanctuary")
        mixer.set_channel_volume(0, 0.1)
        mixer.set_channel_noise(2, NoiseColor.PINK, 0.9)
        mixer.restore_mix(mix.mix_id)
        self.assertAlmostEqual(mixer.channels[0].config.volume, 0.65)
        self.assertEqual(mixer.channels[2].config.noise_color, NoiseColor.GREEN)
        mixer.set_channel_volume(0, 0.42)
        mixer.update_mix(mix.mix_id)
        self.assertAlmostEqual(mixer.saved_mixes[mix.mix_id].channels[0].volume, 0.42)
        mixer.stop_all_and_cleanup()
        self.assertEqual(mixer.cleanup_count, 1)


class TestPersonalizedLibraryAndPersistence(unittest.TestCase):
    def test_search_filter_favorites_and_json_roundtrip(self):
        reg = AssetRegistry.create_default_capacity()
        reg.update_environment("ENV-001", name="Obsidian Rain Loft", tags=["rain", "night"])
        with tempfile.TemporaryDirectory() as td:
            adapter = JSONFilePersistenceAdapter(td)
            svc = PersonalizedLibraryService(reg, adapter)
            hits = svc.search("obsidian")
            self.assertEqual(hits["environments"], ["ENV-001"])
            self.assertEqual(len(svc.filter_by_collection("COL-01")), 11)
            self.assertTrue(svc.toggle_favorite_environment("m1", "ENV-001"))
            self.assertTrue(svc.toggle_favorite_session("m1", "GUIDED-01"))
            self.assertTrue(svc.toggle_favorite_story("m1", "STORY-01"))
            svc.remember_environment("m1", "ENV-001")
            svc.save_playback_position("m1", "STORY-01", 321.5)
            svc.update_display_preferences("m1", DisplayPreferences(mode=DisplayMode.OLED, oled_true_black=True))
            svc.update_audio_preferences("m1", AudioPreferences(master_volume=0.7, default_fade_curve=FadeCurve.EXPONENTIAL))
            mixer = PersonalSoundMixer()
            mixer.set_channel_noise(3, NoiseColor.PINK, 0.2)
            mix = mixer.save_mix(member_id="m1", name="3AM Damn Peace")
            svc.upsert_saved_mix("m1", mix)
            reloaded = adapter.get_profile("m1")
            self.assertEqual(reloaded.favorite_environment_ids, ["ENV-001"])
            self.assertEqual(reloaded.last_environment_id, "ENV-001")
            self.assertAlmostEqual(reloaded.playback_positions["STORY-01"], 321.5)
            self.assertEqual(reloaded.display_preferences.mode, DisplayMode.OLED)
            self.assertEqual(reloaded.audio_preferences.default_fade_curve, FadeCurve.EXPONENTIAL)
            self.assertIn(mix.mix_id, reloaded.saved_mixes)
            self.assertEqual(reloaded.saved_mixes[mix.mix_id].channels[3].noise_color, NoiseColor.PINK)
            mix_hits = svc.search("damn peace", member_id="m1")
            self.assertEqual(mix_hits["saved_mixes"], [mix.mix_id])


if __name__ == "__main__":
    unittest.main(verbosity=2)
