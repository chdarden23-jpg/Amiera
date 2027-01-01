# ANEIRA Sleep Suite — Core Architecture

## Design Principles
1. **Independent Premium Ecosystem**: Unified state, isolated per-tool audio engines, modular routes across 11 functional modules.
2. **Entry Invariant**: Always opens into `sleep_suite_library` in `idle` state. Audio **never** starts automatically upon entry or navigation.
3. **Zero Fabricated Media**: Every R2 media slot defaults to `r2_url: null` and `status: "UNCONNECTED_OWNER_SLOT"`. Missing URLs are intentional connection slots, not engineering defects.
4. **Zero Unauthorized Censorship**: Member free text (search queries, custom mix names, mix notes) is preserved verbatim with zero vocabulary filtering. Only NUL bytes are stripped for driver safety; escaping is performed at rendering/SQL boundaries.
5. **Approved vs. Proposed Separation**: Approved content slots (`STORY-01..13`, `GUIDED-01..05`, `AFF-01..03`, `RESET3AM-01`) live independently of `written_content/` (`PROP-*` IDs). Proposed manuscripts never auto-overwrite approved content.
6. **Zero Competing Infrastructure**: No auth system and no production database are bundled. Persistence binds via `SleepSuitePersistencePort` and `api_adapter.build_fastapi_router` accepts host-injected `get_current_member_id`.

## Modules (11)
- `sleep_suite_library` (entry hub)
- `story_time_sleep_stories` (13 stories, ~4h 30m target)
- `sleep_talk_down` (includes *Unwind the Day*, *Sleep Talk Down*)
- `guided_sleep_meditation` (includes *The Body Sanctuary*, *Guided Sleep Meditation*)
- `guided_sleep_hypnosis` (includes *Guided Sleep Hypnosis*)
- `sleep_affirmations` (3 spoken affirmation sessions)
- `sleep_and_soundscapes` (6 collections, 66 environments, 264 graphic layers, 21 stems)
- `ocean_and_night_sky` (fullscreen atmospheric depth layers + Dim/Ember/Amber/OLED display modes)
- `reset_3am` (independent nighttime awakening reset)
- `personal_sound_mixer` (4-channel isolated mixer, masking, brown/pink/green noise, warmth, procedural effects)
- `personalized_sleep_library` (search, filter, favorites, mixes, remembered state, preferences)
