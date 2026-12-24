"""Button Icons' art: the buttons of each style and their places.

The game draws every button picture of its screens from one texture, `cmn_win00_ID` (SHEET, 256 x 256 ETC1A4, in each
language's core_common.arc; the same bytes in every version). SHEET_CELLS are the seven cells a style replaces, by the
button of the 3DS: the pictures follow the button's place on the pad, so the 3DS's A (right) is Xbox's B and
PlayStation's circle. The Circle Pad and the +Control Pad keep the game's picture.

The mod never edits SHEET in the archive. It adds TEXTURE, the cells of every style already in the game's format, and
button_icons.c copies the chosen style's into the loaded SHEET. The game's own cells go in it too (style 0), cut from
the player's game when the mod is built, so the 3DS's icons come back the same way. art/cells.bin holds the others'
(tools/build/build_button_icons_art.py draws them and the HD pictures of a pack, `ready_pictures`).
"""

from __future__ import annotations

from collections.abc import Callable, Iterator, Mapping
from pathlib import Path

from core.game.files import game_layout
from core.game.files.arc import ArcEntry, parse_arc, write_arc
from core.game.files.gui.tex import ETC1A4, HEADER_SIZE, TEX_TYPE_HASH, Tex, new_tex, parse_tex

ART_DIR = Path(__file__).resolve().parent / "art"
CELLS_FILE = ART_DIR / "cells.bin"             # TEXTURE's pixels, style 0's cells empty
SHEET = "cmn_win00_ID"
SHEET_ARC = "core_common.arc"
SHEET_SIZE = (256, 256)
TEXTURE = "lyt\\common\\texture\\hf_buttons_ID"
TEXTURE_SIZE = (128, 128)
HD_SCALE = 4
BLOCK, BLOCK_BYTES = 4, 16                     # ETC1A4: 16 bytes for each 4 x 4 texels

# The styles in the order of the option's values (curated mod_settings.json `button_icons`); the first is the game's
GAME_STYLE = "3ds"
PADS = ("xbox", "playstation", "steam_deck", "switch")
STYLES = (GAME_STYLE, *(pad + finish for pad in PADS for finish in ("", "_white")))

# Each cell a style replaces: its place and size in SHEET, in texels
SHEET_CELLS = {"A": (40, 0, 16, 16), "L": (56, 0, 16, 16), "R": (72, 0, 16, 16),
               "B": (40, 16, 16, 16), "X": (56, 16, 16, 16), "Y": (72, 16, 16, 16), "START": (128, 208, 32, 12)}
FACE_REGION = (40, 0, 48, 32)                  # the six of 16 x 16 together, as one HD picture
START_REGION = SHEET_CELLS["START"]

# START's picture: styles that show the same one share it
START_ART = {"xbox": "menu_dark", "xbox_white": "menu_white", "playstation": "menu_dark",
             "playstation_white": "menu_white", "steam_deck": "menu_deck", "steam_deck_white": "menu_white",
             "switch": "plus_dark", "switch_white": "plus_white"}
START_ARTS = (GAME_STYLE, *dict.fromkeys(START_ART.values()))


class ButtonIconsError(ValueError):
    pass


