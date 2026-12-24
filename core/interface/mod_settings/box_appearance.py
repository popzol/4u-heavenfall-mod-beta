"""Change Appearance at an item box away from home (option `box_equipment`).

The box's line 6 opens the hunter's edit screen, which binds the ten root groups of the layout ui415 (FUN_005976a8,
its table GAME_SYMBOLS `appearance_binds`). Only the rooms' areas load that layout: their stage lists name it and their
map ARCs hold it. A town area's layouts are the lobby's (FUN_00c0ff8c, from core_lobby.arc, loaded with the town) and
its stage list's (FUN_00c10ce8, the table STAGE_LISTS: per stage kind a list of layout paths and one of screen bytes,
or none); a path whose file no loaded ARC holds is read as a null file and faults (FUN_00c0f474 reads its +0x64), so a
list may name ui415 only where an ARC holds it. Here every town area gets it:

* `lobby_files`: each language's core_lobby.arc gets the room's ui415 (ROOM_ARC's) and the textures it names that the
  room's ARC holds (the others are core_common's), the textures first: a layout binds its textures by path as the
  archive loads. A room's map ARC still holds its
  own copy: an archive whose entry's path is registered already only takes a reference to the first, so the rooms load
  the lobby's;
* `patch_stage_lists` (block `box_appearance_lists`; interface/stage_lists.py): every stage kind whose game's list lacks
  ui415 (KINDS_WITHOUT) gets that list with ui415 after the others, or a list of ui415 alone for a kind without one; its
  screen byte is the rooms'. Before or after the other patches of the table.

The box's menu offers Change Appearance where ui415's groups are loaded (mod_options.c `mod_box_count`): an area these
lists do not reach keeps the six lines. The two halves go together (pipeline.py: `box_appearance`).
"""

from collections.abc import Mapping

from core.game.files import game_layout
from core.game.executable.blocks import BOX_APPEARANCE_LISTS_SIZE
from core.game.executable.code_space import Layout
from core.game.files.arc import ArcEntry, parse_arc, write_arc
from core.game.files.gui.lyt import LYT_TYPE_HASH, Layout as LytLayout
from core.game.files.gui.tex import TEX_TYPE_HASH
from core.interface.hud.build import GameFiles
from core.interface.stage_lists import AddedLayout, patch_lists, supports_lists

BLOCK = "box_appearance_lists"
LAYOUT_NAME = "ui415"                       # the hunter's edit screen (pages, colours, camera)
LAYOUT_PATH = "lyt\\lobby\\ui415"           # its path in the stage lists (the language is put in front when loaded)
ROOM_ARC = "v00a01_map.arc"                 # a room's map ARC: ui415 and its lobby textures
LOBBY_ARC = "core_lobby.arc"                # loaded with the town, before any stage list (FUN_00b7e290)

KINDS_WITH = (3, 5, 7, 8, 10, 16)           # the kinds whose game's list names ui415 (the rooms)
APPEARANCE = AddedLayout(LAYOUT_PATH, room_index=6, kinds_with=KINDS_WITH, block=BLOCK, size=BOX_APPEARANCE_LISTS_SIZE)
KINDS_WITHOUT = APPEARANCE.kinds_without


class BoxAppearanceError(ValueError):
    """The game's files are not what the copy expects."""


# ---- the RomFS: ui415 in the lobby's ARC

def _layout_entry(arc, lang: str, layout_path: str = LAYOUT_PATH) -> ArcEntry | None:
    name = game_layout.entry(lang, layout_path)
    return next((e for e in arc.entries if e.type_hash == LYT_TYPE_HASH and e.name == name), None)


def add_appearance_layout(target_raw: bytes, room_raw: bytes, lang: str, layout_path: str = LAYOUT_PATH) -> bytes:
    """The ARC `target_raw` with the room's ui415 (`room_raw`, the same language's room ARC) at its end, and before it
    every texture that layout names which the room's ARC holds and the target lacks, in the room's order. An ARC that
    already holds ui415 is returned as it is. `layout_path` names another layout the same way (the Quest Board's
    ui413, gameplay/caravan_hall/layout.py)."""
    target, room = parse_arc(target_raw), parse_arc(room_raw)
    if _layout_entry(target, lang, layout_path) is not None:
        return target_raw
    layout = _layout_entry(room, lang, layout_path)
    if layout is None:
        raise BoxAppearanceError(f"{lang}'s room ARC has no {layout_path}")
    named = set(LytLayout(layout.data).textures)
    held = {e.name for e in target.entries if e.type_hash == TEX_TYPE_HASH}
    copied = [e for e in room.entries if e.type_hash == TEX_TYPE_HASH and e.name in named and e.name not in held]
    target.entries += [ArcEntry(e.name, e.type_hash, e.data, e.flags) for e in (*copied, layout)]
    return write_arc(target)


def lobby_files(rom: GameFiles, files: Mapping[str, bytes] | None = None) -> dict[str, bytes]:
    """(RomFS path -> ARC) of each language's core_lobby.arc with the room's ui415 (`add_appearance_layout`), added to
    the copy in `files` (an earlier step's) or to the game's; the room's ARC is read the same way."""
    files = files or {}
    out = {}
    for lang in game_layout.languages():
        room_path, path = game_layout.lang_arc(lang, ROOM_ARC), game_layout.lang_arc(lang, LOBBY_ARC)
        room = files.get(room_path) or rom.read(room_path)
        out[path] = add_appearance_layout(files.get(path) or rom.read(path), room, lang)
    return out


# ---- the executable: every town area's stage list names ui415

def supports_stage_lists(code: bytes) -> bool:
    """`code` (canonical) has the stage lists as the game or the other patches leave them, none of KINDS_WITHOUT's
    naming ui415 (stage_lists.supports_lists)."""
    return supports_lists(code, APPEARANCE)


def patch_stage_lists(code: bytes, layout: Layout | None = None) -> bytes:
    """`code` with every stage kind of KINDS_WITHOUT loading ui415 too (stage_lists.patch_lists). Refuses an executable
    whose lists are not as `supports_stage_lists` wants (patched already, or another game)."""
    return patch_lists(code, APPEARANCE, layout)


def stage_layouts(kind: int) -> tuple[str, ...]:
    """The layouts this module adds to stage kind `kind`'s list (the game GUI's pool check counts them)."""
    return (LAYOUT_NAME,) if kind in KINDS_WITHOUT else ()


__all__ = ["BLOCK", "KINDS_WITH", "KINDS_WITHOUT", "LOBBY_ARC", "BoxAppearanceError", "add_appearance_layout",
           "lobby_files", "patch_stage_lists", "stage_layouts", "supports_stage_lists"]
