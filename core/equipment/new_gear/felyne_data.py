"""Felyne (Palico) gear past the game's last id: where the executable reads the tables, and the blocks the added
pieces need. Data and finders only, so that
game/executable/blocks.py can declare the blocks; new_felyne.py patches the executable.

The game keeps three stats tables (weapons 179 records, bodies 174, heads 168) one after the other, then another
structure, and three create-recipe tables (also one after the other) that end at a record whose first byte is 0xFF.
Nothing can grow in place at the end of a table, so adding pieces moves what has to move and grows what can:

* weapons stay and grow into the room the bodies leave (their literals are not touched);
* bodies and heads move to the extension (3 + 2 literals and a pointer pair each, three `cmp #0xAE` bounds);
* head recipes stay and grow into the room the body recipes leave; body and weapon recipes move (one literal each).

`locate` finds the tables again wherever they are, the way the game does (it follows the literals), so
EquipmentTables.read sees the added pieces and a game in progress can be fixed.
"""

import struct
from dataclasses import dataclass

from core.equipment.new_gear.new_weapon_room import (
    MARK_FELYNE_FROM, MARK_FELYNE_ROWS, MARK_REGION, MARK_REGION_SUB,
)
from core.equipment.new_gear.weapon_marks import spare_places
from core.equipment.tables.layout import PALICO_TABLES, RECIPE_RECORD_SIZE

BASE = 0x100000                    # virtual address of code.bin's first byte
WINDOW = 200                       # ids per piece type in the save's bit arrays
FEATURE = "felyne_gear"            # the blocks' feature (game/executable/blocks.py)

TABLE = {t.key: t for t in PALICO_TABLES}
KINDS = tuple(TABLE)

# A game piece whose bytes a new piece starts from (the fields the caller leaves out: `flag` and `motion` of a
# weapon, `bonus` and `kind` of an armor piece): a plain piece of the first tier ("F Iron Sword", "F Alloy Mail",
# "F Alloy Helm").
DEFAULT_TEMPLATE = {"weapon": 4, "head": 4, "body": 4}

# The save's marks (had it once, seen, new): three bit arrays of 3 x WINDOW bits, a piece's bit base + id, the bases
# the i16 table at felyne_marks.BASES. A kind's own bits hold OWN ids past the game's: weapon 21, head 32, body 26.
# The weapons' first SPILL ids past the window are marked on the heads' last bits, counting down from the window's
# last, and the heads' own ids stop below them: ON_ARRAYS new ids a kind on the Felynes' arrays (26, 27, 26). Every
# id past those takes a place of the hunters' equipment arrays that no piece uses (weapon_marks.spare_places, 40), in
# the order of the new ids (`EXTRA`), so that every kind gets SPARE_ROOM new ids and a bit never moves; the next
# REGION_IDS the places kept for them in the sets block's region (new_weapon_room.MARK_FELYNE_FROM; `region_place`)
# (felyne_marks.py, felyne_marks.c).
MARK_BASE = {"body": 0, "head": WINDOW, "weapon": 2 * WINDOW}
OWN = {key: WINDOW - table.count for key, table in TABLE.items()}
SPILL_KIND, SPILL_INTO = "weapon", "head"      # the kind with the fewest own bits, the one with the most
SPILL = 5                                      # the save's layout: weapon ids 200-204 on the heads' bits of 199-195
ON_ARRAYS = {key: OWN[key] + SPILL if key == SPILL_KIND else OWN[key] - SPILL if key == SPILL_INTO else OWN[key]
             for key in KINDS}                 # weapon 26, head 27, body 26
SPARE = spare_places()                         # the equipment arrays' bits the Felynes' ids past theirs take


def _room() -> int:
    """The most new ids every kind can have: those past its ids on the Felynes' arrays take spare places."""
    room = min(ON_ARRAYS.values())
    while sum(max(0, room + 1 - ON_ARRAYS[key]) for key in KINDS) <= len(SPARE):
        room += 1
    return room


