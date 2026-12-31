"""The save's marks of the Felyne pieces past the window: the
bits they use and the patch that routes them there.

The game keeps three marks per Felyne piece (had it once, seen, new) in three bit arrays of the save data (`ARRAYS`,
75 bytes each): a piece's bit is `base[type] + id`, the i16 table at `BASES` (0 body, 200 head, 400 weapon), so each
type has a window of 200 ids. An id of 200 or more lands on the next type's bits, and from 224 on the "new" array's
mark lands on the quest-cleared bits that follow (data + 0xDBF4). Four places compute a mark (`SITES`), none bounds
the id: the get, set and clear functions (by type, id and array) and the box's "had it once", which FUN_00c23500
writes itself when it puts a piece in the box. The game clears both whole "new" arrays at once (FUN_00a1c620:
the equipment's, FUN_00c1fe20, then the Felynes', FUN_00c234e4), so the marks routed to the equipment arrays are
cleared with the Felynes'.

The bits (`mark_bit`): an id below its kind's FIRST_EXTRA keeps the game's bit, but the weapons 200-204
(`felyne_data.SPILL`), which take the heads' window's last bits counting down from its last (weapon 200 the bit of head
199); from FIRST_EXTRA on (weapons 205, heads 195, bodies 200), an id takes a bit of the hunters' equipment arrays that
no piece uses (`felyne_data.EXTRA`: weapon_marks.spare_places, the same bit in each of the three arrays). Every kind
gets `felyne_data.SPARE_ROOM` new ids (39) there and a bit never moves; the next `REGION_IDS` take the places kept for
them in the sets block's region (weapon_marks.py; `felyne_data.region_place`). Any other id has no bit: a read answers
0, a write does nothing.

The patch (`patch_felyne_marks`, called by `new_felyne.add_felyne_gear`): block `felyne_marks_code` (felyne_marks.c,
`felyne_mark_bit`), its table `felyne_marks_table` (`table`) and block `felyne_marks_stubs` (felyne_marks.s), and at
each site the `add` of the id and the base replaced by a `b` to its stub: the C function with the id, the base and the
array answers the bit counted from the first bit of the Felynes' array the function reads (negative for one of the
equipment arrays, which lie before); the stub moves the save data by its whole bytes and gives the game's code the bit
in its byte (or the function's own way out when there is none), the flags the game's code reads again, and on. The
clear of the Felynes' "new" array (FUN_00c234e4, its `b memory_clear`) goes to `felyne_marks_clear_new`, which clears
the region's too.
"""

from __future__ import annotations

import struct
from dataclasses import dataclass

from core.equipment.new_gear import weapon_marks
from core.equipment.new_gear.felyne_data import (
    EXTRA, FELYNE_ARRAY, FELYNE_ARRAY_SIZE, FIRST_EXTRA, KINDS, MARK_ARRAYS, MARK_BASE, MARK_ROW_SIZE,
    MARK_TABLE_BYTES, SPARE, SPARE_ROOM, SPILL, SPILL_INTO, SPILL_KIND, TABLE as TABLES, WINDOW, region_place,
)
from core.equipment.new_gear.new_weapon_room import MARK_REGION, MARK_REGION_SUB
from core.game.executable import save_base
from core.game.executable.blocks import GAME_SYMBOLS
from core.game.executable.code_space import BASE_ADDRESS, CodeSpaceError, Layout, branch_word

CODE, TABLE, STUBS = "felyne_marks_code", "felyne_marks_table", "felyne_marks_stubs"

# The save data's mark arrays (data = save + 0x5C): had it once, seen, new
ARRAYS = tuple(FELYNE_ARRAY + n * FELYNE_ARRAY_SIZE for n in range(MARK_ARRAYS))
ARRAY_BYTES = FELYNE_ARRAY_SIZE
GEAR_ARRAYS = weapon_marks.ARRAYS     # the hunters' equipment arrays, where the ids past FIRST_EXTRA are marked
REGION_ARRAYS = tuple(MARK_REGION + n * MARK_REGION_SUB for n in range(MARK_ARRAYS))      # and the sets block's region
BASES = 0xFCF7F0                      # i16 per type (0 body, 1 head, 2 weapon): the first bit of the type's ids
SAVE_BASES = tuple(MARK_BASE[kind] for kind in ("body", "head", "weapon"))
# FUN_00c234e4(save), the clear of the Felynes' "new" marks: its tail call of memory_clear(data + ARRAYS[2], 75)
CLEAR_NEW_AT = 0xC234F8
CLEAR = GAME_SYMBOLS["memory_clear"]
assert SAVE_BASES == (0, 200, 400) and set(KINDS) == set(MARK_BASE) and len(ARRAYS) == MARK_ARRAYS


@dataclass(frozen=True)
class Site:
    """A place that computes a mark: `at` the `add` of the id and the base (the bit), `before` the words up to it
    (the last is that `add`), `pool` the literal of `BASES` the function loads, `none` where it ends with no mark
    (`none_word` the instruction there), `function` its entry; `entry` the stub's label in felyne_marks.s."""
    name: str
    function: int
    at: int
    before: tuple[int, ...]
    pool: int
    none: int
    none_word: int
    entry: str


