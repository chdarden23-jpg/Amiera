"""Centralized, dynamic Cloudflare R2 asset registry for ANEIRA Sleep Suite.

Preserves exact existing capacity without inventing replacement names or artwork:
- 6 environment collections
- 66 immersive environments
- 264 graphical assets (4 layers x 66 environments)
- 21 selectable acoustic stems
- 13 sleep story approved slots
- 5 guided sleep session approved slots
- 3 sleep affirmation approved slots
- Configurable Ocean & Night Sky scene slots
- 1 3 AM Reset approved slot
"""
from __future__ import annotations

from dataclasses import asdict
from typing import Any, Dict, Iterable, List, Optional

from .governance import (
    EXPECTED_ACOUSTIC_STEM_COUNT,
    EXPECTED_AFFIRMATION_SESSION_COUNT,
    EXPECTED_COLLECTION_COUNT,
    EXPECTED_ENVIRONMENT_COUNT,
    EXPECTED_GUIDED_SESSION_NAMES,
    EXPECTED_STORY_COUNT,
    GRAPHIC_LAYER_ROLES,
    SLOT_STATUS_UNCONNECTED,
    validate_media_url,
)
from .models import (
    AcousticStem,
    AffirmationSessionSlot,
    AssetSlot,
    ContentOrigin,
    EnvironmentCollection,
    EnvironmentRecord,
    GraphicLayerAsset,
    GuidedSessionSlot,
    ModuleId,
    OceanNightSkyScene,
    Reset3AMSlot,
    StorySlot,
)


class RegistryError(ValueError):
    """Raised when a registry invariant is violated."""


