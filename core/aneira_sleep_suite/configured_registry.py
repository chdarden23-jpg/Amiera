"""Load owner-maintained registry; no fabricated media or names."""
import json
from pathlib import Path
from . import models as m
from .registry import AssetRegistry, RegistryError
from .governance import validate_media_url

CONFIG = Path(__file__).resolve().parent.parent / "config"

def load_registry(config=CONFIG):
    integration = json.loads((config / "r2_integration_template.json").read_text())
    manifest = json.loads((config / "r2_asset_registry.json").read_text())
    registry = AssetRegistry(allowed_r2_hosts=integration["allowed_r2_hosts"])

    def slot(value):
        if value is None:
            return None
        raw = dict(value)
        if raw.get("origin", "approved_slot") != "approved_slot":
            raise RegistryError("Non-approved media is not a production slot.")
        valid, status = validate_media_url(raw.get("r2_url"), allowed_hosts=registry.allowed_r2_hosts)
        if not valid:
            raise RegistryError("Invalid configured media URL.")
        raw["origin"] = m.ContentOrigin.APPROVED_SLOT
        raw["status"] = status
        return m.AssetSlot(**raw)

    def records(key, cls, identifier, slots=(), origins=False, module=False):
        result = {}
        for value in manifest[key]:
            raw = dict(value)
            for name in slots:
                if name in raw:
                    raw[name] = slot(raw[name])
            if origins:
                raw["origin"] = m.ContentOrigin(raw.get("origin", "approved_slot"))
                if raw["origin"] != m.ContentOrigin.APPROVED_SLOT:
                    raise RegistryError("Non-approved content cannot be published.")
            if module:
                raw["module_id"] = m.ModuleId(raw["module_id"])
            if key == "ocean_night_sky_scenes":
                raw["visual_layer_slots"] = [slot(s) for s in raw["visual_layer_slots"]]
            item = cls(**raw)
            result[getattr(item, identifier)] = item
        return result

    registry.collections = records("collections", m.EnvironmentCollection, "collection_id")
    registry.environments = records("environments", m.EnvironmentRecord, "environment_id")
    registry.graphics = records("graphics", m.GraphicLayerAsset, "asset_id", ("slot",))
    registry.stems = records("stems", m.AcousticStem, "stem_id", ("slot",))
    registry.stories = records("stories", m.StorySlot, "story_id", ("narration_slot","default_ambient_slot","cover_slot"), True)
    registry.guided_sessions = records("guided_sessions", m.GuidedSessionSlot, "session_id", ("narration_slot","ambient_slot","artwork_slot"), True, True)
    registry.affirmations = records("affirmations", m.AffirmationSessionSlot, "session_id", ("spoken_slot","ambient_slot"), True)
    registry.ocean_night_sky_scenes = records("ocean_night_sky_scenes", m.OceanNightSkyScene, "scene_id", ("acoustic_slot",))
    if manifest.get("reset_3am"):
        raw = dict(manifest["reset_3am"])
        for key in ("narration_slot","ambient_slot","artwork_slot"):
            raw[key] = slot(raw.get(key))
        raw["origin"] = m.ContentOrigin(raw.get("origin","approved_slot"))
        if raw["origin"] != m.ContentOrigin.APPROVED_SLOT:
            raise RegistryError("Non-approved reset content cannot be published.")
        registry.reset_3am = m.Reset3AMSlot(**raw)
    registry.storage_mode = manifest.get("storage_mode")
    registry.static_prefix = manifest.get("static_prefix")
    registry.interface_artwork = [
        {**entry, "slot": slot(entry["slot"]).to_dict()}
        for entry in manifest.get("interface_artwork", [])
    ]
    return registry
