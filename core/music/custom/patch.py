"""The custom songs' resident reader in the executable (the C and
its interface for the rest of the mod: custom_songs.c, custom_songs.h). It hooks nothing: the fights' pick
(core/music/battle/) calls it, and the town's Jukebox may. Shared with Heavenfall Beta."""

from __future__ import annotations

from core.game.executable.blocks import CUSTOM_SONGS_FIRST, CUSTOM_SONGS_SLOTS
from core.game.executable.code_space import BASE_ADDRESS, CodeSpaceError, Layout
from core.music.custom import slots

CODE, STATE = "custom_songs_code", "custom_songs_state"
INDEX_PATH = "sound/bgm/custom/songs.bin"       # custom_songs.c INDEX_PATH, SONG_PATH and SONG_RATE
SONG_PATH = "sound/bgm/custom/c{slot:03d}.mca"
SONG_RATE = 32728


def ensure_custom_songs(code: bytearray, layout: Layout) -> None:
    """The reader in `code` (the update's executable, in place) exactly once, whoever asks first and however often."""
    settings = slots.settings()
    if (settings["first_id"], settings["slots"], settings["path"], settings["index"], settings["rate"]) != (
            CUSTOM_SONGS_FIRST, CUSTOM_SONGS_SLOTS, SONG_PATH, INDEX_PATH, SONG_RATE):
        raise CodeSpaceError(f"{slots.SETTINGS_FILE.name} is not what custom_songs.c was built for")
    block = layout.block(CODE)
    if code[block.address - BASE_ADDRESS:block.end - BASE_ADDRESS] != block.data:
        layout.place(code, CODE)
        layout.reserve(code, STATE)


__all__ = ["CODE", "INDEX_PATH", "SONG_PATH", "SONG_RATE", "STATE", "ensure_custom_songs"]
