"""The Jukebox's row on the START menu's third page: what its screens need
to open in any place of the towns and halls, not only in the rooms.

The row itself is interface/mod_settings/touch_rows.c's and what it opens jukebox_menu.c's jukebox_open. The screens are
the game's list ui443, which it loads only in the rooms and beside Dundorma's Song Select: their stage lists name it and
their map ARCs hold it. A town area's layouts are the lobby's (core_lobby.arc, loaded with the town) and its stage
list's (FUN_00c10ce8, the table STAGE_LISTS); a path whose file no loaded ARC holds is read as a null file and faults,
so the two halves go together or neither, with the row (`supports_start_row`):

* `song_list_files`: each language's core_lobby.arc gets the room's ui443 (interface/mod_settings/box_appearance.py does
  the same with ui415). It names no texture the lobby's or the common ARC lacks. Before the single-screen steps, which
  arrange the copy as the room's;
* `patch_song_lists` (block `jukebox_lists`; interface/stage_lists.py): every stage kind whose game's list lacks ui443
  (KINDS_WITHOUT) gets a copy of its list with ui443 last, so the earlier layouts keep their places; a kind without a
  list gets one of ui443 alone. Its screen byte is the rooms' (the touch screen). Before or after the other patches of
  the table.
"""

from __future__ import annotations

from collections.abc import Mapping

from core.game.executable.blocks import JUKEBOX_LISTS, JUKEBOX_LISTS_SIZE
from core.game.executable.code_space import CodeSpaceError, Layout, bl_target
from core.game.files import game_layout
from core.interface.hud.build import GameFiles
from core.interface.mod_settings.box_appearance import LOBBY_ARC, ROOM_ARC, add_appearance_layout
from core.interface.mod_settings.touch_rows import patch_jukebox_row
from core.interface.stage_lists import AddedLayout, patch_lists, supports_lists
from core.music.jukebox.menu_patch import HOUSEKEEPER_LINES, LINES_CALL

LAYOUT_NAME = "ui443"                       # the Gallery's and the Song Select's list
LAYOUT_PATH = "lyt\\lobby\\ui443"           # its path in the stage lists (the language is put in front when loaded)
KINDS_WITH = (3, 5, 7, 10, 14, 16)          # the kinds whose game's list names it: the rooms, Dundorma's Song Select
SONG_LIST = AddedLayout(LAYOUT_PATH, room_index=5, kinds_with=KINDS_WITH, block=JUKEBOX_LISTS, size=JUKEBOX_LISTS_SIZE)
KINDS_WITHOUT = SONG_LIST.kinds_without


# ---- the RomFS: ui443 in the lobby's ARC

def song_list_files(rom: GameFiles, files: Mapping[str, bytes] | None = None) -> dict[str, bytes]:
    """(RomFS path -> ARC) of each language's core_lobby.arc with the room's ui443, added to the copy in `files` (an
    earlier step's) or to the game's; the room's ARC is read the same way."""
    files = files or {}
    out = {}
    for lang in game_layout.languages():
        room, path = game_layout.lang_arc(lang, ROOM_ARC), game_layout.lang_arc(lang, LOBBY_ARC)
        out[path] = add_appearance_layout(files.get(path) or rom.read(path), files.get(room) or rom.read(room), lang,
                                          LAYOUT_PATH)
    return out


# ---- the executable: every town area's stage list names ui443

def supports_song_lists(code: bytes) -> bool:
    """`code` has the stage lists as the game or the other patches leave them, none of KINDS_WITHOUT's naming ui443
    (stage_lists.supports_lists)."""
    return supports_lists(code, SONG_LIST)


def patch_song_lists(code: bytes, layout: Layout | None = None) -> bytes:
    """`code` with every stage kind of KINDS_WITHOUT loading ui443 too (stage_lists.patch_lists). Refuses an executable
    whose lists are not as `supports_song_lists` wants."""
    return patch_lists(code, SONG_LIST, layout)


def stage_layouts(kind: int) -> tuple[str, ...]:
    """The layouts this module adds to stage kind `kind`'s list (the game GUI's pool check counts them)."""
    return (LAYOUT_NAME,) if kind in KINDS_WITHOUT else ()


# ---- the row: both halves of the executable

def supports_start_row(code: bytes) -> bool:
    """The Jukebox's row can go into `code`, of a mod that has Mod Settings' page and the Jukebox: its stage lists can
    load the screens' layout everywhere."""
    return supports_song_lists(code)


def patch_start_row(code: bytes, layout: Layout | None = None, launcher: bool = False) -> bytes:
    """`code`, which has Mod Settings' page and the Jukebox (build.patch_executable), with the Jukebox's row on the page
    (touch_rows.patch_jukebox_row; `launcher`: an Android build's) and its screens' layout loaded in every place. The
    run must also write `song_list_files`."""
    if bl_target(code, LINES_CALL) in (None, HOUSEKEEPER_LINES):
        raise CodeSpaceError("the Jukebox's row needs an executable build.patch_executable has patched")
    return patch_jukebox_row(patch_song_lists(code, layout), layout, launcher)


__all__ = ["KINDS_WITH", "KINDS_WITHOUT", "LAYOUT_PATH", "patch_song_lists", "patch_start_row", "song_list_files",
           "stage_layouts", "supports_song_lists", "supports_start_row"]
