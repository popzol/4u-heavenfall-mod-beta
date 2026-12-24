"""The layouts a town area loads besides the lobby's: the game's table of stage lists (FUN_00c10ce8's, STAGE_LISTS), per
stage kind a list of layout paths and one of screen bytes, or none.

A path whose file no loaded ARC holds is read as a null file and faults (FUN_00c0f474 reads its +0x64), so a list may
name a layout only where an ARC holds it. Four changes write these lists:

* the item box's ui415 (interface/mod_settings/box_appearance.py) and the Jukebox's ui443 (music/jukebox/start_row.py),
  both with `patch_lists`: every stage kind whose game's list lacks the layout gets a copy of its list with it last, so
  the earlier layouts keep their places, or a list of it alone; its screen byte is the rooms' list's;
* the Quest Board's ui413 in the villages (gameplay/caravan_hall/village_lists.py), which copies them the same way;
* single-screen mode, which moves layouts to the top screen by their byte in the game's lists: `move_in_copies` gives
  the lists copied before it the same byte (B784).

They work in any order: a copy is made of the entry as it is found, with what an earlier patch added. The game's paths
are written as the block's own strings (LISTS): MH4G holds its strings at other places and byte alignments, where no
word-wise pair can reach them, so its lists' pointers are unreadable words in the canonical image (B785).
"""

from __future__ import annotations

import struct
from dataclasses import dataclass

from core.game.executable.code_space import BASE_ADDRESS, CodeSpaceError, Layout, load_layout, note_game_pointers

STAGE_LISTS = 0xFB8088                      # FUN_00c10ce8's table: per stage kind (layout paths, screen bytes)
STAGE_ENTRY = 8
STAGE_KINDS = 17
ROOM_LIST = (0xEFE05C, 0xEFE088)            # the rooms' list (kinds 3, 5, 7, 10, 16): it names every layout added here
LIST_END = 0xFF                             # the byte after a list's screen bytes
TOP_SCREEN = 0                              # a screen byte: 0 the top screen, 1 the touch screen
MAX_PATHS = 16
# The game's screen bytes of each kind that has a list: (address, how many)
GAME_SCREENS = {1: (0xEFE054, 4), 3: (0xEFE088, 10), 5: (0xEFE088, 10), 7: (0xEFE088, 10), 8: (0xEFE0B0, 6),
                9: (0xEFE03C, 2), 10: (0xEFE088, 10), 12: (0xEFE054, 4), 13: (0xEFE0C8, 3), 14: (0xEFE0F0, 5),
                15: (0xEFE0D4, 1), 16: (0xEFE088, 10)}
# The game's lists of the kinds that are no room: (layout path, screen byte); a kind that is not here has none
_HALL = (("lyt\\lobby\\ui460", 0), ("lyt\\lobby\\ui495", 1), ("lyt\\lobby\\ui496", 0), ("lyt\\lobby\\ui413", 1))
LISTS = {
    1: _HALL,
    8: (("lyt\\lobby\\ui470", 0), ("lyt\\lobby\\ui471", 0), ("lyt\\lobby\\ui472", 0), ("lyt\\lobby\\cat\\ui480", 0),
        ("lyt\\lobby\\cat\\ui481", 1), ("lyt\\lobby\\ui415", 1)),
    9: (("lyt\\lobby\\ui473", 0), ("lyt\\lobby\\ui474", 1)),
    12: _HALL,
    13: (("lyt\\lobby\\ui455", 0), ("lyt\\lobby\\ui456", 1), ("lyt\\quest\\ui204", 0)),
    14: (("lyt\\lobby\\ui495", 1), ("lyt\\lobby\\ui496", 0), ("lyt\\lobby\\ui413", 1), ("lyt\\lobby\\ui443", 1),
         ("lyt\\lobby\\ui444", 1)),
    15: (("lyt\\lobby\\ui413", 1),),
}


@dataclass(frozen=True)
class AddedLayout:
    """A layout of the rooms' list (its `room_index`-th) that every other stage kind gets too: its path in the lists
    (the language is put in front when loaded), the kinds whose game's list names it already and the block, of `size`
    bytes, that holds the copied lists."""
    path: str
    room_index: int
    kinds_with: tuple[int, ...]
    block: str
    size: int

    @property
    def kinds_without(self) -> tuple[int, ...]:
        return tuple(kind for kind in range(STAGE_KINDS) if kind not in self.kinds_with)


def path_string(code: bytes, address: int) -> str | None:
    """The layout path at `address` of `code`, None when there is none."""
    start = address - BASE_ADDRESS
    if not 0 <= start < len(code):
        return None
    end = code.find(b"\0", start, start + 0x40)
    return code[start:end].decode("latin1") if end > start else None


def _entry(code: bytes, kind: int) -> tuple[int, int]:
    return struct.unpack_from("<2I", code, STAGE_LISTS + STAGE_ENTRY * kind - BASE_ADDRESS)


def _paths(code: bytes, address: int) -> list[int]:
    out: list[int] = []
    while address and len(out) < MAX_PATHS:
        pointer = struct.unpack_from("<I", code, address + 4 * len(out) - BASE_ADDRESS)[0]
        if not pointer:
            break
        out.append(pointer)
    return out


