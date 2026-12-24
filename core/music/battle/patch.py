"""The executable's part of battle music: the pick of a fight's song (battle_pick.c, its stubs battle_pick.s), its data
block and its seven changes to
the game's code:

* the three calls of the theme function FUN_0030e16c that choose and play a fight's theme (THEME_SITES): the weighing
  of the engaged monsters (FUN_00308744) and player 0's record and play (FUN_002fa778). Each calls its stub, which asks
  what the call named before (the game's function, or monster_phases' wrap of it: the block battle_music_calls) and
  then puts the assigned song in the answer;
* FUN_002fa778's two calls for the theme's level on Speartip Crag, which look for it in the map's queue: its record
  (MAP_RECORD, FUN_00cebbdc) and its fade (MAP_FADE, FUN_00bcce60) come from the queue player 0 plays;
* FUN_00308744's word that keeps Khezu out of the engaged monsters (ENGAGE): 1 when he has a song of his own;
* the quest's music start (FUN_00301bf8, QUEST_START): the fights' songs are cleared before its call of FUN_00301880.
  The playlists' rounds go on from quest to quest, unless the hunter chose Start over or is another one than theirs.

A run calls `patch_executable` once, after monster_phases and the Jukebox's patches, with the queue's build, whose
`numbers()` (build.BattleNumbers) fill the data block. The update's executable only; the version maps carry it to the
other games. The module is shared with Heavenfall Beta, which has no monster_phases."""

from __future__ import annotations

import struct
from collections.abc import Sequence

from core.equipment.layered.layered_sets_save import patch_layered_sets_save
from core.game.executable.blocks import BATTLE_MUSIC_DATA_SIZE, GAME_SYMBOLS, JUKEBOX_SAVE
from core.game.executable.code_space import (
    BASE_ADDRESS, CodeSpaceError, Layout, bl_target, load_layout, note_game_pointers,
)
from core.music.battle.build import BattleBuild, BattleNumbers
from core.music.custom.patch import ensure_custom_songs
from core.music.jukebox.patch import NO_REQUEST, TRACK_ROOM

CODE, CALLS, DATA, STATE = "battle_music", "battle_music_calls", "battle_music_data", "battle_music_state"
PHASES = "monster_phases"               # the block whose wraps may stand at the theme's calls (the full mod's)

THEME = GAME_SYMBOLS["monster_theme"]   # FUN_0030e16c(manager, monster id, &queue, &request)
WEIGH_CALL = 0x309420                   # FUN_00308744: an engaged monster's theme, for its priority
RECORD_CALL = 0x305BF8                  # FUN_002fa778, event 7: the chosen monster's theme noted in the resume table
PLAY_CALL = 0x306394                    # FUN_002fa778, every frame: the chosen monster's theme on player 0
# In battle_music_calls' order (battle_pick.h): the site, its stub, and monster_phases' wrap at it
THEME_SITES = ((WEIGH_CALL, "battle_weigh_stub", "theme_wrap"),
               (RECORD_CALL, "battle_record_stub", "theme_wrap_play"),
               (PLAY_CALL, "battle_play_stub", "theme_wrap_play"))
# FUN_002fa778, Speartip Crag (map 8): FUN_00cebbdc(the map's queue, the request), then FUN_00bcce60's fade in
MAP_RECORD, STRQ_REQUEST = 0x30642C, GAME_SYMBOLS["strq_request"]
MAP_FADE, SOUND_FADE_IN = 0x3064C0, GAME_SYMBOLS["sound_fade_in"]
# FUN_00308744, ids 36 and 37 (Khezu, Red Khezu): `ldr r0, [sp, #0x44]`, 0: he is not engaged
ENGAGE = 0x30914C
LDR_R0_SP_44 = 0xE59D0044
# FUN_00301bf8 (a quest's music starts): its call of FUN_00301880, which empties the monster table
QUEST_START, TABLE_RESET = 0x301C30, GAME_SYMBOLS["monster_table_reset"]

SHARED, LIST = 4, 8                     # battle_pick.h BATTLE_SHARED, BATTLE_LIST


class BattleMusicError(ValueError):
    """The build's numbers do not fit the data block."""


def _word(code: bytes, at: int) -> int | None:
    offset = at - BASE_ADDRESS
    return struct.unpack_from("<I", code, offset)[0] if offset + 4 <= len(code) else None


def _callees(code: bytes, layout: Layout) -> list[int] | None:
    """What each theme site calls, None unless each is the game's function or monster_phases' wrap."""
    found = []
    for site, _, wrap in THEME_SITES:
        callee = bl_target(code, site) if _word(code, site) is not None else None
        if callee != THEME and not (PHASES in layout.blocks and callee == layout.symbol(PHASES, wrap)):
            return None
        found.append(callee)
    return found


