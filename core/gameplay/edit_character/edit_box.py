"""The two lines at the end of Change Appearance's list, in the executable."""

from __future__ import annotations

import struct

from core.game.executable.blocks import GAME_SYMBOLS
from core.game.executable.code_space import BASE_ADDRESS, Layout, branch_word

BLOCK = "edit_box"

# The instructions a stub of edit_box.c takes the place of (a `bl` there; it runs them): address -> (stub, the game's).
# Layered Gear hooks others of the same path (layered_equipment.py BOX_*), so the two patches go in either order.
SITES = {
    0xA46768: ("edit_box_count", 0xE3A00001),       # FUN_00a46694: "mov r0, #1", the opened line's count stored
    0xA468C4: ("edit_box_key", 0xE59A0000),         # FUN_00a46694: "ldr r0, [sl]", A on a choice accepted
    0x9CA0A4: ("edit_box_taken", 0xE1A01004),       # FUN_009c9ee0: "mov r1, r4", the choice accepted
}
# FUN_009fd87c, the menu's commands done: "b 0x9FD96C", which the stub takes over and goes on to the same place
DRAWN, DRAWN_STUB, DRAWN_TARGET = 0x9FD8D4, "edit_box_drawn", GAME_SYMBOLS["box_state_drawn"]
# Where the stubs go on instead: the menu's input's end, and the box's own forced close
TARGETS = {GAME_SYMBOLS["sets_column_done"]: 0xE28DD00C,    # FUN_00a46694: "add sp, sp, #0xc"
           GAME_SYMBOLS["box_close_forced"]: 0xE1A01004}    # FUN_009c9ee0: "mov r1, r4"


def game_words() -> dict[int, bytes]:
    """Every place `supports_box` looks at, and the game's instruction there."""
    words = {**{at: word for at, (_, word) in SITES.items()}, **TARGETS}
    return {**{at: struct.pack("<I", word) for at, word in words.items()}, DRAWN: branch_word(DRAWN, DRAWN_TARGET)}


def supports_box(code: bytes) -> bool:
    """`code` (canonical) has every place the lines change as the game, or Layered Gear's patch, leaves it."""
    return all(code[at - BASE_ADDRESS:at - BASE_ADDRESS + 4] == word for at, word in game_words().items())


def patch_box(out: bytearray, layout: Layout) -> None:
    """Places the lines' block in `out` and hooks it, before or after Layered Gear's patch when the mod has it."""
    layout.place(out, BLOCK)
    for at, (stub, word) in SITES.items():
        layout.hook(out, at, layout.symbol(BLOCK, stub), original=struct.pack("<I", word))
    layout.hook(out, DRAWN, layout.symbol(BLOCK, DRAWN_STUB), original=branch_word(DRAWN, DRAWN_TARGET), link=False)