def _bytes(code: bytes, address: int, count: int) -> bytes:
    return code[address - BASE_ADDRESS:address - BASE_ADDRESS + count] if address else b""


def _has_table(code: bytes) -> bool:
    return len(code) >= STAGE_LISTS + STAGE_ENTRY * STAGE_KINDS - BASE_ADDRESS


def supports_lists(code: bytes, added: AddedLayout) -> bool:
    """`code` has the rooms' list naming `added` at its place and the stage lists of its `kinds_without` as the game and
    the earlier patches leave them: each game's layout at its place (its path where the executable's string can be read,
    its screen byte or the top screen's, where single-screen mode moved it), perhaps others after them, none of them
    `added`."""
    if not _has_table(code):
        return False
    room = _paths(code, ROOM_LIST[0])
    if len(room) <= added.room_index or path_string(code, room[added.room_index]) not in (None, added.path):
        return False
    for kind in added.kinds_without:
        game, (paths, screens) = LISTS.get(kind, ()), _entry(code, kind)
        pointers = _paths(code, paths)
        if bool(paths) != bool(screens) or not len(game) <= len(pointers) < MAX_PATHS:
            return False
        if any(byte not in (screen, TOP_SCREEN)
               for byte, (_, screen) in zip(_bytes(code, screens, len(game)), game, strict=True)):
            return False
        for k, pointer in enumerate(pointers):
            text = path_string(code, pointer)
            if text is not None and (text == added.path or k < len(game) and text != game[k][0]):
                return False
    return True


def lists_data(code: bytes, base: int, added: AddedLayout
               ) -> tuple[bytes, dict[tuple[int, int], tuple[int, int]], list[tuple[int, int]]]:
    """The bytes of `added`'s block at address `base`: the paths' strings, then per distinct entry of its kinds its
    paths (the game's as the block's strings, what an earlier patch added after them as it is, then `added`) and a 0,
    and its screen bytes with the rooms' byte for `added` and LIST_END (padded to a word with it); the table's entry ->
    the block's, and the (offset, size) of the pointers an earlier patch added."""
    data, at_text = bytearray(), {}
    kinds = added.kinds_without
    for text in dict.fromkeys([path for kind in kinds for path, _ in LISTS.get(kind, ())] + [added.path]):
        at_text[text] = base + len(data)
        data += text.encode("latin1") + b"\0"
        data += bytes(-len(data) % 4)
    room_byte = _bytes(code, ROOM_LIST[1] + added.room_index, 1)
    moved, earlier = {}, []
    for kind in kinds:
        entry = _entry(code, kind)
        if entry in moved:
            continue
        own = [at_text[path] for path, _ in LISTS.get(kind, ())]
        pointers = _paths(code, entry[0])
        others = pointers[len(own):]
        at = len(data)
        earlier.append((at + 4 * len(own), 4 * len(others)))
        data += struct.pack(f"<{len(pointers) + 2}I", *own, *others, at_text[added.path], 0)
        screens = _bytes(code, entry[1], len(pointers)) + room_byte
        moved[entry] = (base + at, base + len(data))
        data += screens + bytes((LIST_END,)) * (4 - len(screens) % 4)
    if len(data) > added.size:
        raise CodeSpaceError(f"{added.block}: the lists take {len(data)} bytes, the block {added.size}")
    return bytes(data) + bytes(added.size - len(data)), moved, earlier


def patch_lists(code: bytes, added: AddedLayout, layout: Layout | None = None) -> bytes:
    """`code` with every stage kind of `added.kinds_without` loading it too: its list copied into the block with it
    after the others, and its entry of STAGE_LISTS pointing at the copy. Refuses an executable whose lists are not as
    `supports_lists` wants (patched already, or another game)."""
    if not supports_lists(code, added):
        raise CodeSpaceError(f"{added.block}: the town's stage lists are not the update's: already patched or another "
                             f"game")
    layout = layout or load_layout()
    base = layout.address(added.block)
    data, moved, earlier = lists_data(code, base, added)
    out = bytearray(code)
    layout.place(out, added.block, data)
    for at, size in earlier:
        note_game_pointers(base + at, data[at:at + size])
    for kind in added.kinds_without:
        struct.pack_into("<2I", out, STAGE_LISTS + STAGE_ENTRY * kind - BASE_ADDRESS, *moved[_entry(code, kind)])
    return bytes(out)


def move_in_copies(code: bytearray, address: int, old: bytes, new: bytes) -> None:
    """Single-screen mode wrote `new` over the byte `old` at `address`: when it is a screen byte of the game's stage
    lists, the kinds whose entry names a copy made before get it at the same place of theirs."""
    if not _has_table(code):
        return
    for kind, (screens, count) in GAME_SCREENS.items():
        own = _entry(code, kind)[1]
        at = own + address - screens - BASE_ADDRESS
        if screens <= address < screens + count and own not in (0, screens) and code[at:at + 1] == old:
            code[at:at + 1] = new


__all__ = ["LISTS", "LIST_END", "ROOM_LIST", "STAGE_ENTRY", "STAGE_KINDS", "STAGE_LISTS", "AddedLayout", "lists_data",
           "move_in_copies", "patch_lists", "path_string", "supports_lists"]
