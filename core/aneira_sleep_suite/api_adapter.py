"""Mount the package's domain services using ANEIRA's authenticated request port."""
from __future__ import annotations
from dataclasses import asdict
from datetime import datetime, timezone
from math import isfinite
from uuid import uuid4
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from .configured_registry import CONFIG
from .governance import MODULE_IDS, normalize_free_text
from .library import PersonalizedLibraryService
from .models import AudioPreferences, DisplayPreferences, DisplayMode, FadeCurve, SessionLogEntry
from .persistence import deserialize_profile
import json

def bad():
    return HTTPException(422, "Invalid Sleep Suite data.")

def text(value):
    if not isinstance(value, str):
        raise bad()
    return normalize_free_text(value)

def number(value):
    try:
        n=float(value)
    except (ValueError,TypeError):
        raise bad() from None
    if not isfinite(n):
        raise bad()
    return n

def build_fastapi_router(*, registry, persistence_context, get_current_member_id, prefix="/api/sleep-suite"):
    router = APIRouter(prefix=prefix, tags=["ANEIRA Sleep Suite"])
    timer_config = json.loads((CONFIG / "timer_config.json").read_text())
    content_ids = set(registry.environments) | set(registry.stems) | set(registry.stories) | set(registry.guided_sessions) | set(registry.affirmations) | set(registry.ocean_night_sky_scenes)
    if registry.reset_3am: content_ids.add(registry.reset_3am.session_id)

    @router.get("/manifest")
    async def get_manifest(member_id=Depends(get_current_member_id)):
        return registry.export_manifest_dict()

    @router.get("/timer-config")
    async def get_timers(member_id=Depends(get_current_member_id)):
        return timer_config

    @router.get("/profile")
    async def get_profile(request: Request, member_id=Depends(get_current_member_id)):
        async with persistence_context(request, member_id) as p:
            return asdict(p.get_profile(str(member_id)))

    @router.get("/search")
    async def search_library(request: Request, q: str=Query(default=""), collection_id: str|None=None, member_id=Depends(get_current_member_id)):
        async with persistence_context(request, member_id) as p:
            return PersonalizedLibraryService(registry,p).search(text(q), member_id=str(member_id),collection_id=collection_id)

    @router.post("/favorites/{kind}/{content_id}")
    async def toggle_favorite(request: Request,kind: str, content_id: str,member_id=Depends(get_current_member_id)):
        lookup = {"environment":(registry.environments,"toggle_favorite_environment"),
                  "session":({**registry.guided_sessions,**registry.affirmations},"toggle_favorite_session"),
                  "story":(registry.stories,"toggle_favorite_story")}
        if kind not in lookup or content_id not in lookup[kind][0]:
            raise HTTPException(404,"Content not found.")
        async with persistence_context(request, member_id,write=True) as p:
            service=PersonalizedLibraryService(registry,p)
            favorited=getattr(service,lookup[kind][1])(str(member_id),content_id)
            return {"content_id":content_id,"favorited":favorited,"profile":asdict(p.get_profile(str(member_id)))}

    @router.put("/preferences/display")
    async def put_display(request:Request,payload:dict,member_id=Depends(get_current_member_id)):
        async with persistence_context(request,member_id,write=True) as p:
            raw=asdict(p.get_profile(str(member_id)).display_preferences)
            raw.update({k:v for k,v in payload.items() if k in raw})
            try:
                raw["mode"]=DisplayMode(raw["mode"])
                for k in ("dim_opacity","ember_intensity","amber_intensity"): raw[k]=number(raw[k])
                prefs=DisplayPreferences(**raw)
            except (ValueError,TypeError):
                raise bad() from None
            updated=PersonalizedLibraryService(registry,p).update_display_preferences(str(member_id),prefs)
            return asdict(updated.display_preferences)

    @router.put("/preferences/audio")
    async def put_audio(request:Request,payload:dict,member_id=Depends(get_current_member_id)):
        async with persistence_context(request,member_id,write=True) as p:
            raw=asdict(p.get_profile(str(member_id)).audio_preferences)
            raw.update({k:v for k,v in payload.items() if k in raw})
            try:
                raw["default_fade_curve"]=FadeCurve(raw["default_fade_curve"])
                for k in ("master_volume","narration_volume","ambient_volume"): raw[k]=number(raw[k])
                raw["default_fade_out_seconds"]=int(raw["default_fade_out_seconds"])
                prefs=AudioPreferences(**raw)
            except (TypeError,ValueError,OverflowError):
                raise bad() from None
            updated=PersonalizedLibraryService(registry,p).update_audio_preferences(str(member_id),prefs)
            return asdict(updated.audio_preferences)

    @router.put("/remember/environment/{environment_id}")
    async def remember_environment(request:Request,environment_id:str,member_id=Depends(get_current_member_id)):
        if environment_id not in registry.environments: raise HTTPException(404,"Environment not found.")
        async with persistence_context(request,member_id,write=True) as p:
            PersonalizedLibraryService(registry,p).remember_environment(str(member_id),environment_id)
            return asdict(p.get_profile(str(member_id)))

    @router.put("/position/{content_id}")
    async def put_position(request:Request,content_id:str,payload:dict,member_id=Depends(get_current_member_id)):
        if content_id not in content_ids: raise HTTPException(404,"Content not found.")
        position=number(payload.get("position_seconds"))
        async with persistence_context(request,member_id,write=True) as p:
            PersonalizedLibraryService(registry,p).save_playback_position(str(member_id),content_id,position)
            return {"content_id":content_id,"position_seconds":max(0.0,position)}

    @router.post("/mixes")
    @router.put("/mixes/{mix_id}")
    async def put_mix(request:Request,payload:dict,mix_id:str|None=None,member_id=Depends(get_current_member_id)):
        async with persistence_context(request,member_id,write=True) as p:
            profile=p.get_profile(str(member_id))
            original=profile.saved_mixes.get(mix_id) if mix_id else None
            if mix_id and original is None: raise HTTPException(404,"Mix not found.")
            key=mix_id or str(uuid4())
            now=datetime.now(timezone.utc).isoformat()
            raw={**(asdict(original) if original else {}),**payload}
            raw.update(mix_id=key,member_id=str(member_id),name=text(raw.get("name","")),
                       notes=text(raw.get("notes","")),created_at_iso=original.created_at_iso if original else now,updated_at_iso=now)
            channels=raw.get("channels")
            if not isinstance(channels,list) or len(channels)!=4 or any(not isinstance(c,dict) for c in channels): raise bad()
            if any(type(c.get("channel_index")) is not int for c in channels) or sorted(c["channel_index"] for c in channels)!=[0,1,2,3]: raise bad()
            for c in channels:
                if any(c.get(k) is not None and c[k] not in registry.stems for k in ("primary_stem_id","secondary_stem_id")): raise bad()
                for k in ("volume","crossfade_balance","noise_level"):
                    if k in c: c[k]=number(c[k])
                c["channel_id"]=f"CH-{c['channel_index']+1}"
            raw["master_volume"]=number(raw.get("master_volume",.75))
            try:
                mix=deserialize_profile({"member_id":str(member_id),"saved_mixes":{key:raw}}).saved_mixes[key]
            except (KeyError,ValueError,TypeError):
                raise bad() from None
            PersonalizedLibraryService(registry,p).upsert_saved_mix(str(member_id),mix)
            return asdict(mix)

    @router.delete("/mixes/{mix_id}")
    async def delete_mix(request:Request,mix_id:str,member_id=Depends(get_current_member_id)):
        async with persistence_context(request,member_id,write=True) as p:
            profile=p.get_profile(str(member_id))
            if mix_id not in profile.saved_mixes: raise HTTPException(404,"Mix not found.")
            del profile.saved_mixes[mix_id];p.save_profile(profile)
            return {"deleted":mix_id}

    @router.get("/session-logs")
    async def get_logs(request:Request,member_id=Depends(get_current_member_id)):
        async with persistence_context(request,member_id,logs=True) as p:
            return [asdict(e) for e in p.list_session_logs(str(member_id))]

    @router.post("/session-logs")
    async def add_log(request:Request,payload:dict,member_id=Depends(get_current_member_id)):
        if payload.get("module_id") not in MODULE_IDS or payload.get("content_id") not in content_ids: raise bad()
        raw={k:payload[k] for k in ("module_id","content_id","started_at_iso","ended_at_iso","elapsed_seconds","timer_slot_id","continuous_all_night","completed","interruption_count","end_reason") if k in payload}
        try:
            raw["elapsed_seconds"]=max(0.0,number(raw.get("elapsed_seconds",0)))
            entry=SessionLogEntry(log_id=str(uuid4()),member_id=str(member_id),**raw)
        except (ValueError, TypeError):
            raise bad() from None
        async with persistence_context(request,member_id,write=True) as p:
            p.append_session_log(entry)
            return asdict(entry)

    return router
