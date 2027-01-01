"""Personalized Sleep Library service (search, filtering, favorites, preferences).

Zero censorship or vocabulary restrictions on member search queries, mix names, or notes.
"""
from __future__ import annotations

from typing import Dict, List, Optional

from .governance import normalize_free_text
from .models import (
    AudioPreferences,
    DisplayPreferences,
    EnvironmentRecord,
    MemberSleepProfile,
    SavedMix,
)
from .persistence import SleepSuitePersistencePort
from .registry import AssetRegistry


class PersonalizedLibraryService:
    def __init__(self, registry: AssetRegistry, persistence: SleepSuitePersistencePort):
        self.registry = registry
        self.persistence = persistence

    def search(self, query: str, *, member_id: Optional[str] = None, collection_id: Optional[str] = None) -> Dict[str, List[str]]:
        """Case-insensitive substring search across environments, stories, guided, affirmations, and saved mixes."""
        q = normalize_free_text(query).strip().lower()
        env_hits: List[str] = []
        for env in sorted(self.registry.environments.values(), key=lambda x: x.display_order):
            if collection_id and env.collection_id != collection_id:
                continue
            haystack = " ".join(filter(None, [env.environment_id, env.name, env.subtitle, *env.tags])).lower()
            if not q or q in haystack:
                env_hits.append(env.environment_id)

        story_hits: List[str] = []
        for st in sorted(self.registry.stories.values(), key=lambda x: x.display_order):
            haystack = " ".join(filter(None, [st.story_id, st.title, st.narrator, st.synopsis, *st.tags])).lower()
            if not q or q in haystack:
                story_hits.append(st.story_id)

        guided_hits: List[str] = []
        for gs in sorted(self.registry.guided_sessions.values(), key=lambda x: x.display_order):
            haystack = " ".join(filter(None, [gs.session_id, gs.canonical_name, gs.notes])).lower()
            if not q or q in haystack:
                guided_hits.append(gs.session_id)

        aff_hits: List[str] = []
        for af in sorted(self.registry.affirmations.values(), key=lambda x: x.display_order):
            haystack = " ".join(filter(None, [af.session_id, af.title])).lower()
            if not q or q in haystack:
                aff_hits.append(af.session_id)

        mix_hits: List[str] = []
        if member_id:
            profile = self.persistence.get_profile(member_id)
            for mix in profile.saved_mixes.values():
                haystack = f"{mix.name} {mix.notes}".lower()
                if not q or q in haystack:
                    mix_hits.append(mix.mix_id)

        return {
            "environments": env_hits,
            "stories": story_hits,
            "guided_sessions": guided_hits,
            "affirmations": aff_hits,
            "saved_mixes": mix_hits,
        }

    def filter_by_collection(self, collection_id: str) -> List[EnvironmentRecord]:
        return [
            e for e in sorted(self.registry.environments.values(), key=lambda x: x.display_order)
            if e.collection_id == collection_id and e.enabled
        ]

    def toggle_favorite_environment(self, member_id: str, environment_id: str) -> bool:
        profile = self.persistence.get_profile(member_id)
        if environment_id in profile.favorite_environment_ids:
            profile.favorite_environment_ids.remove(environment_id)
            is_fav = False
        else:
            profile.favorite_environment_ids.append(environment_id)
            is_fav = True
        self.persistence.save_profile(profile)
        return is_fav

    def toggle_favorite_session(self, member_id: str, session_id: str) -> bool:
        profile = self.persistence.get_profile(member_id)
        if session_id in profile.favorite_session_ids:
            profile.favorite_session_ids.remove(session_id)
            is_fav = False
        else:
            profile.favorite_session_ids.append(session_id)
            is_fav = True
        self.persistence.save_profile(profile)
        return is_fav

    def toggle_favorite_story(self, member_id: str, story_id: str) -> bool:
        profile = self.persistence.get_profile(member_id)
        if story_id in profile.favorite_story_ids:
            profile.favorite_story_ids.remove(story_id)
            is_fav = False
        else:
            profile.favorite_story_ids.append(story_id)
            is_fav = True
        self.persistence.save_profile(profile)
        return is_fav

    def remember_environment(self, member_id: str, environment_id: str) -> None:
        profile = self.persistence.get_profile(member_id)
        profile.last_environment_id = environment_id
        self.persistence.save_profile(profile)

    def save_playback_position(self, member_id: str, content_id: str, position_seconds: float) -> None:
        profile = self.persistence.get_profile(member_id)
        profile.playback_positions[content_id] = max(0.0, float(position_seconds))
        self.persistence.save_profile(profile)

    def upsert_saved_mix(self, member_id: str, mix: SavedMix) -> None:
        profile = self.persistence.get_profile(member_id)
        profile.saved_mixes[mix.mix_id] = mix
        self.persistence.save_profile(profile)

    def update_display_preferences(self, member_id: str, prefs: DisplayPreferences) -> MemberSleepProfile:
        profile = self.persistence.get_profile(member_id)
        profile.display_preferences = prefs
        self.persistence.save_profile(profile)
        return profile

    def update_audio_preferences(self, member_id: str, prefs: AudioPreferences) -> MemberSleepProfile:
        profile = self.persistence.get_profile(member_id)
        profile.audio_preferences = prefs
        self.persistence.save_profile(profile)
        return profile
