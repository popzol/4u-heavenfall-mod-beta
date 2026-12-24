"""Button Icons (option `button_icons`; blocks `button_icons_code` and
`button_icons_data`, variable `button_icons_state`): the game's button pictures as an Xbox, PlayStation, Steam Deck or
Switch pad's, in colour or in the game's black and white.

The installer's choice is the value a character starts with; the START menu's Mod Settings page changes it at once. No
function of the game changes: mod_options.c's mod_frame calls button_icons.c each frame, which copies the style's cells
over the loaded sheet of button pictures from the texture art.py adds beside it. It calls the game's resource manager
(slot 0x38, FUN_00c163c0, and FUN_00be2768) and its data cache flush (FUN_0056cf08).
"""

import struct

from core.game.executable.blocks import BUTTON_ICONS_DATA_SIZE, BUTTON_ICONS_STYLES, GAME_SYMBOLS
from core.game.executable.code_space import BASE_ADDRESS, Layout
from core.interface.button_icons.art import (
    BLOCK, SHEET, SHEET_CELLS, SHEET_SIZE, STYLES, TEXTURE, TEXTURE_SIZE, texture_cell,
)

OPTION = "button_icons"
CODE, DATA, STATE = "button_icons_code", "button_icons_data", "button_icons_state"
SHEET_PATH = TEXTURE.rpartition("\\")[0] + "\\" + SHEET
PATH_BYTES = 36                 # button_icons.c
AGAIN_FRAMES = 30               # between two looks at the sheet, which the game may load anew
TILE = 8
# FUN_0056cf08(address, bytes), the game's GSPGPU_FlushDataCache, and the sync request it ends in: the first words
FLUSH_WORDS = ((0x56CF08, 0xE92D4070), (0x56D9A0, 0x00080082))


def supports_button_icons(code: bytes) -> bool:
    """The game's data cache flush is where the canonical executable has it."""
    assert GAME_SYMBOLS["gpu_flush"] == FLUSH_WORDS[0][0]
    return all(code[at - BASE_ADDRESS:at - BASE_ADDRESS + 4] == struct.pack("<I", word) for at, word in FLUSH_WORDS)


def icons_data() -> bytes:
    """The block `button_icons_data` (button_icons.c struct button_icons_data)."""
    paths = [path.encode("ascii") for path in (SHEET_PATH, TEXTURE)]
    if len(STYLES) != BUTTON_ICONS_STYLES:
        raise ValueError(f"button_icons: the C holds {BUTTON_ICONS_STYLES} styles, art.py has {len(STYLES)}")
    if any(len(path) >= PATH_BYTES for path in paths):
        raise ValueError("button_icons: a path is longer than the block's room")
    out = b"".join(path.ljust(PATH_BYTES, b"\0") for path in paths)
    out += struct.pack("<2I", SHEET_SIZE[0] * SHEET_SIZE[1], TEXTURE_SIZE[0] * TEXTURE_SIZE[1])
    out += bytes((SHEET_SIZE[0] // TILE, TEXTURE_SIZE[0] // TILE, len(STYLES), AGAIN_FRAMES))
    out += bytes(value // BLOCK for cell in SHEET_CELLS.values() for value in cell)
    out += bytes(value // BLOCK for style in STYLES for button in SHEET_CELLS for value in texture_cell(style, button))
    return out.ljust(BUTTON_ICONS_DATA_SIZE, b"\0")


def patch_button_icons(code: bytes, layout: Layout) -> bytes:
    """The code mod_frame calls and its data, only in a mod with the option's row and the added texture."""
    out = bytearray(code)
    layout.place(out, CODE)
    layout.place(out, DATA, icons_data())
    layout.reserve(out, STATE)
    return bytes(out)