# get, set and clear (save, type, id, array): data r0, base r1, id r2, array r3; `cmp r3, #0`'s flags read after.
# The box (save, data, entry): id r1, base r2, data r3, the entry's index r0 (its answer).
BY_TYPE = (0xE3530000, 0xE08C1081, 0xE1D110F0, 0xE0822001)   # cmp r3, #0; add r1, ip, r1, lsl #1; ldrsh r1, [r1];
#                                                              add r2, r2, r1
BX_LR = 0xE12FFF1E
SITES = (
    Site("get", 0xC1E998, 0xC1E9C0, BY_TYPE, 0xC1EA4C, 0xC1EA44, 0xE3A00000, "felyne_mark_get"),      # mov r0, #0
    Site("set", 0xC1FADC, 0xC1FB00, BY_TYPE, 0xC1FB84, 0xC1FB48, BX_LR, "felyne_mark_set"),
    Site("clear", 0xC226DC, 0xC22700, BY_TYPE, 0xC22784, 0xC22748, BX_LR, "felyne_mark_clear"),
    Site("had", 0xC23500, 0xC23598, (0xE08C2082, 0xE1D220F0, 0xE0811002), 0xC235D4, 0xC235CC,
         0xE8BD8030, "felyne_mark_had"),            # add r2, ip, r2, lsl #1; ldrsh r2, [r2]; add r1, r1, r2; pop
)


@dataclass(frozen=True)
class Mark:
    """Where a piece's marks are: bit `bit` of each of the three arrays at `arrays` (offsets in the save data)."""
    arrays: tuple[int, int, int]
    bit: int

    def byte(self, array: int) -> int:
        """The save data's byte that holds the mark of array `array` (0 had it once, 1 seen, 2 new)."""
        return self.arrays[array] + self.bit // 8


def mark_bit(kind: str, piece: int, sets: int = 0) -> Mark | None:
    """Where a piece's marks are once patched, as felyne_mark_bit answers: the Felynes' arrays, the game's bit, below
    the kind's FIRST_EXTRA (the weapons 200-204 on the heads' last bits, counting down); the equipment arrays, a
    spare place, for the kind's EXTRA; the region's arrays after them (`sets`: the version's shift of the sets block,
    save_base "sets"); None (no bit) for any other id."""
    if (place := region_place(kind, piece)) is not None:
        return Mark(tuple(at + sets for at in REGION_ARRAYS), place)
    if piece < FIRST_EXTRA[kind]:
        if piece < WINDOW:
            return Mark(ARRAYS, MARK_BASE[kind] + piece)
        n = piece - WINDOW
        return Mark(ARRAYS, MARK_BASE[SPILL_INTO] + WINDOW - 1 - n) if kind == SPILL_KIND and n < SPILL else None
    n = piece - FIRST_EXTRA[kind]
    return Mark(GEAR_ARRAYS, EXTRA[kind][n]) if n < len(EXTRA[kind]) else None


assert all(mark_bit(SPILL_KIND, WINDOW + n).bit >= MARK_BASE[SPILL_INTO] + FIRST_EXTRA[SPILL_INTO]
           for n in range(SPILL)), "the weapons' spill reaches the heads' ids"


def table() -> bytes:
    """Block TABLE (struct felyne_marks_table of felyne_marks.c): per array, the first bit of the equipment array
    counted from the Felynes' (i32); per kind in the game's type order, (its base, FIRST_EXTRA, its ids there, its
    first entry, its first bit in the region, 0); then the entries, the kinds' spare places one after the other (u16),
    zeros up to the room for all."""
    out = struct.pack(f"<{MARK_ARRAYS}i", *((gear - felyne) * 8 for gear, felyne in zip(GEAR_ARRAYS, ARRAYS)))
    at, entries = 0, []
    for kind in ("body", "head", "weapon"):
        out += struct.pack("<6H", MARK_BASE[kind], FIRST_EXTRA[kind], len(EXTRA[kind]), at,
                           region_place(kind, TABLES[kind].count + SPARE_ROOM), 0)
        at += len(EXTRA[kind])
        entries += EXTRA[kind]
    assert len(out) == 4 * MARK_ARRAYS + MARK_ROW_SIZE * len(KINDS) and len(entries) <= len(SPARE)
    return (out + struct.pack(f"<{len(entries)}H", *entries)).ljust(MARK_TABLE_BYTES, b"\0")


def _word(code: bytes, address: int) -> int:
    return struct.unpack_from("<I", code, address - BASE_ADDRESS)[0]


def supports_felyne_marks(code: bytes) -> bool:
    """True if the bases, the four sites' words (up to the `add`, the literal, the way out) and the "new" marks' clear
    are the update's."""
    if len(code) < BASES - BASE_ADDRESS + 2 * len(SAVE_BASES):
        return False
    if struct.unpack_from(f"<{len(SAVE_BASES)}h", code, BASES - BASE_ADDRESS) != SAVE_BASES:
        return False
    for site in SITES:
        start = site.at - 4 * (len(site.before) - 1)
        if struct.unpack_from(f"<{len(site.before)}I", code, start - BASE_ADDRESS) != site.before or \
                _word(code, site.pool) != BASES or _word(code, site.none) != site.none_word:
            return False
    return struct.pack("<I", _word(code, CLEAR_NEW_AT)) == branch_word(CLEAR_NEW_AT, CLEAR)


def patch_felyne_marks(code: bytearray, layout: Layout) -> None:
    """Route the marks of the ids past the window (`mark_bit`) in `code`, the update's executable extended."""
    if not supports_felyne_marks(bytes(code)):
        raise CodeSpaceError("unexpected code at the save's Felyne mark functions: already patched, or not the "
                             "update's executable")
    save_base.place(code, layout)
    layout.place(code, CODE)
    layout.place(code, TABLE, table())
    layout.place(code, STUBS)
    for site in SITES:
        layout.hook(code, site.at, layout.symbol(STUBS, site.entry), original=struct.pack("<I", site.before[-1]),
                    link=False)
    layout.hook(code, CLEAR_NEW_AT, layout.symbol(CODE, "felyne_marks_clear_new"),
                original=branch_word(CLEAR_NEW_AT, CLEAR), link=False)