def supports(code: bytes, layout: Layout | None = None) -> bool:
    """`code` (the update's executable, canonical) has every instruction the engine replaces: the game's own, or at the
    theme's calls the ones monster_phases leaves. False once patched."""
    return (_word(code, MAP_FADE) is not None and _callees(code, layout or load_layout()) is not None
            and bl_target(code, MAP_RECORD) == STRQ_REQUEST and bl_target(code, MAP_FADE) == SOUND_FADE_IN
            and _word(code, ENGAGE) == LDR_R0_SP_44 and bl_target(code, QUEST_START) == TABLE_RESET)


def _ids(ids: Sequence[int], room: int, what: str) -> bytes:
    if len(ids) > room or any(not 0 < i < 256 for i in ids):
        raise BattleMusicError(f"{what}: {list(ids)} are not at most {room} monster ids")
    return bytes(ids) + bytes(room - len(ids))


def data_block(numbers: BattleNumbers) -> bytes:
    """The block battle_music_data (battle_pick.h struct battle_data)."""
    if len(numbers.requests) != TRACK_ROOM:
        raise BattleMusicError(f"{len(numbers.requests)} tracks' requests, not {TRACK_ROOM}")
    if numbers.silent == NO_REQUEST:
        raise BattleMusicError("the battle queue has no silent marker")
    if len(numbers.shared_rows) > SHARED:
        raise BattleMusicError(f"{len(numbers.shared_rows)} shared rows, room for {SHARED}")
    if numbers.first_custom + numbers.custom_slots > TRACK_ROOM:
        raise BattleMusicError("the custom slots pass the track ids")
    data = struct.pack(f"<{TRACK_ROOM}H", *numbers.requests)
    data += struct.pack("<4H", numbers.silent, numbers.default_track, numbers.first_custom, numbers.custom_slots)
    data += numbers.monster_bits + numbers.map_bits
    data += _ids([i for pair in numbers.shared_rows for i in pair], 2 * SHARED, "shared rows")
    data += _ids(numbers.own_song_only, LIST, "own_song_only")
    data += _ids(numbers.map_queue_themes, LIST, "map_queue_themes")
    if len(data) != BATTLE_MUSIC_DATA_SIZE:
        raise BattleMusicError(f"{DATA} holds {BATTLE_MUSIC_DATA_SIZE} bytes, made {len(data)}")
    return data


def place_saved_block(code: bytes, layout: Layout) -> bytes:
    """`code` with the Layered Sets' save, whose files hold the assignments, when no earlier patch placed it (a run
    without Layered Gear)."""
    return patch_layered_sets_save(code, layout)


def patch_executable(code: bytes, build: BattleBuild, layout: Layout | None = None) -> bytes:
    """`code` (the update's executable) with the saved block's files, the player's own songs' reader and the engine for
    `build`. Refuses an executable where a site holds another instruction (another version, or patched already) and one
    without the Jukebox, whose playlists the fights read."""
    layout = layout or load_layout()
    if not supports(code, layout):
        raise CodeSpaceError("unexpected code at a fight's music: battle music needs the update's executable, patched "
                             "once")
    saved = layout.block(JUKEBOX_SAVE)
    if code[saved.address - BASE_ADDRESS:saved.end - BASE_ADDRESS] != saved.data:
        raise CodeSpaceError("the jukebox's block is not in the executable: patch_jukebox comes first")
    callees = _callees(code, layout)
    out = bytearray(place_saved_block(code, layout))
    ensure_custom_songs(out, layout)
    calls = struct.pack(f"<{len(callees)}I", *callees)
    layout.place(out, CODE)
    layout.place(out, CALLS, calls)
    note_game_pointers(layout.address(CALLS), calls)
    layout.place(out, DATA, data_block(build.numbers()))
    layout.reserve(out, STATE)
    for (site, stub, _), callee in zip(THEME_SITES, callees, strict=True):
        layout.hook(out, site, layout.symbol(CODE, stub), calls=callee)
    layout.hook(out, MAP_RECORD, layout.symbol(CODE, "battle_map_record"), calls=STRQ_REQUEST)
    layout.hook(out, MAP_FADE, layout.symbol(CODE, "battle_fade_stub"), calls=SOUND_FADE_IN)
    layout.hook(out, ENGAGE, layout.symbol(CODE, "battle_engage_stub"), original=struct.pack("<I", LDR_R0_SP_44))
    layout.hook(out, QUEST_START, layout.symbol(CODE, "battle_quest_start"), calls=TABLE_RESET)
    return bytes(out)


__all__ = ["BattleMusicError", "CALLS", "CODE", "DATA", "ENGAGE", "MAP_FADE", "MAP_RECORD", "PLAY_CALL", "QUEST_START",
           "RECORD_CALL", "STATE", "THEME_SITES", "WEIGH_CALL", "data_block", "patch_executable", "place_saved_block",
           "supports"]