def texture_cell(style: str, button: str) -> tuple[int, int]:
    """The top-left texel of `button`'s cell of `style` in TEXTURE: a row of six cells a style, the game's own six and
    the STARTs in the 32 texels at the right."""
    if button == "START":
        return 96, 48 + 12 * START_ARTS.index(START_ART.get(style, GAME_STYLE))
    place = [name for name in SHEET_CELLS if name != "START"].index(button)
    if style == GAME_STYLE:
        return 96 + 16 * (place % 2), 16 * (place // 2)
    return 16 * place, 16 * (STYLES.index(style) - 1)


def copy_cell(source: Tex, source_at: tuple[int, int], target: Tex, target_at: tuple[int, int],
              size: tuple[int, int]) -> None:
    """The blocks of a cell copied from one ETC1A4 texture to another, as button_icons.c does."""
    for y in range(0, size[1], BLOCK):
        for x in range(0, size[0], BLOCK):
            at = source._block_offset(source_at[0] + x, source_at[1] + y)
            to = target._block_offset(target_at[0] + x, target_at[1] + y)
            target.raw[to:to + BLOCK_BYTES] = source.raw[at:at + BLOCK_BYTES]


def _checked_sheet(data: bytes) -> Tex:
    sheet = parse_tex(data)
    if (sheet.width, sheet.height) != SHEET_SIZE or sheet.format != ETC1A4 or sheet.mips != 1:
        raise ButtonIconsError(f"{SHEET} is {sheet.width}x{sheet.height}, format {sheet.format}, {sheet.mips} mips: "
                               f"not the game's")
    return sheet


def texture(sheet_data: bytes) -> bytes:
    """TEXTURE: every style's cells, the game's own cut from its sheet `sheet_data` (a TEX file)."""
    sheet = _checked_sheet(sheet_data)
    out = new_tex(*TEXTURE_SIZE, fmt=ETC1A4)
    cells = CELLS_FILE.read_bytes()
    if len(cells) != len(out.raw) - HEADER_SIZE:
        raise ButtonIconsError(f"{CELLS_FILE.name} holds {len(cells)} bytes")
    out.raw[HEADER_SIZE:] = cells
    for button, (x, y, width, height) in SHEET_CELLS.items():
        copy_cell(sheet, (x, y), out, texture_cell(GAME_STYLE, button), (width, height))
    return out.to_bytes()


def styled_sheet(sheet_data: bytes, texture_data: bytes, style: str) -> bytes:
    """The game's sheet as button_icons.c leaves it in memory with `style`: what an emulator names its picture by."""
    sheet, cells = _checked_sheet(sheet_data), parse_tex(texture_data)
    for button, (x, y, width, height) in SHEET_CELLS.items():
        copy_cell(cells, texture_cell(style, button), sheet, (x, y), (width, height))
    return sheet.to_bytes()


def styled_sheets(sheet_data: bytes, texture_data: bytes) -> Iterator[tuple[bytes, list]]:
    """(the sheet in memory, its HD pictures) of each style but the game's, whose sheet is the game's own."""
    for style in STYLES[1:]:
        yield styled_sheet(sheet_data, texture_data, style), ready_pictures(style)


def ready_pictures(style: str) -> list[tuple[Path, tuple[int, int, int, int]]]:
    """The HD pictures of a style (not the game's), each with the texels of SHEET it covers."""
    return [(ART_DIR / f"{style}_4x.png", FACE_REGION), (ART_DIR / f"start_{START_ART[style]}_4x.png", START_REGION)]


def add_texture(raw: bytes) -> bytes:
    """A core_common.arc with TEXTURE at its end (no layout names it: the C takes it by its path)."""
    arc = parse_arc(raw)
    sheets = [e for e in arc.entries if e.type_hash == TEX_TYPE_HASH and e.name.endswith("\\" + SHEET)]
    if len(sheets) != 1:
        raise ButtonIconsError(f"{SHEET_ARC} has {len(sheets)} textures named {SHEET}")
    data = texture(sheets[0].data)
    ours = [e for e in arc.entries if e.type_hash == TEX_TYPE_HASH and e.name == TEXTURE]
    if len(ours) == 1 and ours[0].data == data:
        return raw
    arc.entries = [e for e in arc.entries if e not in ours]
    arc.entries.append(ArcEntry(TEXTURE, TEX_TYPE_HASH, data, sheets[0].flags))
    return write_arc(arc)


def texture_files(read: Callable[[str], bytes],
                  files: Mapping[str, bytes] | None = None) -> Iterator[tuple[str, bytes]]:
    """(RomFS path, new archive) of each language's core_common.arc with TEXTURE, on top of an earlier step's version
    in `files` when there is one, else of the game's (`read`)."""
    files = files or {}
    for lang in game_layout.languages():
        path = game_layout.lang_arc(lang, SHEET_ARC)
        yield path, add_texture(files.get(path) or read(path))