SPARE_ROOM = _room()                            # 39
# 41 in all: the ported monsters' blocks take slots 0-36, MH4G's and MH4U's exclusives 37-40 (equipment/exclusives/
# pieces.py); the next port starts at 41 (equipment/ported_gear/blocks.py), and the region holds 24 slots more
REGION_IDS = 2
assert REGION_IDS <= MARK_FELYNE_ROWS
ROOM = SPARE_ROOM + REGION_IDS
MAX_NEW = {key: ROOM for key in KINDS}
LIMIT = {key: TABLE[key].count + MAX_NEW[key] for key in KINDS}   # the first id past the room: 220, 209, 215
FIRST_EXTRA = {key: TABLE[key].count + ON_ARRAYS[key] for key in KINDS}   # the first id on a spare place: 205, 195, 200


def _extra() -> dict[str, tuple[int, ...]]:
    """kind -> the spare place (an equipment bit) of each id from FIRST_EXTRA on: the places go to the new ids in their
    order (the n-th new id of every kind, weapon, head, body, then the next), so a larger room only adds places."""
    out = {key: [] for key in KINDS}
    places = iter(SPARE)
    for n in range(min(ON_ARRAYS.values()), SPARE_ROOM):
        for key in KINDS:
            if n >= ON_ARRAYS[key]:
                out[key].append(next(places))
    return {key: tuple(bits) for key, bits in out.items()}


EXTRA = _extra()


def region_place(kind: str, piece: int) -> int | None:
    """The bit of an id past the spare places in each of the region's three arrays (the r-th such id of kind j is on
    MARK_FELYNE_FROM + r x kinds + j), None for any other id."""
    r = piece - TABLE[kind].count - SPARE_ROOM
    return MARK_FELYNE_FROM + r * len(KINDS) + KINDS.index(kind) if 0 <= r < REGION_IDS else None


# Block felyne_marks_table (felyne_marks.table): three i32 (the equipment arrays' first bit, counted from the Felynes'
# array of the same mark), a row per kind (u16 base, first id, ids, first entry, first bit in the region, 0), then a
# u16 bit per spare place
MARK_ARRAYS = 3
MARK_ROW_SIZE = 12
FELYNE_ARRAY, FELYNE_ARRAY_SIZE = 0xDB10, 75    # the Felynes' arrays in the save data
MARK_TABLE_BYTES = 4 * MARK_ARRAYS + MARK_ROW_SIZE * len(KINDS) + 2 * len(SPARE)
# The constants of felyne_marks.c (block felyne_marks_code)
MARK_DEFINES = (f"FELYNE_WINDOW={WINDOW}", f"FELYNE_SPILL_BASE={MARK_BASE[SPILL_KIND]}", f"FELYNE_SPILL={SPILL}",
                f"FELYNE_SPILL_TOP={MARK_BASE[SPILL_INTO] + WINDOW - 1}", f"FELYNE_KINDS={len(KINDS)}",
                f"FELYNE_ARRAYS={MARK_ARRAYS}", f"FELYNE_ARRAY={FELYNE_ARRAY:#x}",
                f"FELYNE_ARRAY_SIZE={FELYNE_ARRAY_SIZE}", f"FELYNE_REGION={MARK_REGION:#x}",
                f"FELYNE_REGION_SUB={MARK_REGION_SUB}", f"FELYNE_REGION_FROM={MARK_FELYNE_FROM}",
                f"FELYNE_REGION_IDS={REGION_IDS}")

# The literal-pool words that hold each table's address (virtual addresses of the words).
WEAPON_POOL = 0x2F4760             # one of the 11 words that hold the weapons' (never repointed)
STATS_POOL = {"body": (0x2F4764, 0x2F54DC), "head": (0x2F4768, 0x2F54E0, 0x2F8698)}
# The pointer pair {body, head}: the game reads the tables through it too (data, 7 readers)
PAIR = {"body": 0xF3ED74, "head": 0xF3ED78}
RECIPE_POOL = {"body": 0x2F80F8, "head": 0x2F80FC, "weapon": 0x2F8100}

STATS_MOVED = ("body", "head")
RECIPES_MOVED = ("body", "weapon")


