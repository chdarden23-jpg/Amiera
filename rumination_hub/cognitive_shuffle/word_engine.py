"""Concrete-word bank and anti-clustering scheduler."""
from __future__ import annotations

import random
from dataclasses import dataclass

ALLOWED_DURATIONS_SEC = (90, 120, 180)


@dataclass(frozen=True)
class WordEntry:
    word: str
    category: str
    syllables: int


_WORDS = {
    "kitchen": "kettle:2 ladle:2 colander:3 whisk:1 spatula:3 teapot:2 saucer:2 tray:1 funnel:2 pitcher:2 napkin:2 grater:2",
    "botanical": "acorn:2 fern:1 birch:1 moss:1 pinecone:2 maple:2 cedar:2 clover:2 thistle:2 lichen:2 bamboo:2 sycamore:3",
    "tools": "anvil:2 chisel:2 wrench:1 mallet:2 trowel:2 pliers:2 level:2 clamp:1 awls:1 gimlet:2 pulley:2 rasp:1",
    "architecture": "archway:2 balcony:3 lintel:2 turret:2 porch:1 awning:2 shutter:2 cobble:2 gables:2 trellis:2 chimney:2 pergola:3",
    "textiles": "canvas:2 linen:2 flannel:2 burlap:2 velvet:2 denim:2 tweed:1 satin:2 quilt:1 ribbon:2 tassel:2 thimble:2",
    "geology": "basalt:2 granite:2 pebble:2 quartz:1 slate:1 shale:1 limestone:2 marble:2 pumice:2 flint:1 canyon:2 boulder:2",
    "maritime": "anchor:2 buoy:2 canoe:2 harbor:2 oar:1 compass:2 dinghy:2 rigging:2 rudder:2 dockyard:2 kelp:1 seawall:2",
    "stationery": "binder:2 blotter:2 chalk:1 clipboard:2 crayon:2 easel:2 folder:2 inkwell:2 ledger:2 marker:2 notepad:2 stapler:2",
    "weather_sky": "cirrus:2 drizzle:2 fogbank:2 hailstone:2 horizon:3 isobar:3 mist:1 rainbow:2 snowflake:2 sundial:3 zephyr:2 overcast:3",
    "produce": "apricot:3 radish:2 turnip:2 parsnip:2 walnut:2 chestnut:2 celery:3 squash:1 fennel:2 ginger:2 plum:1 quince:1",
    "everyday_objects": "lantern:2 marbles:2 padlock:2 umbrella:3 basket:2 candle:2 doormat:2 keychain:2 mailbox:2 planter:2 suitcase:2 thermos:2",
}
WORD_BANK = [
    WordEntry(word, category, int(syllables))
    for category, entries in _WORDS.items()
    for word, syllables in (entry.split(":") for entry in entries.split())
]


def _rhyme_key(word: str) -> str:
    return word.lower().strip()[-2:]


def _compatible(first: WordEntry, second: WordEntry) -> bool:
    return (
        first.category != second.category
        and first.word[0].lower() != second.word[0].lower()
        and _rhyme_key(first.word) != _rhyme_key(second.word)
    )


class AntiClusteringScheduler:
    def __init__(self, bank: list[WordEntry] | None = None, seed: int | None = None):
        self.bank = list(bank) if bank is not None else list(WORD_BANK)
        self.rng = random.Random(seed)

    def generate_session(self, count: int = 40) -> list[dict]:
        remaining = list({entry.word.casefold(): entry for entry in self.bank if entry.word}.values())
        self.rng.shuffle(remaining)
        scheduled = []
        while remaining and len(scheduled) < count:
            previous = scheduled[-1] if scheduled else None
            placement = next(
                ((entry, len(scheduled)) for entry in remaining
                 if previous is None or _compatible(previous, entry)),
                None,
            )
            if placement is None:
                placement = next(
                    ((entry, index) for entry in remaining for index in range(len(scheduled))
                     if (index == 0 or _compatible(scheduled[index - 1], entry))
                     and _compatible(entry, scheduled[index])),
                    None,
                )
            if placement is None:
                break
            entry, index = placement
            remaining.remove(entry)
            scheduled.insert(index, entry)
        return [
            {"index": i, "word": entry.word, "category": entry.category, "syllables": entry.syllables}
            for i, entry in enumerate(scheduled)
        ]


def estimate_word_count(duration_sec: int, inter_word_gap_sec: float = 2.4, speech_rate: float = 0.88) -> int:
    avg_spoken_sec = 0.72 / max(0.5, speech_rate)
    return max(5, int(duration_sec / max(1.2, avg_spoken_sec + inter_word_gap_sec)))
