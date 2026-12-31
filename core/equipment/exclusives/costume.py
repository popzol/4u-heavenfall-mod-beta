"""On MH4G, the Varia Suit on a woman and the Zero Suit on a man behave as in MH4U: costume.s."""

import struct

from core.equipment.exclusives.models import model_numbers
from core.game.executable import session
from core.game.executable.code_space import CodeSpaceError, Layout, branch_word

CODE = "exclusive_costume_code"
SUITS, HERE = 582, 799                  # MH4U's model of the two suits on the other gender, and its number on MH4G
# MH4G's own addresses: (address, word, costume.s's hook, a call)
HOOKS = (
    (0x2ECB6C, 0xE59FB28C, "ex_costume_sound_quest", True),     # FUN_002f9bbc
    (0x2ECC5C, 0xE59F719C, "ex_costume_sound_town", True),
    (0xB20BA0, 0xE59F81B0, "ex_costume_event_quest", True),     # FUN_00b44500, condition 0x2F
    (0xB20C40, 0xE59F7110, "ex_costume_event_town", True),
    (0x63AF9C, 0xE59F102C, "ex_costume_load", False),           # FUN_0065e60c
    (0xAE4868, 0xE3520000, "ex_costume_arms_r0", True),         # FUN_00b08644
    (0xB0DDE4, 0xE3520000, "ex_costume_arms_r0", True),         # FUN_00b31d6c
    (0xAF0DF8, 0xE3510000, "ex_costume_arms_r7", True),         # FUN_00b1471c
)


def patch_costume(code: bytearray, base: str, layout: Layout) -> None:
    """MH4G alone: no code of MH4G names a model MH4U lacks."""
    if base != "mh4g":
        return
    if any(model != HERE for (_, home), model in model_numbers(base).items() if home == SUITS):
        raise CodeSpaceError(f"model {SUITS} is no longer {HERE} here: costume.s holds it")
    layout.place(code, CODE)
    for at, word, label, call in HOOKS:
        hook = struct.unpack("<I", branch_word(at, layout.symbol(CODE, label), link=call))[0]
        session.note_version_only("jpn_base", at, word, hook)
