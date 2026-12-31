"""The "ever obtained" marks of the exclusive items.

The Smithy lists a recipe as "???" until its first material was obtained once, a bit per item id of the save that
FUN_00c1ac90 sets and FUN_00c1bef8 reads. The bits of the empty ids are lent to the ported monsters' materials
(item_data.OBTAINED_BITS), so the exclusive items, which take empty ids, have a bit each in the free end of the sets
block (`room.ITEM_MARKS_AT`). The save copies that block whole and no code of either game reads its end.
"""

import struct

from core.equipment.exclusives import room
from core.equipment.exclusives.pieces import item_ids
from core.equipment.tables import item_data
from core.game.executable import save_base
from core.game.executable.code_space import BASE_ADDRESS, CodeSpaceError, Layout

CODE, IDS = "exclusive_item_marks", "exclusive_item_ids"
# The second instruction of each function: the first is the new items' (new_gear/item_obtained.s), whose way back for
# an id of the game is this one
SET_AT, SET_WORD = item_data.OBTAINED_SET + 4, 0xE1B04002       # FUN_00c1ac90: movs r4, r2
GET_AT, GET_WORD = item_data.OBTAINED_GET + 4, 0xE3520000       # FUN_00c1bef8: cmp r2, #0


def item_mark(item_id: int) -> tuple[int, int] | None:
    """(byte of the sets block, bit) of an exclusive item's mark, None for any other id. The sets block is at the save
    data + new_weapon_room.SETS_AT, shifted on MH4G by save_base's "sets"."""
    if item_id not in room.ITEM_MARKS:
        return None
    place = room.ITEM_MARKS.index(item_id)
    return room.ITEM_MARKS_AT + place // 8, place % 8


def patch_item_marks(code: bytearray, base: str, layout: Layout) -> None:
    """Both functions keep the marks of the items `base` imports there; every other item keeps the game's (and the new
    items' own) way."""
    imported = set(item_ids(base).values())
    if missing := imported.difference(room.ITEM_MARKS):
        raise ValueError(f"exclusive items without a mark: {sorted(missing)} (room.ITEM_MARKS, at its end)")
    for at, word in ((SET_AT, SET_WORD), (GET_AT, GET_WORD)):
        if struct.unpack_from("<I", code, at - BASE_ADDRESS)[0] != word:
            raise CodeSpaceError(f"unexpected code at {at:#x}, the save's obtained items")
    save_base.place(code, layout)
    layout.place(code, CODE)
    layout.place(code, IDS, struct.pack(f"<{len(room.ITEM_MARKS)}H",
                                        *(i if i in imported else 0 for i in room.ITEM_MARKS)))
    layout.hook(code, SET_AT, layout.symbol(CODE, "exclusive_item_set"), original=struct.pack("<I", SET_WORD))
    layout.hook(code, GET_AT, layout.symbol(CODE, "exclusive_item_get"), original=struct.pack("<I", GET_WORD),
                link=False)
