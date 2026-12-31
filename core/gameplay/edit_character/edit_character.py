"""Edit Character and Edit Palico in the executable: the data the two halves share
(edit_character.h, struct edit_data) and the patch that places it with the trip's (edit_trip.py) and the box's
(edit_box.py). The files the patch needs are texts.py's; all of them go together or none."""

import struct
from collections.abc import Mapping

from core.game.executable.code_space import CodeSpaceError, Layout, load_layout
from core.gameplay.edit_character.edit_box import patch_box, supports_box
from core.gameplay.edit_character.edit_trip import patch_trip, supports_trip
from core.gameplay.edit_character.rows import LIST_GROUP, ROW_TEXTS

FEATURE, KEPT = "Edit Character", "Change Appearance keeps the game's lines"
DATA = "edit_character_data"
STATE = "edit_state"                # edit_trip.c's variable: named here so that a cut layout (Heavenfall Beta) keeps it
NO_MESSAGE = 0xFFFF                 # EDIT_NO_MESSAGE
SWAPS = 5                           # EDIT_SWAPS
GAME_LINES = 5                      # Change Appearance's own lines, then Remove Layered Gear with Layered Gear
# Per line (enum edit_who - 1): the game's CharMake message and the curated key shown in its place
SWAPPED = (
    ((0, "heading_hunter"), (126, "discard"), (167, "confirm_hunter"), (168, "leave_hunter")),
    ((0, "heading_palico"), (126, "discard"), (169, "confirm_palico"), (170, "leave_palico")),
)
LINES = (("row_hunter", "help_hunter"), ("row_palico", "help_palico"))
CLOSED = ("closed_online", "closed_quest", "closed_palico")          # enum edit_reason - 1
FINISH = ("finish", "finish_armor", "finish_name", "finish_armor_name")    # by the EDIT_FINISH_* bits
# struct edit_data: row, help, closed, first_choice, swap, finish, list_group, row_text
DATA_RECORD = struct.Struct(f"<{2 * len(LINES) + len(CLOSED) + 1}H{len(LINES) * SWAPS * 2}H{len(FINISH)}H"
                            f"{1 + len(LINES)}I")


def supports_edit_character(code: bytes) -> bool:
    """`code` (canonical) takes both halves."""
    return supports_trip(code) and supports_box(code)


def data_block(numbers: Mapping[str, int], layered: bool) -> bytes:
    """edit_character_data. `numbers`: each curated text's message (texts.message_numbers); `layered`: the list has
    Remove Layered Gear above our lines."""
    swaps = []
    for pairs in SWAPPED:
        made = [(game, numbers[key]) for game, key in pairs]
        made += [(NO_MESSAGE, NO_MESSAGE)] * (SWAPS - len(made))
        swaps += [value for pair in made for value in pair]
    return DATA_RECORD.pack(*(numbers[row] for row, _ in LINES), *(numbers[help_] for _, help_ in LINES),
                            *(numbers[key] for key in CLOSED), GAME_LINES + int(layered), *swaps,
                            *(numbers[key] for key in FINISH), LIST_GROUP, *ROW_TEXTS)


def patch_edit_character(code: bytes, numbers: Mapping[str, int], layered: bool,
                         layout: Layout | None = None) -> bytes:
    """`code` with the two lines and the trip, before or after Layered Gear's patch. `layered`: its line, Remove Layered
    Gear, is in the list, above ours. The files go with it (texts.edit_files)."""
    if not supports_edit_character(code):
        raise CodeSpaceError("Edit Character's places are not the game's: already patched or another game")
    layout = layout or load_layout()
    out = bytearray(code)
    layout.place(out, DATA, data_block(numbers, layered))
    patch_trip(out, layout)
    patch_box(out, layout)
    return bytes(out)


__all__ = ["DATA", "DATA_RECORD", "FEATURE", "KEPT", "data_block", "patch_edit_character", "supports_edit_character"]
