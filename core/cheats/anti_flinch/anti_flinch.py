"""JamoMH's Anti Flinch (EUR and USA 1.1). FUN_00af52a0's mod_frame updates the local hunter.
The super armor icon check at Jamo's site ignores only the timer this cheat supplies.
"""

import struct

from core.game.data.tuning import tuning
from core.game.executable.blocks import GAME_SYMBOLS
from core.game.executable.code_space import BASE_ADDRESS, Layout

CODE, DATA = "anti_flinch", "anti_flinch_data"
WORK = "anti_flinch_work"
OPTION = "cheat_anti_flinch"
ICON_SITE = 0xB22AA4
ICON_WORD = struct.pack("<I", 0xED900A6D)


def supports_anti_flinch(code: bytes) -> bool:
    """The icon check is intact and the stub resumes immediately after it."""
    at = ICON_SITE - BASE_ADDRESS
    return code[at:at + 4] == ICON_WORD and GAME_SYMBOLS["anti_flinch_resume"] == ICON_SITE + 4


def _data() -> bytes:
    actions = tuning("cheats", "anti_flinch_actions")
    masks = [0] * 15
    for weapon, numbers in actions.items():
        index = int(weapon)
        if not 0 <= index < len(masks) or not numbers or any(type(n) is not int or not 0 <= n < 32 for n in numbers):
            raise ValueError(f"anti_flinch_actions: invalid weapon or action list {weapon}: {numbers}")
        for number in numbers:
            masks[index] |= 1 << number
    return struct.pack("<15I", *masks)


def patch_anti_flinch(code: bytes, layout: Layout) -> bytes:
    """Install the frame helper and filter the icon only in builds with the Anti Flinch row."""
    out = bytearray(code)
    layout.place(out, CODE)
    layout.place(out, DATA, _data())
    layout.reserve(out, WORK)
    layout.hook(out, ICON_SITE, layout.symbol(CODE, "anti_flinch_icon"), original=ICON_WORD, link=False)
    return bytes(out)
