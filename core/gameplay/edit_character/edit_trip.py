"""The trip to the character creation and back, in the executable.

What each hook changes, in the update's executable (canonical; the version maps do the base games and MH4G). All go to
edit_trip.c, which makes the game's own call when no edit is on:

* FUN_00b7f0e4 (a frame of the town): its call of FUN_00b7c294, whether the town ends now;
* FUN_00b7e290 (the town's update): the two calls that end its state 9 (FUN_002b5b30, FUN_00642d3c), and FUN_002b4238's
  once the town is ready;
* aDemo's (the title's) and aNewGame's (the character creation's) slot 7, their starts;
* FUN_005dcc08 (the title's frame): its call of FUN_005d8444, which reads the save files;
* FUN_00b7961c (the hunter's menu): its call of FUN_00c1f50c, the first of those that make a new save;
* FUN_00b79128 (the Palico's menu): its call of FUN_00c24a88, which makes the main Palico anew;
* FUN_00b7b488 (the creation's update): its calls of the two halves' steps;
* FUN_00b783bc (the creation's first values): its calls of FUN_0065e58c, before the hunter is made, and of FUN_00696468,
  which dresses the Palico;
* FUN_005a89b8 (a text of the title's own files): its call of FUN_00ae2e14.
"""

from __future__ import annotations

import struct

from core.game.executable import save_base, session
from core.game.executable.code_space import BASE_ADDRESS, CodeSpaceError, Layout, bl_target

BLOCK = "edit_trip"

# (site, the function it calls, edit_trip.c's function)
CALLS = (
    (0xB7F46C, 0xB7C294, "edit_depart_check"),
    (0xB7EE28, 0x2B5B30, "edit_town_request"),
    (0xB7EE34, 0x642D3C, "edit_town_pop"),
    (0xB7E7D4, 0x2B4238, "edit_town_restore"),
    (0x5DCCD4, 0x5D8444, "edit_slots_read"),
    (0xB79A7C, 0xC1F50C, "edit_save_data_new"),
    (0xB795BC, 0xC24A88, "edit_felyne_from_compact"),
    (0xB7B508, 0xB78AB8, "edit_hunter_step"),
    (0xB7B6A0, 0xB781B0, "edit_felyne_step"),
    (0xB784B4, 0x65E58C, "edit_creation_looks_stub"),
    (0xB7884C, 0x696468, "edit_palico_dress"),
    (0x5A89EC, 0xAE2E14, "edit_message_open"),
)
# (a class's slot 7, the function it holds, edit_trip.c's function)
SLOTS = (
    (0xE64D78, 0x5DC998, "edit_title_start"),               # aDemo
    (0xE6C154, 0xB7B1DC, "edit_creation_start"),            # aNewGame
)
# FUN_00b7961c past the new save: `mov r0, #0xe`, the page the menu ends on
ACCEPTED, ACCEPTED_WORD = 0xB79B30, 0xE3A0000E

# Where a version keeps what edit_trip.c finds through a variable of its own: the town's set of characters in
# sGameControl (FUN_005dc998's last two stores) and the title's page (the switch of FUN_005d8188)
FIELDS = {"edit_town_set": {"jpn_base": 0x3020}, "edit_title_page": {"jpn_base": 0x42C70}}


def _word(code: bytes | bytearray, at: int) -> int:
    return struct.unpack_from("<I", code, at - BASE_ADDRESS)[0]


def supports_trip(code: bytes) -> bool:
    """`code` (canonical) has every place the trip changes as the game leaves it."""
    try:
        return all(bl_target(code, at) == callee for at, callee, _ in CALLS) \
            and all(_word(code, at) == start for at, start, _ in SLOTS) and _word(code, ACCEPTED) == ACCEPTED_WORD
    except (struct.error, IndexError, ValueError):
        return False


def patch_trip(out: bytearray, layout: Layout) -> None:
    """Places the trip's block in `out` and hooks it."""
    if not supports_trip(bytes(out)):
        raise CodeSpaceError("Edit Character: the town's, the title's or the character creation's calls are not the "
                             "update's (another executable, or already patched)")
    save_base.place(out, layout)
    layout.place(out, BLOCK)
    for name, by_version in FIELDS.items():
        session.note_version_data(layout.symbol(BLOCK, name), by_version)
    for at, callee, name in CALLS:
        layout.hook(out, at, layout.symbol(BLOCK, name), calls=callee)
    for at, _, name in SLOTS:
        struct.pack_into("<I", out, at - BASE_ADDRESS, layout.symbol(BLOCK, name))