def va(offset: int) -> int:
    return offset + BASE


# Written whole: the Beta's export carries the blocks its code names (tools/release/export_edition.py)
BLOCKS = {("body", "stats"): "felyne_body_stats", ("head", "stats"): "felyne_head_stats",
          ("body", "recipes"): "felyne_body_recipes", ("weapon", "recipes"): "felyne_weapon_recipes"}


def recipe_room(key: str) -> int:
    """Records a recipe table can hold: the game's (the (None) piece's too), one for each new piece, the end."""
    return TABLE[key].recipe_count + MAX_NEW[key] + 1


def block_specs() -> tuple[tuple[str, int], ...]:
    """(block name, bytes) of what the added pieces take in the extension: the moved stats (LIMIT records: the game's
    and the room) and recipes."""
    return (
        *((BLOCKS[key, "stats"], LIMIT[key] * TABLE[key].record_size) for key in STATS_MOVED),
        *((BLOCKS[key, "recipes"], recipe_room(key) * RECIPE_RECORD_SIZE) for key in RECIPES_MOVED),
    )


@dataclass(frozen=True)
class Location:
    """Where a kind of piece is now: its stats table (`count` records) and its create recipes (`recipe_count`
    records, the (None) piece's first, without the 0xFF end)."""
    offset: int
    count: int
    recipe_offset: int
    recipe_count: int


def word(code: bytes, address: int) -> int:
    """The u32 at virtual address `address`; 0 outside the executable."""
    at = address - BASE
    return struct.unpack_from("<I", code, at)[0] if 0 <= at and at + 4 <= len(code) else 0


def _moved(code: bytes, address: int) -> int | None:
    """The offset a pool word points at when it is not the game's table (a table moved into the executable, or into
    the town's pack the run has an image of: the recipes, read with packs.read_at)."""
    from core.game.executable.packs import read_at, pack_of     # not at import: blocks.py imports this module
    value = word(code, address)
    if BASE <= value < BASE + len(code):
        return value - BASE
    return value - BASE if pack_of(value) is not None and read_at(code, value - BASE, 1) else None


def _used(code: bytes, offset: int, size: int, floor: int, end: int) -> int:
    """Records of a stats table up to the last one that is not all zeros (never fewer than `floor`, never `end` or
    more)."""
    count = floor
    for i in range(floor, end):
        if any(code[offset + i * size:offset + (i + 1) * size]):
            count = i + 1
    return count


def _listed(code: bytes, offset: int) -> int:
    """Records before the 0xFF that ends a create recipe table (of the executable, or of the town's pack's image)."""
    from core.game.executable.packs import read_at     # not at import: blocks.py imports this module
    count = 0
    while len(record := read_at(code, offset + count * RECIPE_RECORD_SIZE, RECIPE_RECORD_SIZE)) == RECIPE_RECORD_SIZE \
            and record[0] != 0xFF:
        count += 1
    return count


def locate(code: bytes) -> dict[str, Location]:
    """The Felyne tables of `code`, followed from the literals the way the game's readers do: the game's own
    places in a clean executable (and in one that is not the game's), the moved ones after new_felyne.py."""
    body_stats, body_recipes = _moved(code, STATS_POOL["body"][0]), _moved(code, RECIPE_POOL["body"])
    stats_moved = body_stats not in (None, TABLE["body"].offset)
    recipes_moved = body_recipes not in (None, TABLE["body"].recipe_offset)
    found = {}
    for key, table in TABLE.items():
        offset, count = table.offset, table.count
        recipe_offset, recipe_count = table.recipe_offset, table.recipe_count
        if stats_moved:
            pool = WEAPON_POOL if key == "weapon" else STATS_POOL[key][0]
            offset = _moved(code, pool) or offset
            count = _used(code, offset, table.record_size, table.count, LIMIT[key])
        if recipes_moved:
            recipe_offset = _moved(code, RECIPE_POOL[key]) or recipe_offset
            recipe_count = _listed(code, recipe_offset)
        found[key] = Location(offset, count, recipe_offset, recipe_count)
    return found
