"""Install only the new owner-requested self-hosted Sleep/Breathing recordings.

Every member-facing entry must describe an actual verified media file. Existing
scene stems, acoustic engines, and narration packs are never replaced.
"""
from pathlib import Path
from hashlib import sha256
import json
import re
import zipfile

PACKAGE_DIR = Path(__file__).resolve().parent / "sleep_optimization"
OWNER_STORY_IDS = ('the_library_after_rain', 'the_cottage_beyond_the_pines', 'the_train_through_the_silver_mountains', 'the_river_of_stars', 'the_garden_beneath_the_moon', 'the_quiet_coast', 'the_palace_above_the_clouds', 'the_village_under_the_northern_lights', 'an_evening_beside_the_nile', 'the_bookshop_at_closing_time')
PACKS = ("aneira_new_audio-ambience.zip","aneira_new_audio-guided.zip","aneira_new_audio-stories.zip") + tuple("owner_story_" + key + ".zip" for key in OWNER_STORY_IDS)
CATALOG = frozenset({"guided","affirmations","stories","soundscapes"})
REQUIRED_SOUNDS = frozenset({"moonlit_frame_drum","forest_wood","hearth_drum","whale_dream"})

def install_aneira_new_audio(root):
    root=Path(root).resolve()
    target=root/"static/audio/aneira-new"
    # Validate all bounded archives before doing any runtime writes.
    all_records=[];payload={};ids=set();total_size=0
    for name in PACKS:
        with zipfile.ZipFile(PACKAGE_DIR/name) as archive:
            entries=archive.infolist()
            names=[entry.filename for entry in entries]
            total_size+=sum(x.file_size for x in entries)
            if len(names)!=len(set(names)) or total_size>80*1024*1024:
                raise RuntimeError("Invalid new audio archive")
            records=json.loads(archive.read("manifest.json"))
            if not isinstance(records,list) or not records:
                raise RuntimeError("Invalid new audio manifest")
            members=set()
            for record in records:
                key=record["id"]
                fname=record["filename"]
                if not re.fullmatch(r"[a-z0-9_]+",key) or key in ids or fname!=key+".m4a":
                    raise RuntimeError("Invalid or duplicate new audio key")
                if record["category"] not in CATALOG or record.get("status")!="complete":
                    raise RuntimeError("Only finished new audio is installable")
                if not isinstance(record["duration_seconds"],(int,float)) or not 0<record["duration_seconds"]<=1800:
                    raise RuntimeError("Invalid new audio duration")
                data=archive.read(fname)
                if sha256(data).hexdigest()!=record["sha256"]:
                    raise RuntimeError("New audio checksum mismatch: "+key)
                ids.add(key);members.add(fname);payload[fname]=data
                all_records.append(record)
            if set(names)!=members|{"manifest.json"}:
                raise RuntimeError("New audio archive contains unexpected files")
    if not REQUIRED_SOUNDS<=ids or not set(OWNER_STORY_IDS)<=ids or {r["category"] for r in all_records}!=CATALOG:
        raise RuntimeError("All four sleep experiences require completed recordings")
    raw=json.dumps(all_records,ensure_ascii=False,separators=(",",":")).encode("utf-8")
    target.mkdir(parents=True,exist_ok=True)
    for name,data in payload.items():
        (target/name).write_bytes(data)
    (target/"manifest.json").write_bytes(raw)
