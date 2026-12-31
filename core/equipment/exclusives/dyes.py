"""The default dye of an exclusive armor piece by its wearer's gender."""

import struct

from core.equipment.exclusives.armor import dyes
from core.equipment.exclusives.other_game import OtherGame
from core.equipment.exclusives.pieces import TABLES
from core.equipment.exclusives.room import DYE_ROOM
from core.game.executable import save_base, session
from core.game.executable.code_space import BASE_ADDRESS, CodeSpaceError, Layout

CODE, DATA = "exclusive_dyes_code", "exclusive_dyes"
DEFAULT_COLOR = 0x2F869C                # FUN_002f869c(out, manager, piece)
ROW = struct.Struct("<HBB3Bx")          # struct exclusive_dye
# Its four calls for an armor piece -> dyes.c's or dyes.s's function; the other seven are for weapons
CALLS = {
    0x2F7A60: "exclusive_dye_own",      # FUN_002f7a18, a piece's colour written: mode 3
    0x2F7A98: "exclusive_dye_own",      # and mode 0, a new piece's
    0xB08A20: "ex_dye_worn",            # FUN_00b08644, a part put on a hunter
    0xB0AA78: "ex_dye_worn",            # FUN_00b0a978, a part's colour
}


def placed_dyes(code: bytes, layout: Layout) -> dict[tuple[str, int, int], int]:
    """The rows this run placed, for Layered Gear's palette: (part, id, 1 on a woman) -> 0xRRGGBB."""
    notes = session.current()
    if notes is None or DATA not in notes.placed:
        return {}
    parts = {table.recipe_type: part for (group, part), table in TABLES.items() if group == "armor"}
    start = layout.address(DATA) - BASE_ADDRESS
    rows = ROW.iter_unpack(code[start:start + ROW.size * DYE_ROOM])
    return {(parts[kind], piece, female): red << 16 | green << 8 | blue
            for piece, kind, female, red, green, blue in rows if kind}


def patch_dyes(code: bytearray, base: OtherGame, other: OtherGame, layout: Layout) -> None:
    rows = [ROW.pack(piece, kind, gender, *rgb) for kind, piece, gender, rgb in dyes(base, other)]
    if len(rows) > DYE_ROOM:
        raise CodeSpaceError(f"{len(rows)} default dyes, room for {DYE_ROOM} (room.DYE_ROOM)")
    save_base.place(code, layout)
    layout.place(code, CODE)
    layout.place(code, DATA, b"".join(rows).ljust(ROW.size * DYE_ROOM, b"\0"))
    for at, label in CALLS.items():
        layout.hook(code, at, layout.symbol(CODE, label), calls=DEFAULT_COLOR)