class AssetRegistry:
    def __init__(self, *, allowed_r2_hosts: Optional[Iterable[str]] = None, allow_fixture_uris: bool = False):
        self.allowed_r2_hosts = list(allowed_r2_hosts) if allowed_r2_hosts is not None else None
        self.allow_fixture_uris = allow_fixture_uris

        self.collections: Dict[str, EnvironmentCollection] = {}
        self.environments: Dict[str, EnvironmentRecord] = {}
        self.graphics: Dict[str, GraphicLayerAsset] = {}
        self.stems: Dict[str, AcousticStem] = {}
        self.stories: Dict[str, StorySlot] = {}
        self.guided_sessions: Dict[str, GuidedSessionSlot] = {}
        self.affirmations: Dict[str, AffirmationSessionSlot] = {}
        self.ocean_night_sky_scenes: Dict[str, OceanNightSkyScene] = {}
        self.reset_3am: Optional[Reset3AMSlot] = None

    @classmethod
    def create_default_capacity(
        cls,
        *,
        allowed_r2_hosts: Optional[Iterable[str]] = None,
        allow_fixture_uris: bool = False,
        ocean_sky_slot_count: int = 2,
    ) -> "AssetRegistry":
        """Build registry with exact owner-specified capacity and unconnected R2 slots."""
        reg = cls(allowed_r2_hosts=allowed_r2_hosts, allow_fixture_uris=allow_fixture_uris)

        # 6 environment collections
        for c_idx in range(1, EXPECTED_COLLECTION_COUNT + 1):
            cid = f"COL-{c_idx:02d}"
            reg.collections[cid] = EnvironmentCollection(
                collection_id=cid,
                display_order=c_idx,
                name=None,
                description=None,
            )

        # 66 environments + 264 graphical assets (4 depth layers per environment)
        envs_per_col = EXPECTED_ENVIRONMENT_COUNT // EXPECTED_COLLECTION_COUNT
        gfx_counter = 1
        for e_idx in range(1, EXPECTED_ENVIRONMENT_COUNT + 1):
            col_num = min(((e_idx - 1) // envs_per_col) + 1, EXPECTED_COLLECTION_COUNT)
            cid = f"COL-{col_num:02d}"
            eid = f"ENV-{e_idx:03d}"
            layer_ids: List[str] = []
            for z, role in enumerate(GRAPHIC_LAYER_ROLES, start=1):
                gid = f"GFX-{gfx_counter:03d}"
                gfx_counter += 1
                slot = AssetSlot(
                    asset_id=gid,
                    asset_type="graphic_layer",
                    r2_url=None,
                    r2_key_hint=f"sleep-suite/environments/{eid.lower()}/{role}.webp",
                    status=SLOT_STATUS_UNCONNECTED,
                    origin=ContentOrigin.APPROVED_SLOT,
                    notes=f"Unconnected owner slot for {eid} {role} layer (no generated art).",
                )
                reg.graphics[gid] = GraphicLayerAsset(
                    asset_id=gid,
                    environment_id=eid,
                    layer_role=role,
                    z_index=z,
                    slot=slot,
                    fit_mode="contain",
                )
                layer_ids.append(gid)

            reg.environments[eid] = EnvironmentRecord(
                environment_id=eid,
                collection_id=cid,
                display_order=e_idx,
                name=None,
                graphic_layer_ids=layer_ids,
            )

        # 21 selectable acoustic stems
        for s_idx in range(1, EXPECTED_ACOUSTIC_STEM_COUNT + 1):
            sid = f"STEM-{s_idx:02d}"
            reg.stems[sid] = AcousticStem(
                stem_id=sid,
                display_order=s_idx,
                name=None,
                slot=AssetSlot(
                    asset_id=f"{sid}-AUDIO",
                    asset_type="audio_stem",
                    r2_url=None,
                    r2_key_hint=f"sleep-suite/stems/{sid.lower()}.m4a",
                    status=SLOT_STATUS_UNCONNECTED,
                    origin=ContentOrigin.APPROVED_SLOT,
                    notes="Unconnected owner stem slot.",
                ),
            )

        # 13 sleep story approved slots (separate from proposed manuscripts)
        for st_idx in range(1, EXPECTED_STORY_COUNT + 1):
            stid = f"STORY-{st_idx:02d}"
            reg.stories[stid] = StorySlot(
                story_id=stid,
                display_order=st_idx,
                title=None,
                narration_slot=AssetSlot(
                    asset_id=f"{stid}-NARRATION",
                    asset_type="audio_narration",
                    r2_url=None,
                    r2_key_hint=f"sleep-suite/stories/{stid.lower()}/narration.m4a",
                    status=SLOT_STATUS_UNCONNECTED,
                    origin=ContentOrigin.APPROVED_SLOT,
                ),
                default_ambient_slot=AssetSlot(
                    asset_id=f"{stid}-AMBIENT",
                    asset_type="audio_ambient",
                    r2_url=None,
                    r2_key_hint=f"sleep-suite/stories/{stid.lower()}/ambient.m4a",
                    status=SLOT_STATUS_UNCONNECTED,
                    origin=ContentOrigin.APPROVED_SLOT,
                ),
                cover_slot=AssetSlot(
                    asset_id=f"{stid}-COVER",
                    asset_type="graphic_cover",
                    r2_url=None,
                    r2_key_hint=f"sleep-suite/stories/{stid.lower()}/cover.webp",
                    status=SLOT_STATUS_UNCONNECTED,
                    origin=ContentOrigin.APPROVED_SLOT,
                ),
                origin=ContentOrigin.APPROVED_SLOT,
                proposed_manuscript_id=f"PROP-STORY-{st_idx:02d}",
            )

        # 5 guided sleep session approved slots
        guided_module_map = {
            "The Body Sanctuary": ModuleId.GUIDED_SLEEP_MEDITATION,
            "Unwind the Day": ModuleId.SLEEP_TALK_DOWN,
            "Sleep Talk Down": ModuleId.SLEEP_TALK_DOWN,
            "Guided Sleep Meditation": ModuleId.GUIDED_SLEEP_MEDITATION,
            "Guided Sleep Hypnosis": ModuleId.GUIDED_SLEEP_HYPNOSIS,
        }
        for g_idx, g_name in enumerate(EXPECTED_GUIDED_SESSION_NAMES, start=1):
            gsid = f"GUIDED-{g_idx:02d}"
            slug = g_name.lower().replace(" ", "-")
            reg.guided_sessions[gsid] = GuidedSessionSlot(
                session_id=gsid,
                module_id=guided_module_map[g_name],
                canonical_name=g_name,
                display_order=g_idx,
                narration_slot=AssetSlot(
                    asset_id=f"{gsid}-NARRATION",
                    asset_type="audio_narration",
                    r2_url=None,
                    r2_key_hint=f"sleep-suite/guided/{slug}/narration.m4a",
                    status=SLOT_STATUS_UNCONNECTED,
                    origin=ContentOrigin.APPROVED_SLOT,
                ),
                ambient_slot=AssetSlot(
                    asset_id=f"{gsid}-AMBIENT",
                    asset_type="audio_ambient",
                    r2_url=None,
                    r2_key_hint=f"sleep-suite/guided/{slug}/ambient.m4a",
                    status=SLOT_STATUS_UNCONNECTED,
                    origin=ContentOrigin.APPROVED_SLOT,
                ),
                artwork_slot=AssetSlot(
                    asset_id=f"{gsid}-ART",
                    asset_type="graphic_cover",
                    r2_url=None,
                    r2_key_hint=f"sleep-suite/guided/{slug}/art.webp",
                    status=SLOT_STATUS_UNCONNECTED,
                    origin=ContentOrigin.APPROVED_SLOT,
                ),
                origin=ContentOrigin.APPROVED_SLOT,
                proposed_script_id=f"PROP-GUIDED-{g_idx:02d}",
            )

        # 3 sleep affirmation session approved slots
        for a_idx in range(1, EXPECTED_AFFIRMATION_SESSION_COUNT + 1):
            aid = f"AFF-{a_idx:02d}"
            reg.affirmations[aid] = AffirmationSessionSlot(
                session_id=aid,
                display_order=a_idx,
                title=None,
                spoken_slot=AssetSlot(
                    asset_id=f"{aid}-SPOKEN",
                    asset_type="audio_affirmation",
                    r2_url=None,
                    r2_key_hint=f"sleep-suite/affirmations/{aid.lower()}/spoken.m4a",
                    status=SLOT_STATUS_UNCONNECTED,
                    origin=ContentOrigin.APPROVED_SLOT,
                ),
                ambient_slot=AssetSlot(
                    asset_id=f"{aid}-AMBIENT",
                    asset_type="audio_ambient",
                    r2_url=None,
                    r2_key_hint=f"sleep-suite/affirmations/{aid.lower()}/ambient.m4a",
                    status=SLOT_STATUS_UNCONNECTED,
                    origin=ContentOrigin.APPROVED_SLOT,
                ),
                origin=ContentOrigin.APPROVED_SLOT,
                proposed_script_id=f"PROP-AFF-{a_idx:02d}",
            )

        # Ocean & Night Sky configurable slots (default 2: Ocean, Night Sky — extensible)
        for o_idx in range(1, ocean_sky_slot_count + 1):
            oid = f"ONS-{o_idx:02d}"
            layers = [
                AssetSlot(
                    asset_id=f"{oid}-LAYER-{z}",
                    asset_type="graphic_layer",
                    r2_url=None,
                    r2_key_hint=f"sleep-suite/ocean-night-sky/{oid.lower()}/layer-{z}.webp",
                    status=SLOT_STATUS_UNCONNECTED,
                    origin=ContentOrigin.APPROVED_SLOT,
                )
                for z in range(1, 5)
            ]
            reg.ocean_night_sky_scenes[oid] = OceanNightSkyScene(
                scene_id=oid,
                display_order=o_idx,
                name=None,
                visual_layer_slots=layers,
                acoustic_slot=AssetSlot(
                    asset_id=f"{oid}-AUDIO",
                    asset_type="audio_ambient",
                    r2_url=None,
                    r2_key_hint=f"sleep-suite/ocean-night-sky/{oid.lower()}/ambient.m4a",
                    status=SLOT_STATUS_UNCONNECTED,
                    origin=ContentOrigin.APPROVED_SLOT,
                ),
            )

        # 3 AM Reset independent slot
        reg.reset_3am = Reset3AMSlot(
            session_id="RESET3AM-01",
            title="3 AM Reset",
            narration_slot=AssetSlot(
                asset_id="RESET3AM-01-NARRATION",
                asset_type="audio_narration",
                r2_url=None,
                r2_key_hint="sleep-suite/reset-3am/narration.m4a",
                status=SLOT_STATUS_UNCONNECTED,
                origin=ContentOrigin.APPROVED_SLOT,
            ),
            ambient_slot=AssetSlot(
                asset_id="RESET3AM-01-AMBIENT",
                asset_type="audio_ambient",
                r2_url=None,
                r2_key_hint="sleep-suite/reset-3am/ambient.m4a",
                status=SLOT_STATUS_UNCONNECTED,
                origin=ContentOrigin.APPROVED_SLOT,
            ),
            artwork_slot=AssetSlot(
                asset_id="RESET3AM-01-ART",
                asset_type="graphic_cover",
                r2_url=None,
                r2_key_hint="sleep-suite/reset-3am/art.webp",
                status=SLOT_STATUS_UNCONNECTED,
                origin=ContentOrigin.APPROVED_SLOT,
            ),
            origin=ContentOrigin.APPROVED_SLOT,
            proposed_script_id="PROP-RESET3AM-01",
        )

        return reg

    # --- Dynamic CRUD without reconstructing the application ---

    def connect_asset_url(self, slot: AssetSlot, r2_url: Optional[str], *, checksum_sha256: Optional[str] = None, duration_seconds: Optional[float] = None) -> AssetSlot:
        ok, status = validate_media_url(
            r2_url,
            allowed_hosts=self.allowed_r2_hosts,
            allow_fixture_scheme=self.allow_fixture_uris,
        )
        if not ok:
            raise RegistryError(f"Invalid URL for {slot.asset_id}: {status}")
        slot.r2_url = r2_url.strip() if isinstance(r2_url, str) and r2_url.strip() else None
        slot.status = status
        if checksum_sha256 is not None:
            slot.checksum_sha256 = checksum_sha256
        if duration_seconds is not None:
            slot.duration_seconds = duration_seconds
        return slot

    def add_collection(self, collection: EnvironmentCollection) -> None:
        if collection.collection_id in self.collections:
            raise RegistryError(f"Duplicate collection_id: {collection.collection_id}")
        self.collections[collection.collection_id] = collection

    def remove_collection(self, collection_id: str, *, reassign_to: Optional[str] = None) -> None:
        if collection_id not in self.collections:
            raise RegistryError(f"Unknown collection_id: {collection_id}")
        members = [e for e in self.environments.values() if e.collection_id == collection_id]
        if members:
            if reassign_to is None or reassign_to not in self.collections or reassign_to == collection_id:
                raise RegistryError(f"Collection {collection_id} still contains {len(members)} environments; pass valid reassign_to")
            for env in members:
                env.collection_id = reassign_to
        del self.collections[collection_id]

    def add_environment(self, env: EnvironmentRecord) -> None:
        if env.environment_id in self.environments:
            raise RegistryError(f"Duplicate environment_id: {env.environment_id}")
        if env.collection_id not in self.collections:
            raise RegistryError(f"Unknown collection_id: {env.collection_id}")
        self.environments[env.environment_id] = env

    def update_environment(self, environment_id: str, **updates: Any) -> EnvironmentRecord:
        if environment_id not in self.environments:
            raise RegistryError(f"Unknown environment_id: {environment_id}")
        env = self.environments[environment_id]
        if "collection_id" in updates and updates["collection_id"] not in self.collections:
            raise RegistryError(f"Unknown target collection_id: {updates['collection_id']}")
        for key, value in updates.items():
            if not hasattr(env, key):
                raise RegistryError(f"Invalid EnvironmentRecord field: {key}")
            setattr(env, key, value)
        return env

    def remove_environment(self, environment_id: str, *, remove_graphics: bool = True) -> None:
        if environment_id not in self.environments:
            raise RegistryError(f"Unknown environment_id: {environment_id}")
        env = self.environments.pop(environment_id)
        if remove_graphics:
            for gid in env.graphic_layer_ids:
                self.graphics.pop(gid, None)

    def reorganize_environment(self, environment_id: str, new_collection_id: str, new_display_order: Optional[int] = None) -> EnvironmentRecord:
        updates: Dict[str, Any] = {"collection_id": new_collection_id}
        if new_display_order is not None:
            updates["display_order"] = new_display_order
        return self.update_environment(environment_id, **updates)

    def add_stem(self, stem: AcousticStem) -> None:
        if stem.stem_id in self.stems:
            raise RegistryError(f"Duplicate stem_id: {stem.stem_id}")
        self.stems[stem.stem_id] = stem

    def remove_stem(self, stem_id: str) -> None:
        if stem_id not in self.stems:
            raise RegistryError(f"Unknown stem_id: {stem_id}")
        del self.stems[stem_id]

    def get_slot_by_id(self, asset_id: str) -> Optional[AssetSlot]:
        for g in self.graphics.values():
            if g.slot.asset_id == asset_id:
                return g.slot
        for s in self.stems.values():
            if s.slot.asset_id == asset_id:
                return s.slot
        for st in self.stories.values():
            for sl in (st.narration_slot, st.default_ambient_slot, st.cover_slot):
                if sl and sl.asset_id == asset_id:
                    return sl
        for gs in self.guided_sessions.values():
            for sl in (gs.narration_slot, gs.ambient_slot, gs.artwork_slot):
                if sl and sl.asset_id == asset_id:
                    return sl
        for af in self.affirmations.values():
            for sl in (af.spoken_slot, af.ambient_slot):
                if sl and sl.asset_id == asset_id:
                    return sl
        for ons in self.ocean_night_sky_scenes.values():
            for sl in (*ons.visual_layer_slots, ons.acoustic_slot):
                if sl and sl.asset_id == asset_id:
                    return sl
        if self.reset_3am:
            for sl in (self.reset_3am.narration_slot, self.reset_3am.ambient_slot, self.reset_3am.artwork_slot):
                if sl and sl.asset_id == asset_id:
                    return sl
        return None

    def iter_all_slots(self) -> List[AssetSlot]:
        slots: List[AssetSlot] = []
        slots.extend(g.slot for g in self.graphics.values())
        slots.extend(s.slot for s in self.stems.values())
        for st in self.stories.values():
            slots.extend(sl for sl in (st.narration_slot, st.default_ambient_slot, st.cover_slot) if sl)
        for gs in self.guided_sessions.values():
            slots.extend(sl for sl in (gs.narration_slot, gs.ambient_slot, gs.artwork_slot) if sl)
        for af in self.affirmations.values():
            slots.extend(sl for sl in (af.spoken_slot, af.ambient_slot) if sl)
        for ons in self.ocean_night_sky_scenes.values():
            slots.extend(ons.visual_layer_slots)
            slots.append(ons.acoustic_slot)
        if self.reset_3am:
            slots.extend(sl for sl in (self.reset_3am.narration_slot, self.reset_3am.ambient_slot, self.reset_3am.artwork_slot) if sl)
        return slots

    def capacity_summary(self) -> Dict[str, int]:
        all_slots = self.iter_all_slots()
        return {
            "collections": len(self.collections),
            "environments": len(self.environments),
            "graphic_assets": len(self.graphics),
            "acoustic_stems": len(self.stems),
            "stories": len(self.stories),
            "guided_sessions": len(self.guided_sessions),
            "affirmation_sessions": len(self.affirmations),
            "ocean_night_sky_scenes": len(self.ocean_night_sky_scenes),
            "reset_3am_sessions": 1 if self.reset_3am else 0,
            "total_asset_slots": len(all_slots),
            "connected_asset_slots": sum(1 for sl in all_slots if sl.is_connected()),
            "unconnected_asset_slots": sum(1 for sl in all_slots if not sl.is_connected()),
        }

    def export_manifest_dict(self) -> Dict[str, Any]:
        return {
            **({"storage_mode": self.storage_mode, "static_prefix": self.static_prefix,
                "interface_artwork": self.interface_artwork} if getattr(self, "storage_mode", None) else {}),
            "summary": {**self.capacity_summary(), **({"interface_artwork_assets": len(self.interface_artwork)}
                if getattr(self, "storage_mode", None) else {})},
            "collections": [asdict(c) for c in sorted(self.collections.values(), key=lambda x: x.display_order)],
            "environments": [asdict(e) for e in sorted(self.environments.values(), key=lambda x: x.display_order)],
            "graphics": [
                {**asdict(g), "slot": g.slot.to_dict()}
                for g in sorted(self.graphics.values(), key=lambda x: (x.environment_id, x.z_index))
            ],
            "stems": [
                {**asdict(s), "slot": s.slot.to_dict()}
                for s in sorted(self.stems.values(), key=lambda x: x.display_order)
            ],
            "stories": [
                {
                    **asdict(st),
                    "origin": st.origin.value,
                    "narration_slot": st.narration_slot.to_dict(),
                    "default_ambient_slot": st.default_ambient_slot.to_dict() if st.default_ambient_slot else None,
                    "cover_slot": st.cover_slot.to_dict() if st.cover_slot else None,
                }
                for st in sorted(self.stories.values(), key=lambda x: x.display_order)
            ],
            "guided_sessions": [
                {
                    **asdict(gs),
                    "module_id": gs.module_id.value,
                    "origin": gs.origin.value,
                    "narration_slot": gs.narration_slot.to_dict(),
                    "ambient_slot": gs.ambient_slot.to_dict() if gs.ambient_slot else None,
                    "artwork_slot": gs.artwork_slot.to_dict() if gs.artwork_slot else None,
                }
                for gs in sorted(self.guided_sessions.values(), key=lambda x: x.display_order)
            ],
            "affirmations": [
                {
                    **asdict(af),
                    "origin": af.origin.value,
                    "spoken_slot": af.spoken_slot.to_dict(),
                    "ambient_slot": af.ambient_slot.to_dict() if af.ambient_slot else None,
                }
                for af in sorted(self.affirmations.values(), key=lambda x: x.display_order)
            ],
            "ocean_night_sky_scenes": [
                {
                    **asdict(ons),
                    "visual_layer_slots": [sl.to_dict() for sl in ons.visual_layer_slots],
                    "acoustic_slot": ons.acoustic_slot.to_dict(),
                }
                for ons in sorted(self.ocean_night_sky_scenes.values(), key=lambda x: x.display_order)
            ],
            "reset_3am": {
                **asdict(self.reset_3am),
                "origin": self.reset_3am.origin.value,
                "narration_slot": self.reset_3am.narration_slot.to_dict(),
                "ambient_slot": self.reset_3am.ambient_slot.to_dict() if self.reset_3am.ambient_slot else None,
                "artwork_slot": self.reset_3am.artwork_slot.to_dict() if self.reset_3am.artwork_slot else None,
            } if self.reset_3am else None,
        }
