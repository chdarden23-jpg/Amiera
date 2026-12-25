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
    "kitchen": "kettle:2 spoon:1 fork:1 knife:1 plate:1 bowl:1 cup:1 tray:1 pan:1 pot:1 napkin:2 mug:1",
    "botanical": "acorn:2 fern:1 leaf:1 moss:1 pinecone:2 maple:2 tree:1 clover:2 rose:1 grass:1 bamboo:2 bush:1",
    "tools": "hammer:2 saw:1 wrench:1 screwdriver:3 shovel:2 pliers:2 ruler:2 tape:1 drill:1 brush:1 scissors:2 ladder:2",
    "architecture": "doorway:2 balcony:3 roof:1 tower:2 porch:1 awning:2 window:2 brick:1 wall:1 fence:1 chimney:2 garage:2",
    "textiles": "blanket:2 sheet:1 towel:2 cloth:1 velvet:2 denim:2 scarf:1 sock:1 quilt:1 ribbon:2 shirt:1 sweater:2",
    "geology": "rock:1 stone:1 pebble:2 sand:1 cliff:1 hill:1 mountain:2 gravel:2 cave:1 mud:1 dirt:1 valley:2",
    "maritime": "anchor:2 boat:1 canoe:2 harbor:2 oar:1 compass:2 sail:1 rope:1 dock:1 ship:1 beach:1 sandcastle:3",
    "stationery": "binder:2 paper:2 chalk:1 clipboard:2 crayon:2 pencil:2 folder:2 notebook:2 eraser:3 marker:2 pen:1 stapler:2",
    "weather_sky": "cloud:1 rain:1 fog:1 snow:1 horizon:3 sun:1 mist:1 rainbow:2 snowflake:2 moon:1 star:1 lightning:2",
    "produce": "apple:2 carrot:2 banana:3 potato:3 tomato:3 orange:2 celery:3 squash:1 grape:1 peach:1 plum:1 pear:1",
    "everyday_objects": "lantern:2 marbles:2 lock:1 umbrella:3 basket:2 candle:2 doormat:2 key:1 mailbox:2 planter:2 suitcase:2 backpack:2",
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
