"""The slots of the player's own songs in the music queues (numbers in
curated/custom_songs.json).

Every build with the Jukebox has the same slots at the end of its queues, used or not: a stream and a request each. The
stream's entry is fixed (stereo, a loop end other than 0), because the game takes a song's length, rate and loop from
the file's own header; no build ships a file at a slot's path. The module is shared with Heavenfall Beta; the Jukebox's
catalogue reads the first id here, so the audio modules are imported inside the function that needs them."""

from __future__ import annotations

import json
from collections.abc import Mapping
from functools import cache

from core.game.data.paths import CURATED_DIR

SETTINGS_FILE = CURATED_DIR / "custom_songs.json"
SOURCE = "custom"
SLOT_DB = 0.0           # every slot's request level: a song is scaled to its level when it is encoded
CODEC = 2               # a stream entry's last word: DSP ADPCM


@cache
def settings() -> Mapping:
    """curated/custom_songs.json."""
    return json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))


def first_id() -> int:
    """The track id of slot 0; no track of the catalogue has it or a later one."""
    return settings()["first_id"]


def slot_count() -> int:
    return settings()["slots"]


def slot_file(slot: int) -> str:
    """The RomFS path of a slot's song ('sound/bgm/custom/c000.mca')."""
    if not 0 <= slot < slot_count():
        raise ValueError(f"slot {slot} is not in 0-{slot_count() - 1}")
    return settings()["path"].format(slot=slot)


def slot_entry(slot: int) -> dict:
    """The slot's stream entry (strq.parse_strq's fields), the same in every build and queue."""
    from core.music.audio.madp import MADP_TYPE_HASH
    from core.music.audio.strq import stream_path
    return {"path": stream_path(slot_file(slot)), "size": 0, "samples": 1, "channels": 2, "rate": settings()["rate"],
            "loop_start": 0, "loop_end": 1, "type_hash": MADP_TYPE_HASH, "unknown": CODEC}


def slot_tracks() -> list[dict]:
    """Every slot, in order, as jukebox/queue.py's jukebox_files takes a track."""
    return [{"id": first_id() + slot, "source": SOURCE, "path": slot_file(slot), "entry": slot_entry(slot),
             "db": SLOT_DB} for slot in range(slot_count())]


__all__ = ["SETTINGS_FILE", "SLOT_DB", "SOURCE", "first_id", "settings", "slot_count", "slot_entry", "slot_file",
           "slot_tracks"]
