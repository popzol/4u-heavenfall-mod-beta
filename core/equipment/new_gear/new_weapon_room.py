"""How much room the executable's extension holds for new hunter weapons, as facts with no code:
game/executable/blocks.py sizes its blocks from them,
equipment/new_gear/new_weapons.py fills them.

Every class has the same room for new weapons, ROOM. The save marks an id in three bit arrays, and a class's own bits
end 40 (the Insect Glaive) to 73 ids past its last; the ids past them are marked on bits no piece of the game uses
(equipment/new_gear/weapon_marks.py; section "The save" of the doc), up to 80 per class (`weapon_marks.MARKED`), then
80 more in a region of the sets block (MARK_REGION_*). ROOM is 97: after the 80 the earlier ports took, Barioth takes
slots 80-84, Shogun Ceanataur 85-90 and Malfestio 91-96. A class of the game keeps its tables where they
are; its new weapons' records (the game's view of a record, in `new_weapon_stats`) and upgrade records (in
`new_weapon_upgrades`) follow each other in the order of `WEAPON_CLASSES`.
"""

from core.equipment.tables.layout import WEAPON_CLASSES

FEATURE = "new_weapons"
ROOM = 97                    # new weapons per class (at most weapon_marks.marked_ids: 80 + MARK_REGION_ROWS)
SHARPNESS_ROOM = 137         # new sharpness profiles: the game has OLD_PROFILES and a profile index is a byte,
#                              so 119 + 137 = 256 fills it (index 255 is an ordinary profile: no reader treats it
#                              apart); bars that look
#                              the same share one (B569, B1001)
OLD_PROFILES = 119
MAX_SHARPNESS = 450          # hits x 5: the longest bar, Sharpness +1 included
SHARPNESS_RECORD_SIZE = 14
ROW_SIZE = 16                # new_weapon_rows: one row per equipment type 7..20 (asm/new_weapons.s)
FIRST_TYPE = 7
TYPES = 14

ROWS_BYTES = ROW_SIZE * TYPES
SHARPNESS_BYTES = SHARPNESS_ROOM * SHARPNESS_RECORD_SIZE

# The marks of the ids past a class's own bits (equipment/new_gear/weapon_marks.py, weapon_marks.c): the table the C
# reads (a row per weapon type: u16 capacity, first, size, 0; then the armor windows: u16 first bit, bits) and the
# stubs on the six functions that read or write a mark
MARK_WINDOWS = 5             # the armor parts, types 1-5
MARK_ROW_SIZE, MARK_WINDOW_SIZE = 8, 4
MARK_TABLE_BYTES = MARK_ROW_SIZE * TYPES + MARK_WINDOW_SIZE * MARK_WINDOWS
MARK_ACCESSORS = 6
MARK_STUB_SIZE = 36
MARK_STUBS_BYTES = MARK_STUB_SIZE * MARK_ACCESSORS
# The save's format (saved data: core/game/data/released/ids.json "weapon_marks/..."): the game's three mark arrays
# (save data + MARK_ARRAY + n x MARK_ARRAY_SIZE: had it once, seen, new), the sets block in the save data (the
# update's; game/executable/save_base.py "sets" gives a version's shift), and the marks' region in that block: three
# sub-arrays of MARK_REGION_SUB bytes in the arrays' order; slot 80 + n of weapon class k is bit n x TYPES + k of each,
# then from MARK_FELYNE_FROM the Felynes' reserved bits (kind j, its id `count + 39 + r`: bit MARK_FELYNE_FROM + r x 3
# + j, r below MARK_FELYNE_ROWS; not used yet)
MARK_ARRAY, MARK_ARRAY_SIZE = 0xCE14, 0x454
SETS_AT = 0x12602
MARK_REGION_AT = 0x2880
MARK_REGION_SUB = 150
MARK_REGION_ROWS = 80
MARK_FELYNE_FROM = MARK_REGION_ROWS * TYPES
MARK_FELYNE_ROWS = 26
MARK_REGION = SETS_AT + MARK_REGION_AT             # from the save data's start
MARK_DEFINES = (f"MARK_FIRST_TYPE={FIRST_TYPE}", f"MARK_TYPES={TYPES}", f"MARK_WINDOWS={MARK_WINDOWS}",
                f"MARK_REGION={MARK_REGION:#x}", f"MARK_REGION_SUB={MARK_REGION_SUB}",
                f"MARK_REGION_ROWS={MARK_REGION_ROWS}", f"MARK_ARRAY={MARK_ARRAY:#x}",
                f"MARK_ARRAY_SIZE={MARK_ARRAY_SIZE:#x}")


def _areas(size) -> tuple[dict[str, int], int]:
    offsets, total = {}, 0
    for wc in WEAPON_CLASSES:
        offsets[wc.key] = total
        total += ROOM * size(wc)
    return offsets, total


STATS_OFFSETS, STATS_BYTES = _areas(lambda wc: wc.record_size)
UPGRADE_OFFSETS, UPGRADE_BYTES = _areas(lambda wc: wc.upgrade_record_size)
